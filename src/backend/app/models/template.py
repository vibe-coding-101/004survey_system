"""
模板模型

MVP 阶段仅预留表结构和接口骨架，前端不展示模板市场。
"""

from typing import Optional
import uuid
from datetime import datetime

from sqlalchemy import String, Text, Integer, Boolean, DateTime, func, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Template(Base):
    __tablename__ = "templates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )
    title: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="模板标题",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="模板描述",
    )
    category: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="分类（满意度调查、市场调研等）",
    )
    questions: Mapped[list] = mapped_column(
        JSONB, nullable=False,
        comment="题目列表（快照结构）",
    )
    cover_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
        comment="封面图",
    )
    use_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
        comment="使用次数",
    )
    is_official: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="是否官方模板",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active",
        comment="状态: active | disabled",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
        comment="软删除时间，NULL 表示未删除",
    )

    # ---------- 索引 ----------
    __table_args__ = (
        Index("ix_templates_category_status", "category", "status"),
    )

    def __repr__(self) -> str:
        return f"<Template {self.id} title={self.title!r}>"
