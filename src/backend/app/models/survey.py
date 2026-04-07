"""
问卷模型

问卷状态机：draft -> collecting -> closed
发布时生成唯一 share_code（6 位 Base62）。
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Survey(Base):
    __tablename__ = "surveys"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
        comment="创建者 ID",
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="问卷标题",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="问卷描述",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="draft",
        comment="状态: draft | collecting | closed",
    )
    share_code: Mapped[Optional[str]] = mapped_column(
        String(10),
        unique=True,
        nullable=True,
        index=True,
        comment="分享短链标识，发布时生成",
    )
    password: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="访问密码（bcrypt 哈希），可选",
    )
    settings: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment="扩展设置（品牌 Logo、主题色、感谢页等）",
    )
    response_limit: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="回收上限，NULL 表示不限制",
    )
    expired_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="截止时间，NULL 表示不限制",
    )
    response_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="回收数量（冗余计数）",
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="发布时间",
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
    user: Mapped["User"] = relationship(
        "User", back_populates="surveys",
        primaryjoin="foreign(Survey.user_id) == User.id",
    )
    questions: Mapped[list["Question"]] = relationship(
        "Question", back_populates="survey",
        cascade="all, delete-orphan",
        order_by="Question.sort_order",
        lazy="selectin",
        primaryjoin="foreign(Question.survey_id) == Survey.id",
    )
    responses: Mapped[list["Response"]] = relationship(
        "Response", back_populates="survey",
        cascade="all, delete-orphan",
        lazy="noload",
        primaryjoin="foreign(Response.survey_id) == Survey.id",
    )

    # ---------- 索引 ----------
    __table_args__ = (
        Index("ix_surveys_user_id_status", "user_id", "status"),
        Index("ix_surveys_status_expired_at", "status", "expired_at"),
    )

    @property
    def has_password(self) -> bool:
        """是否存在访问密码"""
        return self.password is not None

    def __repr__(self) -> str:
        return f"<Survey {self.id} title={self.title!r} status={self.status}>"
