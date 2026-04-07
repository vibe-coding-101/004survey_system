"""
问卷管理路由

问卷 CRUD、发布、停止收集、复制、发布信息查询。
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, PaginationParams
from app.database import get_db
from app.models.user import User
from app.schemas.survey import (
    SurveyCreateRequest,
    SurveyUpdateRequest,
)
from app.services.survey_service import SurveyService

router = APIRouter()


@router.post("", status_code=201)
async def create_survey(
    req: SurveyCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """创建问卷"""
    service = SurveyService(db)
    result = await service.create_survey(current_user.id, req)
    return {"code": 201, "message": "创建成功", "data": result.model_dump()}


@router.get("")
async def list_surveys(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str = Query(None, pattern=r"^(draft|collecting|closed)$"),
    keyword: str = Query(None, max_length=200),
    sort_by: str = Query("updated_at", pattern=r"^(created_at|updated_at|response_count)$"),
    sort_order: str = Query("desc", pattern=r"^(asc|desc)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取问卷列表"""
    service = SurveyService(db)
    result = await service.list_surveys(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        status=status,
        keyword=keyword,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    # 序列化 items
    items_data = [item.model_dump() for item in result["items"]]
    result["items"] = items_data
    return {"code": 200, "message": "success", "data": result}


@router.get("/{survey_id}")
async def get_survey_detail(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取问卷详情（含题目）"""
    service = SurveyService(db)
    result = await service.get_survey_detail(survey_id, current_user.id)
    return {"code": 200, "message": "success", "data": result.model_dump()}


@router.put("/{survey_id}")
async def update_survey(
    survey_id: UUID,
    req: SurveyUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新问卷"""
    service = SurveyService(db)
    result = await service.update_survey(survey_id, current_user.id, req)
    return {"code": 200, "message": "success", "data": result.model_dump()}


@router.delete("/{survey_id}", status_code=204)
async def delete_survey(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """删除问卷"""
    service = SurveyService(db)
    await service.delete_survey(survey_id, current_user.id)
    return Response(status_code=204)


@router.post("/{survey_id}/publish")
async def publish_survey(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """发布问卷"""
    service = SurveyService(db)
    result = await service.publish_survey(survey_id, current_user.id)
    return {"code": 200, "message": "发布成功", "data": result.model_dump()}


@router.post("/{survey_id}/close")
async def close_survey(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """停止收集"""
    service = SurveyService(db)
    result = await service.close_survey(survey_id, current_user.id)
    return {"code": 200, "message": "已停止收集", "data": result.model_dump()}


@router.post("/{survey_id}/duplicate", status_code=201)
async def duplicate_survey(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """复制问卷"""
    service = SurveyService(db)
    result = await service.duplicate_survey(survey_id, current_user.id)
    return {"code": 201, "message": "创建成功", "data": result.model_dump()}


@router.get("/{survey_id}/publish-info")
async def get_publish_info(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取发布信息"""
    service = SurveyService(db)
    result = await service.get_publish_info(survey_id, current_user.id)
    return {"code": 200, "message": "success", "data": result.model_dump()}
