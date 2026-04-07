"""
公开接口路由

面向填写者，无需登录。
包含问卷填写信息获取、密码校验、问卷提交。
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_client_ip, get_user_agent
from app.core.rate_limit import (
    check_public_query_rate_limit,
    check_verify_password_rate_limit,
    check_submit_rate_limit,
)
from app.database import get_db
from app.schemas.response import (
    PasswordVerifyRequest,
    SurveySubmitRequest,
)
from app.services.survey_service import SurveyService

router = APIRouter()


@router.get("/surveys/{share_code}")
async def get_public_survey(
    share_code: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """获取问卷填写信息（公开接口）"""
    ip = get_client_ip(request)
    await check_public_query_rate_limit(ip)

    service = SurveyService(db)
    result = await service.get_public_survey(share_code)
    return {"code": 200, "message": "success", "data": result}


@router.post("/surveys/{share_code}/verify")
async def verify_survey_password(
    share_code: str,
    req: PasswordVerifyRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """问卷密码校验"""
    ip = get_client_ip(request)
    await check_verify_password_rate_limit(ip, share_code)

    service = SurveyService(db)
    survey_data = await service.verify_survey_password(share_code, req.password)
    return {
        "code": 200,
        "message": "验证通过",
        "data": {"verified": True, "survey": survey_data},
    }


@router.post("/surveys/{share_code}/submit")
async def submit_survey(
    share_code: str,
    req: SurveySubmitRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """提交问卷"""
    ip = get_client_ip(request)
    ua = get_user_agent(request)
    await check_submit_rate_limit(ip)

    service = SurveyService(db)
    result = await service.submit_response(
        share_code=share_code,
        answers=[ans.model_dump() for ans in req.answers],
        duration_seconds=req.duration_seconds,
        password=req.password,
        ip=ip,
        user_agent=ua,
    )
    return {"code": 200, "message": "提交成功", "data": result}
