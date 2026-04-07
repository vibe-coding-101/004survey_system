"""
题目模型

与问卷一对多关系，选项使用 JSONB 存储以支持灵活题型扩展。
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Question(Base):
    __tablename__ = "questions"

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
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="排序序号",
    )
    question_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="题型: radio | checkbox | text | rating | select",
    )
    title: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="题干",
    )
    options: Mapped[Optional[list]] = mapped_column(
        JSONB,
        nullable=True,
        comment='选项列表 [{"id": "xxx", "content": "选项A"}]，填空题无此项',
    )
    required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="是否必填",
    )
    settings: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment="扩展设置（最大长度、评分范围等）",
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
    survey: Mapped["Survey"] = relationship(
        "Survey", back_populates="questions",
        primaryjoin="foreign(Question.survey_id) == Survey.id",
    )

    # ---------- 索引 ----------
    __table_args__ = (
        Index("ix_questions_survey_id_sort_order", "survey_id", "sort_order"),
    )

    def __repr__(self) -> str:
        return f"<Question {self.id} type={self.question_type} title={self.title!r}>"
