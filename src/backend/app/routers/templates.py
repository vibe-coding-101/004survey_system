"""
模板路由（MVP 预留）

仅提供接口骨架，前端不展示模板市场。
"""

from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.exceptions import AppException
from app.database import get_db
from app.models.user import User
from app.models.template import Template
from app.schemas.survey import SurveyDetail
from app.services.survey_service import SurveyService

router = APIRouter()


@router.get("")
async def list_templates(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取模板列表"""
    conditions = [Template.status == "active"]
    if category:
        conditions.append(Template.category == category)
    if keyword:
        conditions.append(Template.title.ilike(f"%{keyword}%"))

    # 总数
    total_result = await db.execute(
        select(func.count()).select_from(Template).where(*conditions)
    )
    total = total_result.scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    stmt = (
        select(Template)
        .where(*conditions)
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    templates = result.scalars().all()

    items = []
    for t in templates:
        q_count = len(t.questions) if isinstance(t.questions, list) else 0
        items.append({
            "id": str(t.id),
            "title": t.title,
            "description": t.description,
            "category": t.category,
            "cover_url": t.cover_url,
            "use_count": t.use_count,
            "question_count": q_count,
        })

    total_pages = (total + page_size - 1) // page_size
    return {
        "code": 200,
        "message": "success",
        "data": {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        },
    }


@router.get("/{template_id}")
async def get_template_detail(
    template_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取模板详情"""
    result = await db.execute(
        select(Template).where(Template.id == template_id)
    )
    template = result.scalar_one_or_none()

    if not template:
        raise AppException(code=40401, message="模板不存在", status_code=404)

    return {
        "code": 200,
        "message": "success",
        "data": {
            "id": str(template.id),
            "title": template.title,
            "description": template.description,
            "category": template.category,
            "questions": template.questions,
            "cover_url": template.cover_url,
            "use_count": template.use_count,
            "is_official": template.is_official,
        },
    }


@router.post("/from-template/{template_id}", status_code=201)
async def create_from_template(
    template_id: UUID,
    title: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """从模板创建问卷"""
    result = await db.execute(
        select(Template).where(Template.id == template_id)
    )
    template = result.scalar_one_or_none()

    if not template:
        raise AppException(code=40401, message="模板不存在", status_code=404)

    # 使用模板标题或自定义标题
    survey_title = title or template.title

    service = SurveyService(db)
    from app.schemas.survey import SurveyCreateRequest
    survey_result = await service.create_survey(
        current_user.id,
        SurveyCreateRequest(title=survey_title, description=template.description),
    )

    # 增加模板使用计数
    template.use_count += 1

    return {
        "code": 201,
        "message": "创建成功",
        "data": survey_result.model_dump(),
    }
