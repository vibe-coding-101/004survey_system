"""
FastAPI 依赖注入模块

提供获取当前用户、数据库会话、分页参数等通用依赖。
"""

import logging
from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.database import get_db
from app.models.user import User

logger = logging.getLogger(__name__)

# Bearer Token 提取器
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    从 Authorization 头中解析 JWT，返回当前用户。
    校验 Token 有效性、黑名单、用户状态。
    """
    token = credentials.credentials
    try:
        payload = decode_token(token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": 40103,
                "message": "Token 无效或已过期",
            },
        )

    # 校验 Token 类型
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": 40103, "message": "Token 类型错误"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": 40103, "message": "Token 无效"},
        )

    # B008: 检查 Access Token 是否在黑名单中（注销后失效）
    from app.core.rate_limit import is_token_blacklisted
    jti = payload.get("jti")
    if jti and await is_token_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": 40103, "message": "Token 已失效，请重新登录"},
        )

    # 查询用户
    result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": 40401, "message": "用户不存在"},
        )

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": 40003, "message": "账号已被禁用"},
        )

    return user


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    ),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """可选鉴权 — 有 Token 则解析，无 Token 返回 None"""
    if not credentials:
        return None
    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None


# ---------- 分页参数 ----------

class PaginationParams:
    """分页查询参数"""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    ):
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


# ---------- 客户端信息 ----------

def get_client_ip(request: Request) -> str:
    """
    获取客户端 IP。

    B013 修复：取 X-Forwarded-For 最后一个值（最靠近可信代理添加的），
    而非第一个值（可被客户端任意伪造）。
    如果没有代理头，则使用 request.client.host。
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # 取最后一个值（由最近的可信代理添加）
        return forwarded.split(",")[-1].strip()
    if request.client:
        return request.client.host
    return "unknown"


def get_user_agent(request: Request) -> str:
    """获取 User-Agent"""
    return request.headers.get("User-Agent", "")
