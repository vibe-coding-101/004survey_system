"""
答卷模型

每条记录代表一次问卷提交，答案以 JSONB 格式存储。
使用设备指纹（IP + UA hash）配合数据库唯一约束防重复提交。
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Index, Integer, String, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Response(Base):
    __tablename__ = "responses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )
    survey_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        comment="所属问卷 ID",
    )
    submitter_fingerprint: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="提交者指纹（sha256(IP + UA)）",
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45),
        nullable=True,
        comment="IP 地址",
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(1000),
        nullable=True,
        comment="浏览器 User-Agent（B011: 限制最大 1000 字符）",
    )
    duration_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="填写耗时（秒）",
    )
    answers: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        comment='答题数据 [{"question_id": "xxx", "value": "..."}]',
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="软删除时间，NULL 表示未删除",
    )

    # ---------- 关系 ----------
    survey: Mapped["Survey"] = relationship(
        "Survey", back_populates="responses",
        primaryjoin="foreign(Response.survey_id) == Survey.id",
    )

    # ---------- 索引 ----------
    __table_args__ = (
        Index("ix_responses_survey_id_submitted_at", "survey_id", "submitted_at"),
        Index(
            "ix_responses_survey_id_fingerprint",
            "survey_id",
            "submitter_fingerprint",
        ),
        Index(
            "uq_responses_active_survey_fingerprint",
            "survey_id",
            "submitter_fingerprint",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
            sqlite_where=text("deleted_at IS NULL"),
        ),
    )

    def __repr__(self) -> str:
        return f"<Response {self.id} survey={self.survey_id}>"
