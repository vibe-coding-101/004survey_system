"""
认证服务

处理注册、登录、微信登录、密码重置、Token 刷新等业务逻辑。
"""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import AppException
from app.core.security import (
    create_token_pair,
    create_refresh_token,
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.rate_limit import (
    check_login_lockout,
    record_login_failure,
    clear_login_failure,
)
from app.models.user import User
from app.schemas.user import (
    RegisterRequest,
    LoginRequest,
    WechatLoginRequest,
    PasswordResetRequest,
    PasswordChangeRequest,
    RefreshTokenRequest,
    UserInfo,
    TokenData,
    RefreshTokenData,
)

logger = logging.getLogger(__name__)


class AuthService:
    """认证服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, req: RegisterRequest) -> TokenData:
        """
        邮箱注册

        校验流程：
        1. 验证码校验（从 Redis 读取）
        2. 邮箱唯一性校验
        3. 创建用户
        4. 返回 Token
        """
        # 1. 校验验证码
        await self._verify_code(req.email, req.verification_code, "register")

        # 2. 检查邮箱是否已注册
        existing = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        if existing.scalar_one_or_none():
            raise AppException(
                code=40902, message="邮箱已被注册", status_code=409
            )

        # 3. 创建用户
        user = User(
            email=req.email,
            password_hash=hash_password(req.password),
            nickname=req.nickname,
        )
        self.db.add(user)
        await self.db.flush()

        # 4. 返回 Token
        token_data = create_token_pair(str(user.id))
        return TokenData(
            user=UserInfo.model_validate(user),
            **token_data,
        )

    async def login(self, req: LoginRequest, ip: str) -> TokenData:
        """
        邮箱登录

        校验流程：
        1. IP 锁定检查
        2. 查询用户
        3. 密码校验
        4. 账号状态检查
        5. 返回 Token
        """
        # 1. 检查 IP 是否被锁定
        await check_login_lockout(ip)

        # 2. 查询用户
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        user = result.scalar_one_or_none()

        # 3. 校验密码
        if not user or not user.password_hash:
            await record_login_failure(ip)
            raise AppException(
                code=40103, message="邮箱或密码错误", status_code=401
            )

        if not verify_password(req.password, user.password_hash):
            await record_login_failure(ip)
            raise AppException(
                code=40103, message="邮箱或密码错误", status_code=401
            )

        # 4. 状态检查
        if user.status != "active":
            raise AppException(
                code=40003, message="账号已被禁用", status_code=403
            )

        # 5. 登录成功，清除失败计数
        await clear_login_failure(ip)

        token_data = create_token_pair(str(user.id))
        return TokenData(
            user=UserInfo.model_validate(user),
            **token_data,
        )

    async def wechat_login(self, req: WechatLoginRequest, ip: str) -> TokenData:
        """
        微信登录

        流程：
        1. 使用 code 调用微信 API 换取 OpenID
        2. 根据 OpenID 查找或创建用户
        3. 返回 Token
        """
        # 1. 调用微信 API
        openid = await self._get_wechat_openid(req.code)
        if not openid:
            raise AppException(
                code=40003, message="微信 code 无效或已过期", status_code=400
            )

        # 2. 查找或创建用户
        result = await self.db.execute(
            select(User).where(User.wechat_openid == openid)
        )
        user = result.scalar_one_or_none()
        is_new = False

        if not user:
            user = User(
                wechat_openid=openid,
                nickname=req.nickname or "微信用户",
                avatar_url=req.avatar_url,
            )
            self.db.add(user)
            await self.db.flush()
            is_new = True
        else:
            # 更新昵称和头像（如果传入了新的）
            if req.nickname:
                user.nickname = req.nickname
            if req.avatar_url:
                user.avatar_url = req.avatar_url

        # 3. 返回 Token
        token_data = create_token_pair(str(user.id))
        user_info = UserInfo.model_validate(user)
        return TokenData(user=user_info, **token_data)

    async def refresh_token(self, req: RefreshTokenRequest) -> RefreshTokenData:
        """
        刷新 Token

        校验 Refresh Token 有效性，签发新的双 Token。
        Refresh Token 轮换：旧的立即失效。
        """
        try:
            payload = decode_token(req.refresh_token)
        except Exception:
            raise AppException(
                code=40103, message="Refresh Token 无效或已过期", status_code=401
            )

        if payload.get("type") != "refresh":
            raise AppException(
                code=40103, message="Token 类型错误", status_code=401
            )

        user_id = payload.get("sub")
        if not user_id:
            raise AppException(
                code=40103, message="Token 无效", status_code=401
            )

        # B007: 检查旧 Refresh Token 是否已在黑名单中（防止重放）
        from app.core.rate_limit import is_token_blacklisted, add_token_to_blacklist
        old_jti = payload.get("jti")
        if old_jti and await is_token_blacklisted(old_jti):
            raise AppException(
                code=40103, message="Refresh Token 已失效，请重新登录", status_code=401
            )

        # 将旧 Refresh Token 加入黑名单
        # TTL 设为 Refresh Token 的剩余有效期
        old_exp = payload.get("exp", 0)
        from datetime import timezone
        remaining_ttl = int(old_exp - datetime.now(timezone.utc).timestamp())
        if old_jti and remaining_ttl > 0:
            await add_token_to_blacklist(old_jti, remaining_ttl)

        # 签发新的 Token 对（轮换）
        new_tokens = create_token_pair(user_id)
        return RefreshTokenData(**new_tokens)

    async def reset_password(self, req: PasswordResetRequest) -> None:
        """
        密码重置（无需登录）
        """
        # 校验验证码
        await self._verify_code(req.email, req.verification_code, "reset_password")

        # 查找用户
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        user = result.scalar_one_or_none()
        if not user:
            raise AppException(
                code=40401, message="邮箱未注册", status_code=404
            )

        user.password_hash = hash_password(req.new_password)

    async def change_password(
        self, user_id: UUID, req: PasswordChangeRequest
    ) -> None:
        """
        修改密码（已登录）
        """
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise AppException(code=40401, message="用户不存在", status_code=404)

        if not user.password_hash or not verify_password(
            req.old_password, user.password_hash
        ):
            raise AppException(
                code=40103, message="旧密码错误", status_code=401
            )

        user.password_hash = hash_password(req.new_password)

    # ---------- 私有方法 ----------

    async def _verify_code(
        self, email: str, code: str, purpose: str
    ) -> None:
        """从 Redis 校验验证码"""
        import hmac
        from app.core.rate_limit import get_redis

        redis = await get_redis()
        key = f"verification:{purpose}:{email}"
        stored_code = await redis.get(key)
        if not stored_code or not hmac.compare_digest(stored_code, code):
            raise AppException(
                code=40003, message="验证码错误或已过期", status_code=400
            )
        # 验证成功后删除
        await redis.delete(key)

    async def _get_wechat_openid(self, code: str) -> Optional[str]:
        """调用微信 API 获取 OpenID"""
        url = "https://api.weixin.qq.com/sns/jscode2session"
        params = {
            "appid": settings.WECHAT_APP_ID,
            "secret": settings.WECHAT_APP_SECRET,
            "js_code": code,
            "grant_type": "authorization_code",
        }
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(url, params=params)
                data = resp.json()

            # B016: 检查微信 API 返回的 errcode
            errcode = data.get("errcode")
            if errcode:
                errmsg = data.get("errmsg", "unknown error")
                logger.error(
                    f"微信 API 返回错误: errcode={errcode}, errmsg={errmsg}"
                )
                # errcode=-1 为系统繁忙，返回 500；其他为业务错误，返回 400
                if errcode == -1:
                    raise AppException(
                        code=50001,
                        message="微信服务暂时不可用，请稍后重试",
                        status_code=500,
                    )
                # 40029=code无效, 40163=code已使用 等
                raise AppException(
                    code=40003,
                    message=f"微信 code 无效或已过期",
                    status_code=400,
                )

            return data.get("openid")
        except AppException:
            raise
        except Exception as e:
            logger.error(f"微信 API 调用失败: {e}")
            return None
