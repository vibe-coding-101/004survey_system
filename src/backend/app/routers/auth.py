"""
认证路由

注册、登录、微信登录、验证码、密码重置/修改、Token 刷新。
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_client_ip
from app.core.exceptions import AppException
from app.core.rate_limit import (
    check_register_rate_limit,
    check_login_rate_limit,
    check_send_verification_rate_limit,
    check_password_reset_rate_limit,
)
from app.database import get_db
from app.models.user import User
from app.schemas.user import (
    RegisterRequest,
    LoginRequest,
    WechatLoginRequest,
    SendVerificationRequest,
    PasswordResetRequest,
    PasswordChangeRequest,
    RefreshTokenRequest,
    UserInfo,
    TokenData,
    RefreshTokenData,
    ResponseBase,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", status_code=201)
async def register(
    req: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """邮箱注册"""
    ip = get_client_ip(request)
    await check_register_rate_limit(ip)

    service = AuthService(db)
    result = await service.register(req)
    return {"code": 201, "message": "注册成功", "data": result.model_dump()}


@router.post("/send-verification")
async def send_verification(
    req: SendVerificationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """发送邮箱验证码"""
    ip = get_client_ip(request)
    await check_send_verification_rate_limit(req.email, ip)

    # 实际发送验证码到 Redis 并发邮件
    from app.core.rate_limit import get_redis
    import secrets
    import logging

    redis = await get_redis()
    code = f"{secrets.randbelow(1000000):06d}"
    key = f"verification:{req.purpose}:{req.email}"
    await redis.set(key, code, ex=300)  # 5 分钟过期

    # 发送验证码邮件
    from app.services.email_service import send_verification_email
    try:
        await send_verification_email(req.email, code, req.purpose)
    except Exception:
        # 邮件发送失败时删除 Redis 中的验证码，避免残留
        await redis.delete(key)
        raise AppException(code=50003, message="验证码发送失败，请稍后重试", status_code=500)

    return {"code": 200, "message": "验证码已发送", "data": None}


@router.post("/login")
async def login(
    req: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """邮箱登录"""
    ip = get_client_ip(request)
    await check_login_rate_limit(ip)

    service = AuthService(db)
    result = await service.login(req, ip)
    return {"code": 200, "message": "登录成功", "data": result.model_dump()}


@router.post("/wechat/login")
async def wechat_login(
    req: WechatLoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """微信登录"""
    ip = get_client_ip(request)
    await check_login_rate_limit(ip)

    service = AuthService(db)
    result = await service.wechat_login(req, ip)
    return {"code": 200, "message": "登录成功", "data": result.model_dump()}


@router.post("/refresh")
async def refresh_token(
    req: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """刷新 Token"""
    service = AuthService(db)
    result = await service.refresh_token(req)
    return {"code": 200, "message": "success", "data": result.model_dump()}


@router.post("/logout")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """注销/退出登录：将当前 Access Token 加入黑名单"""
    from app.core.rate_limit import add_token_to_blacklist
    from app.core.security import decode_token

    # 从请求头提取 Token 并获取 jti
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")
    payload = decode_token(token)
    jti = payload.get("jti")
    exp = payload.get("exp", 0)

    if jti:
        # TTL 设为 Token 剩余有效期
        from datetime import timezone
        remaining_ttl = int(exp - __import__("datetime").datetime.now(timezone.utc).timestamp())
        if remaining_ttl > 0:
            await add_token_to_blacklist(jti, remaining_ttl)

    return {"code": 200, "message": "退出成功", "data": None}


@router.post("/password/reset")
async def reset_password(
    req: PasswordResetRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """密码重置"""
    ip = get_client_ip(request)
    await check_password_reset_rate_limit(ip)

    service = AuthService(db)
    await service.reset_password(req)
    return {"code": 200, "message": "密码重置成功", "data": None}


@router.put("/password/change")
async def change_password(
    req: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """修改密码（需登录）"""
    service = AuthService(db)
    await service.change_password(current_user.id, req)
    return {"code": 200, "message": "密码修改成功", "data": None}
