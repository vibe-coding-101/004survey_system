"""
用户相关 Pydantic Schema

包含注册、登录、用户信息等请求/响应模型。
"""

import re
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


# ============================================================
# 统一响应包装
# ============================================================

class ResponseBase(BaseModel):
    """统一响应格式"""
    code: int = 200
    message: str = "success"


class PaginatedData(BaseModel):
    """分页数据结构"""
    items: list
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================
# 认证请求
# ============================================================

class RegisterRequest(BaseModel):
    """邮箱注册请求"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=32, description="8-32位密码")
    nickname: str = Field(..., min_length=2, max_length=50, description="2-50位昵称")
    verification_code: str = Field(..., pattern=r"^\d{6}$", description="6位数字验证码")

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """密码必须同时包含字母和数字"""
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("密码必须同时包含字母和数字")
        return v


class LoginRequest(BaseModel):
    """邮箱登录请求"""
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=32)


class WechatLoginRequest(BaseModel):
    """微信登录请求"""
    code: str = Field(..., min_length=1, description="wx.login() 获取的 code")
    nickname: Optional[str] = Field(None, max_length=50)
    avatar_url: Optional[str] = Field(None, max_length=500)


class SendVerificationRequest(BaseModel):
    """发送验证码请求"""
    email: EmailStr
    purpose: str = Field(..., pattern=r"^(register|reset_password)$")


class PasswordResetRequest(BaseModel):
    """密码重置请求"""
    email: EmailStr
    verification_code: str = Field(..., pattern=r"^\d{6}$")
    new_password: str = Field(..., min_length=8, max_length=32)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("密码必须同时包含字母和数字")
        return v


class PasswordChangeRequest(BaseModel):
    """修改密码请求"""
    old_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=32)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("密码必须同时包含字母和数字")
        return v


class RefreshTokenRequest(BaseModel):
    """刷新 Token 请求"""
    refresh_token: str = Field(..., min_length=1)


# ============================================================
# 用户信息
# ============================================================

class UserInfo(BaseModel):
    """用户公开信息（不含敏感字段）"""
    id: UUID
    email: Optional[str] = None
    nickname: str
    avatar_url: Optional[str] = None
    user_type: str = "personal"
    status: str = "active"
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    """更新用户信息请求"""
    nickname: Optional[str] = Field(None, min_length=2, max_length=50)
    avatar_url: Optional[str] = Field(None, max_length=500)


# ============================================================
# Token 响应
# ============================================================

class TokenData(BaseModel):
    """Token 响应数据"""
    user: UserInfo
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshTokenData(BaseModel):
    """刷新 Token 响应数据"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
