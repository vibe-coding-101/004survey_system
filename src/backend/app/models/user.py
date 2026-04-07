"""
用户模型

存储用户基本信息，支持邮箱登录和微信登录两种方式。
密码使用 bcrypt 哈希存储，禁止明文。
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True,
        comment="邮箱，微信登录用户可无邮箱",
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        unique=True,
        nullable=True,
        index=True,
        comment="手机号",
    )
    wechat_openid: Mapped[Optional[str]] = mapped_column(
        String(100),
        unique=True,
        nullable=True,
        index=True,
        comment="微信 OpenID",
    )
    avatar_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="头像 URL",
    )
    nickname: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="昵称",
    )
    password_hash: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="bcrypt 哈希，微信登录用户无密码",
    )
    user_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="personal",
        comment="用户类型: personal | enterprise",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        comment="账号状态: active | disabled",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="软删除时间，NULL 表示未删除",
    )

    # ---------- 关系 ----------
    surveys: Mapped[list["Survey"]] = relationship(
        "Survey", back_populates="user", lazy="selectin",
        primaryjoin="User.id == foreign(Survey.user_id)",
    )

    def __repr__(self) -> str:
        return f"<User {self.id} email={self.email}>"
