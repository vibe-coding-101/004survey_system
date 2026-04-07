"""
安全工具模块

JWT 双 Token 生成/验证、bcrypt 密码哈希/校验。
"""

import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from app.config import settings


# ============================================================
# 密码处理
# ============================================================

def hash_password(password: str) -> str:
    """
    使用 bcrypt 对密码进行哈希，cost factor = 12。
    禁止明文存储。
    """
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """校验密码是否匹配"""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


# ============================================================
# JWT Token
# ============================================================

def create_access_token(user_id: str) -> dict:
    """
    创建 Access Token（短期，默认 15 分钟）
    返回 {"token": str, "expires_in": int}
    """
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.now(timezone.utc) + expires_delta
    jti = str(uuid.uuid4())
    payload = {
        "sub": user_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
        "jti": jti,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return {
        "token": token,
        "expires_in": int(expires_delta.total_seconds()),
        "jti": jti,
    }


def create_refresh_token(user_id: str) -> dict:
    """
    创建 Refresh Token（长期，默认 7 天）
    返回 {"token": str, "expires_in": int}
    """
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    expire = datetime.now(timezone.utc) + expires_delta
    jti = str(uuid.uuid4())
    payload = {
        "sub": user_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
        "jti": jti,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return {
        "token": token,
        "expires_in": int(expires_delta.total_seconds()),
        "jti": jti,
    }


def decode_token(token: str) -> dict:
    """
    解码并验证 JWT Token。
    成功返回 payload dict。
    失败抛出 JWTError。
    """
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def create_token_pair(user_id: str) -> dict:
    """
    创建 Access Token + Refresh Token 对。
    返回前端需要的完整 Token 数据。
    """
    access = create_access_token(user_id)
    refresh = create_refresh_token(user_id)
    return {
        "access_token": access["token"],
        "refresh_token": refresh["token"],
        "token_type": "bearer",
        "expires_in": access["expires_in"],
    }
