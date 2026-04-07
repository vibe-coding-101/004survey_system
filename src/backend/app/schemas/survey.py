"""
问卷相关 Pydantic Schema

包含问卷 CRUD、题目、发布信息等请求/响应模型。
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# ============================================================
# 题目
# ============================================================

class OptionItem(BaseModel):
    """选项"""
    id: str = Field(..., min_length=1, max_length=50)
    content: str = Field(..., min_length=1, max_length=500)


class QuestionBase(BaseModel):
    """题目基础 Schema"""
    id: Optional[UUID] = None
    sort_order: int = Field(..., ge=1, description="排序序号")
    question_type: str = Field(
        ..., pattern=r"^(radio|checkbox|text|rating|select)$",
        description="题型",
    )
    title: str = Field(..., min_length=1, max_length=200, description="题干")
    options: Optional[list[OptionItem]] = Field(
        None, description="选项列表，填空题无此项",
    )
    required: bool = Field(True, description="是否必填")
    settings: dict = Field(default_factory=dict, description="扩展设置")

    @field_validator("options")
    @classmethod
    def validate_options(cls, v: Optional[list[OptionItem]], info) -> Optional[list[OptionItem]]:
        """选择题和下拉题必须有选项"""
        question_type = info.data.get("question_type")
        if question_type in ("radio", "checkbox", "select") and (not v or len(v) == 0):
            raise ValueError("选择题和下拉题必须有至少一个选项")
        return v


class QuestionResponse(BaseModel):
    """题目响应"""
    id: UUID
    sort_order: int
    question_type: str
    title: str
    options: Optional[list[OptionItem]] = None
    required: bool
    settings: dict

    model_config = {"from_attributes": True}


# ============================================================
# 问卷
# ============================================================

class SurveyCreateRequest(BaseModel):
    """创建问卷请求"""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)


class SurveyUpdateRequest(BaseModel):
    """更新问卷请求"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    settings: Optional[dict] = None
    password: Optional[str] = Field(None, max_length=50, description="null 表示取消密码保护")
    response_limit: Optional[int] = Field(None, ge=1, description="回收上限")
    expired_at: Optional[datetime] = Field(None, description="截止时间")
    questions: Optional[list[QuestionBase]] = None


class SurveyListQuery(BaseModel):
    """问卷列表查询参数"""
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    status: Optional[str] = Field(None, pattern=r"^(draft|collecting|closed)$")
    keyword: Optional[str] = Field(None, max_length=200)
    sort_by: str = Field("updated_at", pattern=r"^(created_at|updated_at|response_count)$")
    sort_order: str = Field("desc", pattern=r"^(asc|desc)$")


class SurveyListItem(BaseModel):
    """问卷列表项"""
    id: UUID
    title: str
    status: str
    share_code: Optional[str] = None
    response_count: int
    question_count: int = 0
    published_at: Optional[datetime] = None
    expired_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SurveyDetail(BaseModel):
    """问卷详情（含题目）"""
    id: UUID
    title: str
    description: Optional[str] = None
    status: str
    share_code: Optional[str] = None
    password: Optional[str] = Field(None, description="始终返回 null")
    settings: dict = {}
    response_limit: Optional[int] = None
    expired_at: Optional[datetime] = None
    response_count: int = 0
    published_at: Optional[datetime] = None
    questions: list[QuestionResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("password")
    @classmethod
    def mask_password(cls, v):
        """B009: 强制 password 字段始终返回 null，防止泄露 bcrypt 哈希"""
        return None


# ============================================================
# 发布相关
# ============================================================

class PublishResponse(BaseModel):
    """发布问卷响应"""
    id: UUID
    status: str
    share_code: str
    share_url: str
    qr_code_url: str
    published_at: datetime

    model_config = {"from_attributes": True}


class PublishInfoResponse(BaseModel):
    """发布信息响应"""
    share_code: str
    share_url: str
    qr_code_url: str
    miniapp_qr_code_url: Optional[str] = None


class CloseResponse(BaseModel):
    """停止收集响应"""
    id: UUID
    status: str

    model_config = {"from_attributes": True}
