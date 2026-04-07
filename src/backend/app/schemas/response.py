"""
答卷与统计相关 Pydantic Schema
"""

from datetime import datetime
from typing import Any, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

# ============================================================
# 公开接口 - 问卷填写
# ============================================================


class PublicSurveyDetail(BaseModel):
    """公开问卷详情（填写者视角）"""

    title: str
    description: Optional[str] = None
    status: str
    has_password: bool = False
    brand_logo_url: Optional[str] = None
    theme_color: Optional[str] = None
    questions: list[dict] = []


class PasswordVerifyRequest(BaseModel):
    """密码校验请求"""

    password: str = Field(..., min_length=1, max_length=50)


class AnswerItem(BaseModel):
    """单个答案"""

    question_id: str
    value: Union[str, list[str], int]

    @field_validator("value")
    @classmethod
    def validate_value(cls, v):
        if isinstance(v, str) and len(v) > 5000:
            raise ValueError("文本答案不能超过 5000 字符")
        if isinstance(v, list):
            for item in v:
                if not isinstance(item, str):
                    raise ValueError("多选项值必须为字符串")
        return v


class SurveySubmitRequest(BaseModel):
    """提交问卷请求"""

    answers: list[AnswerItem] = Field(..., min_length=1)
    duration_seconds: int = Field(0, ge=0, le=7200)
    password: Optional[str] = Field(None, max_length=50)


class SubmitSuccessResponse(BaseModel):
    """提交成功响应"""

    thank_you_message: Optional[str] = None
    redirect_url: Optional[str] = None


# ============================================================
# 统计相关
# ============================================================


class DailyTrendItem(BaseModel):
    """每日趋势"""

    date: str
    count: int


class StatsOverview(BaseModel):
    """统计概览"""

    total_responses: int = 0
    completion_rate: float = 0.0
    avg_duration_seconds: int = 0
    today_responses: int = 0
    week_responses: int = 0
    daily_trend: list[DailyTrendItem] = []


class OptionStatItem(BaseModel):
    """选项统计项"""

    option_id: str
    content: str
    count: int
    percentage: float


class ScoreDistribution(BaseModel):
    """评分分布"""

    score: int
    count: int


class QuestionStat(BaseModel):
    """题目维度统计"""

    question_id: str
    title: str
    question_type: str
    response_count: int
    stats: dict


class QuestionStatsResponse(BaseModel):
    """题目统计响应"""

    questions: list[QuestionStat]


# ============================================================
# 答卷明细
# ============================================================


class ResponseListItem(BaseModel):
    """答卷列表项"""

    id: UUID
    ip_address: Optional[str] = None
    duration_seconds: int
    submitted_at: datetime
    answers_preview: dict = {}

    model_config = {"from_attributes": True}


class AnswerDetail(BaseModel):
    """答案详情"""

    question_id: str
    question_title: str
    question_type: str
    value: Any
    value_display: Optional[str] = None


class ResponseDetail(BaseModel):
    """答卷详情"""

    id: UUID
    survey_id: UUID
    duration_seconds: int
    submitted_at: datetime
    answers: list[AnswerDetail]

    model_config = {"from_attributes": True}
