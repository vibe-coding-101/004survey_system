"""
数据统计路由

统计概览、题目维度统计、答卷明细、数据导出。
"""

from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.rate_limit import check_export_rate_limit
from app.database import get_db
from app.models.user import User
from app.services.statistics_service import StatisticsService

router = APIRouter()


@router.get("/surveys/{survey_id}/stats/overview")
async def get_stats_overview(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """统计概览"""
    service = StatisticsService(db)
    result = await service.get_overview(survey_id, current_user.id)
    return {"code": 200, "message": "success", "data": result.model_dump()}


@router.get("/surveys/{survey_id}/stats/questions")
async def get_question_stats(
    survey_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """题目维度统计"""
    service = StatisticsService(db)
    result = await service.get_question_stats(survey_id, current_user.id)
    return {"code": 200, "message": "success", "data": result}


@router.get("/surveys/{survey_id}/responses")
async def list_responses(
    survey_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """答卷明细列表"""
    service = StatisticsService(db)
    result = await service.list_responses(
        survey_id, current_user.id, page, page_size, start_date, end_date
    )
    return {"code": 200, "message": "success", "data": result}


@router.get("/surveys/{survey_id}/responses/{response_id}")
async def get_response_detail(
    survey_id: UUID,
    response_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """单条答卷详情"""
    service = StatisticsService(db)
    result = await service.get_response_detail(
        survey_id, response_id, current_user.id
    )
    return {"code": 200, "message": "success", "data": result}


@router.get("/surveys/{survey_id}/export")
async def export_data(
    survey_id: UUID,
    format: str = Query("xlsx", pattern=r"^(xlsx|csv)$"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """导出数据"""
    await check_export_rate_limit(str(current_user.id))

    service = StatisticsService(db)
    content, filename, content_type = await service.export_data(
        survey_id, current_user.id, format, start_date, end_date
    )

    import io
    return StreamingResponse(
        io.BytesIO(content),
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
