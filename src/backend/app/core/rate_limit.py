"""
接口限流模块

基于 Redis 滑动窗口实现分级限流策略。
所有限流维度均使用 Redis Sorted Set 实现精确滑动窗口。
"""

import time
import hashlib
import logging
from typing import Optional

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse

from app.config import settings

logger = logging.getLogger(__name__)

# Redis 客户端（延迟初始化）
_redis_client = None


async def get_redis():
    """获取 Redis 客户端（延迟初始化）"""
    global _redis_client
    if _redis_client is None:
        import redis.asyncio as aioredis
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )
    return _redis_client


async def check_rate_limit(
    key: str,
    max_requests: int,
    window_seconds: int,
) -> bool:
    """
    滑动窗口限流检查

    Args:
        key: 限流维度 key（如 rate_limit:login:192.168.1.1）
        max_requests: 窗口内最大请求数
        window_seconds: 窗口时间（秒）

    Returns:
        True: 允许请求  False: 超出限流
    """
    if not settings.RATE_LIMIT_ENABLED:
        return True

    redis = await get_redis()
    now = time.time()
    window_start = now - window_seconds

    pipe = redis.pipeline()
    # 移除窗口外的旧记录
    pipe.zremrangebyscore(key, 0, window_start)
    # 获取窗口内请求数
    pipe.zcard(key)
    # 添加当前请求
    pipe.zadd(key, {str(now): now})
    # 设置 key 过期时间（避免残留）
    pipe.expire(key, window_seconds + 1)
    results = await pipe.execute()

    current_count = results[1]
    return current_count < max_requests


async def check_rate_limit_or_429(
    key: str,
    max_requests: int,
    window_seconds: int,
) -> None:
    """检查限流，超限直接抛出 429"""
    allowed = await check_rate_limit(key, max_requests, window_seconds)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": 42901,
                "message": "请求过于频繁，请稍后再试",
                "data": None,
            },
        )


def get_fingerprint(ip: str, user_agent: str) -> str:
    """
    生成设备指纹（sha256(IP + User-Agent)）
    用于防重复提交。
    """
    raw = f"{ip}|{user_agent}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ============================================================
# 常用限流检查函数
# ============================================================

async def check_login_rate_limit(ip: str) -> None:
    """登录接口限流：10 次/分钟/IP"""
    await check_rate_limit_or_429(f"rate_limit:login:{ip}", 10, 60)


async def check_register_rate_limit(ip: str) -> None:
    """注册接口限流：5 次/分钟/IP"""
    await check_rate_limit_or_429(f"rate_limit:register:{ip}", 5, 60)


async def check_send_verification_rate_limit(email: str, ip: str) -> None:
    """发送验证码限流：1 次/60秒/邮箱，10 次/小时/IP"""
    await check_rate_limit_or_429(
        f"rate_limit:verify:email:{email}", 1, 60
    )
    await check_rate_limit_or_429(
        f"rate_limit:verify:ip:{ip}", 10, 3600
    )


async def check_submit_rate_limit(ip: str) -> None:
    """问卷提交限流：10 次/分钟/IP"""
    await check_rate_limit_or_429(f"rate_limit:submit:{ip}", 10, 60)


async def check_verify_password_rate_limit(ip: str, share_code: str) -> None:
    """密码校验限流：10 次/分钟/IP"""
    await check_rate_limit_or_429(
        f"rate_limit:verify_pwd:{share_code}:{ip}", 10, 60
    )


async def check_export_rate_limit(user_id: str) -> None:
    """数据导出限流：5 次/分钟/用户"""
    await check_rate_limit_or_429(
        f"rate_limit:export:{user_id}", 5, 60
    )


async def check_password_reset_rate_limit(ip: str) -> None:
    """密码重置限流：5 次/分钟/IP"""
    await check_rate_limit_or_429(f"rate_limit:pwd_reset:{ip}", 5, 60)


async def check_public_query_rate_limit(ip: str) -> None:
    """公开查询限流：60 次/分钟/IP"""
    await check_rate_limit_or_429(f"rate_limit:public:{ip}", 60, 60)


# ============================================================
# 防重复提交
# ============================================================

async def check_duplicate_submission(
    survey_id: str, fingerprint: str
) -> None:
    """
    检查是否重复提交。
    基于 Redis Set 存储 survey:{id}:submitters。
    """
    redis = await get_redis()
    key = f"survey:{survey_id}:submitters"
    # SADD 返回 1 表示新成员，0 表示已存在
    added = await redis.sadd(key, fingerprint)
    if added == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": 40901,
                "message": "您已提交过该问卷",
                "data": None,
            },
        )
    # 默认 30 天过期
    await redis.expire(key, 30 * 24 * 3600)


# ============================================================
# 登录防暴力破解
# ============================================================

async def check_login_lockout(ip: str) -> None:
    """
    检查 IP 是否被锁定（连续 5 次登录失败锁定 15 分钟）
    """
    redis = await get_redis()
    key = f"lockout:{ip}"
    locked = await redis.get(key)
    if locked:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": 42901,
                "message": "登录失败次数过多，请 15 分钟后再试",
                "data": None,
            },
        )


async def record_login_failure(ip: str) -> None:
    """
    记录一次登录失败。

    B017 修复：使用 Redis Lua 脚本保证 INCR + EXPIRE 原子性，
    避免竞态条件导致计数不准确。
    """
    redis = await get_redis()
    key = f"login_fail:{ip}"
    lockout_key = f"lockout:{ip}"

    # Lua 脚本：原子性地递增计数并设置过期时间，达到阈值则触发锁定
    lua_script = """
    local count = redis.call('INCR', KEYS[1])
    -- 仅在第一次设置过期时间（窗口 900 秒）
    if count == 1 then
        redis.call('EXPIRE', KEYS[1], 900)
    end
    -- 达到 5 次则锁定
    if count >= 5 then
        redis.call('SET', KEYS[2], '1', 'EX', 900)
        redis.call('DEL', KEYS[1])
    end
    return count
    """
    await redis.eval(lua_script, 2, key, lockout_key)


async def clear_login_failure(ip: str) -> None:
    """登录成功后清除失败计数"""
    redis = await get_redis()
    await redis.delete(f"login_fail:{ip}")


# ============================================================
# Token 黑名单（用于 Refresh Token 轮换和注销）
# ============================================================

async def add_token_to_blacklist(jti: str, ttl_seconds: int) -> None:
    """
    将 Token 的 jti 加入 Redis 黑名单。

    Args:
        jti: Token 的唯一标识
        ttl_seconds: 过期时间（秒），应与 Token 剩余有效期一致
    """
    redis = await get_redis()
    key = f"token_blacklist:{jti}"
    await redis.set(key, "1", ex=ttl_seconds)


async def is_token_blacklisted(jti: str) -> bool:
    """检查 Token 是否在黑名单中"""
    redis = await get_redis()
    key = f"token_blacklist:{jti}"
    return await redis.exists(key) > 0
