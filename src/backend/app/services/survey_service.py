"""
问卷业务逻辑服务

处理问卷 CRUD、题目管理、发布、复制等业务逻辑。
"""

import logging
import secrets
import string
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.core.exceptions import AppException
from app.core.security import hash_password, verify_password
from app.models.survey import Survey
from app.models.question import Question
from app.models.response import Response as ResponseModel
from app.schemas.survey import (
    SurveyCreateRequest,
    SurveyUpdateRequest,
    SurveyListItem,
    SurveyDetail,
    QuestionBase,
    PublishResponse,
    PublishInfoResponse,
    CloseResponse,
)

logger = logging.getLogger(__name__)

# Base62 字符集用于生成 share_code
BASE62_CHARS = string.ascii_letters + string.digits


def generate_share_code(length: int = 6) -> str:
    """生成随机分享码（Base62），使用密码学安全随机数"""
    return "".join(secrets.choice(BASE62_CHARS) for _ in range(length))


class SurveyService:
    """问卷服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ============================================================
    # 问卷 CRUD
    # ============================================================

    async def create_survey(
        self, user_id: UUID, req: SurveyCreateRequest
    ) -> SurveyDetail:
        """创建问卷"""
        survey = Survey(
            user_id=user_id,
            title=req.title,
            description=req.description,
        )
        self.db.add(survey)
        await self.db.flush()

        # 重新加载以获取完整数据
        await self.db.refresh(survey)
        return SurveyDetail.model_validate(survey)

    async def list_surveys(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        sort_by: str = "updated_at",
        sort_order: str = "desc",
    ) -> dict:
        """
        获取问卷列表（分页）

        返回 {"items": [...], "total": int, "page": int, "page_size": int, "total_pages": int}
        """
        # 基础查询
        conditions = [Survey.user_id == user_id]
        if status:
            conditions.append(Survey.status == status)
        if keyword:
            conditions.append(Survey.title.ilike(f"%{keyword}%"))

        # 总数查询
        count_stmt = select(func.count()).select_from(Survey).where(*conditions)
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar() or 0

        # 排序
        sort_column = getattr(Survey, sort_by, Survey.updated_at)
        if sort_order == "desc":
            sort_column = sort_column.desc()
        else:
            sort_column = sort_column.asc()

        # 分页查询
        offset = (page - 1) * page_size
        stmt = (
            select(Survey)
            .where(*conditions)
            .order_by(sort_column)
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        surveys = result.scalars().all()

        # 计算每份问卷的题目数量
        items = []
        for s in surveys:
            item = SurveyListItem(
                id=s.id,
                title=s.title,
                status=s.status,
                share_code=s.share_code,
                response_count=s.response_count,
                question_count=len(s.questions) if s.questions else 0,
                published_at=s.published_at,
                expired_at=s.expired_at,
                created_at=s.created_at,
                updated_at=s.updated_at,
            )
            items.append(item)

        total_pages = (total + page_size - 1) // page_size
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        }

    async def get_survey_detail(self, survey_id: UUID, user_id: UUID) -> SurveyDetail:
        """获取问卷详情（含题目），仅创建者可访问"""
        survey = await self._get_survey_with_owner_check(survey_id, user_id)
        return SurveyDetail.model_validate(survey)

    async def update_survey(
        self, survey_id: UUID, user_id: UUID, req: SurveyUpdateRequest
    ) -> SurveyDetail:
        """
        更新问卷

        含题目批量更新。状态为 collecting 或 closed 时禁止编辑题目。
        """
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        # 更新基本信息
        update_data = req.model_dump(exclude_unset=True, exclude={"questions"})
        for key, value in update_data.items():
            if key == "password" and value is not None:
                value = hash_password(value)
            setattr(survey, key, value)

        # 更新题目
        if req.questions is not None:
            # 状态检查：只有 draft 状态允许编辑题目
            if survey.status != "draft":
                raise AppException(
                    code=40003,
                    message="问卷状态为 collecting 或 closed 时不允许编辑题目",
                    status_code=400,
                )
            await self._update_questions(survey, req.questions)

        await self.db.flush()
        await self.db.refresh(survey)
        return SurveyDetail.model_validate(survey)

    async def delete_survey(self, survey_id: UUID, user_id: UUID) -> None:
        """
        删除问卷

        收集中的问卷不允许直接删除，需先停止收集。
        """
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        if survey.status == "collecting":
            raise AppException(
                code=40003,
                message="收集中的问卷不允许直接删除，需先停止收集",
                status_code=400,
            )

        await self.db.delete(survey)

    # ============================================================
    # 发布与收集
    # ============================================================

    async def publish_survey(self, survey_id: UUID, user_id: UUID) -> PublishResponse:
        """
        发布问卷

        校验：标题不为空、至少一道题目。
        生成 share_code，状态改为 collecting。
        """
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        if survey.status != "draft":
            raise AppException(
                code=40003, message="只有草稿状态的问卷才能发布", status_code=400
            )

        if not survey.title:
            raise AppException(code=40003, message="问卷标题不能为空", status_code=400)

        # 检查是否有题目
        result = await self.db.execute(
            select(func.count())
            .select_from(Question)
            .where(Question.survey_id == survey_id)
        )
        question_count = result.scalar() or 0
        if question_count == 0:
            raise AppException(
                code=40003, message="问卷至少需要一道题目", status_code=400
            )

        # 生成唯一 share_code
        share_code = await self._generate_unique_share_code()
        survey.share_code = share_code
        survey.status = "collecting"
        survey.published_at = datetime.now(timezone.utc)

        await self.db.flush()

        share_url = f"{settings.SHARE_CODE_BASE_URL}/{share_code}"
        qr_code_url = f"/api/v1/surveys/{survey.id}/qr-code"

        return PublishResponse(
            id=survey.id,
            status=survey.status,
            share_code=share_code,
            share_url=share_url,
            qr_code_url=qr_code_url,
            published_at=survey.published_at,
        )

    async def close_survey(self, survey_id: UUID, user_id: UUID) -> CloseResponse:
        """停止收集"""
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        if survey.status != "collecting":
            raise AppException(
                code=40003, message="问卷不处于 collecting 状态", status_code=400
            )

        survey.status = "closed"
        await self.db.flush()

        return CloseResponse(id=survey.id, status=survey.status)

    async def duplicate_survey(self, survey_id: UUID, user_id: UUID) -> SurveyDetail:
        """复制问卷（草稿状态，不含答卷数据）"""
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        # 复制问卷
        new_survey = Survey(
            user_id=user_id,
            title=f"{survey.title}（副本）",
            description=survey.description,
            settings=survey.settings.copy() if survey.settings else {},
            password=None,
            response_limit=survey.response_limit,
            expired_at=survey.expired_at,
        )
        self.db.add(new_survey)
        await self.db.flush()

        # 复制题目
        for q in survey.questions:
            new_q = Question(
                survey_id=new_survey.id,
                sort_order=q.sort_order,
                question_type=q.question_type,
                title=q.title,
                options=q.options.copy() if q.options else None,
                required=q.required,
                settings=q.settings.copy() if q.settings else {},
            )
            self.db.add(new_q)

        await self.db.flush()
        await self.db.refresh(new_survey)
        return SurveyDetail.model_validate(new_survey)

    async def get_publish_info(
        self, survey_id: UUID, user_id: UUID
    ) -> PublishInfoResponse:
        """获取发布信息"""
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        if not survey.share_code:
            raise AppException(code=40003, message="问卷尚未发布", status_code=400)

        return PublishInfoResponse(
            share_code=survey.share_code,
            share_url=f"{settings.SHARE_CODE_BASE_URL}/{survey.share_code}",
            qr_code_url=f"/api/v1/surveys/{survey.id}/qr-code",
            miniapp_qr_code_url=None,
        )

    # ============================================================
    # 公开问卷（填写者视角）
    # ============================================================

    async def get_public_survey(self, share_code: str) -> dict:
        """通过 share_code 获取公开问卷信息（填写者视角）"""
        result = await self.db.execute(
            select(Survey)
            .options(selectinload(Survey.questions))
            .where(Survey.share_code == share_code)
        )
        survey = result.scalar_one_or_none()

        if not survey:
            raise AppException(
                code=40401, message="问卷不存在或已删除", status_code=404
            )

        # 检查问卷状态
        self._check_survey_available(survey)

        # 构造公开响应
        questions_data = []
        for q in survey.questions:
            questions_data.append(
                {
                    "id": str(q.id),
                    "sort_order": q.sort_order,
                    "question_type": q.question_type,
                    "title": q.title,
                    "options": q.options,
                    "required": q.required,
                    "settings": q.settings,
                }
            )

        settings_data = survey.settings or {}
        return {
            "title": survey.title,
            "description": survey.description,
            "status": survey.status,
            "has_password": survey.password is not None,
            "brand_logo_url": settings_data.get("brand_logo_url"),
            "theme_color": settings_data.get("theme_color"),
            "questions": questions_data,
        }

    async def verify_survey_password(self, share_code: str, password: str) -> dict:
        """校验问卷访问密码"""
        result = await self.db.execute(
            select(Survey).where(Survey.share_code == share_code)
        )
        survey = result.scalar_one_or_none()

        if not survey:
            raise AppException(code=40401, message="问卷不存在", status_code=404)

        if not survey.password:
            raise AppException(code=40003, message="该问卷无需密码", status_code=400)

        if not verify_password(password, survey.password):
            raise AppException(code=40103, message="密码错误", status_code=401)

        # 返回问卷信息
        return await self.get_public_survey(share_code)

    async def submit_response(
        self,
        share_code: str,
        answers: list[dict],
        duration_seconds: int,
        password: Optional[str],
        ip: str,
        user_agent: str,
    ) -> dict:
        """
        提交问卷答案

        校验流程：
        1. 问卷状态和可用性
        2. 密码校验
        3. 答案格式校验
        4. 防重复提交
        5. 写入数据库
        """
        # 1. 查询问卷
        result = await self.db.execute(
            select(Survey)
            .options(selectinload(Survey.questions))
            .where(Survey.share_code == share_code)
        )
        survey = result.scalar_one_or_none()

        if not survey:
            raise AppException(
                code=40401, message="问卷不存在或已删除", status_code=404
            )

        # 2. 状态检查
        self._check_survey_available(survey)

        # 3. 密码校验
        if survey.password:
            if not password or not verify_password(password, survey.password):
                raise AppException(code=40103, message="密码错误", status_code=401)

        # 4. 答案校验
        await self._validate_answers(survey, answers)

        # 5. 防重复提交
        from app.core.rate_limit import get_fingerprint

        fingerprint = get_fingerprint(ip, user_agent)
        duplicate_result = await self.db.execute(
            select(ResponseModel.id)
            .where(
                ResponseModel.survey_id == survey.id,
                ResponseModel.submitter_fingerprint == fingerprint,
                ResponseModel.deleted_at.is_(None),
            )
            .limit(1)
        )
        if duplicate_result.scalar_one_or_none():
            raise AppException(
                code=40901,
                message="您已提交过该问卷",
                status_code=409,
            )

        # 6. 写入
        # B011: 截断 user_agent 防止超长
        truncated_ua = user_agent[:1000] if user_agent else ""
        response = ResponseModel(
            survey_id=survey.id,
            submitter_fingerprint=fingerprint,
            ip_address=ip,
            user_agent=truncated_ua,
            duration_seconds=duration_seconds,
            answers=answers,
        )
        self.db.add(response)

        # 更新回收计数
        survey.response_count += 1

        try:
            await self.db.flush()
        except IntegrityError as exc:
            raise AppException(
                code=40901,
                message="您已提交过该问卷",
                status_code=409,
            ) from exc

        # 返回感谢页信息
        settings_data = survey.settings or {}
        return {
            "thank_you_message": settings_data.get("thank_you_message"),
            "redirect_url": settings_data.get("thank_you_redirect_url"),
        }

    # ============================================================
    # 私有方法
    # ============================================================

    async def _get_survey_with_owner_check(
        self, survey_id: UUID, user_id: UUID
    ) -> Survey:
        """获取问卷并校验归属权"""
        result = await self.db.execute(
            select(Survey)
            .options(selectinload(Survey.questions))
            .where(Survey.id == survey_id)
        )
        survey = result.scalar_one_or_none()

        if not survey:
            raise AppException(
                code=40401,
                message="无权访问或资源不存在",
                status_code=404,
            )

        if survey.user_id != user_id:
            raise AppException(
                code=40301,
                message="无权访问或资源不存在",
                status_code=403,
            )

        return survey

    async def _update_questions(
        self, survey: Survey, questions: list[QuestionBase]
    ) -> None:
        """
        批量更新题目（全量替换）

        已有题目传入 id 则更新，新题目不传 id 则创建。
        不在列表中的已有题目将被删除。
        """
        # 获取现有题目 ID
        existing_ids = {q.id for q in survey.questions if q.id}
        incoming_ids = set()

        for q_data in questions:
            if q_data.id:
                # 更新已有题目
                incoming_ids.add(q_data.id)
                result = await self.db.execute(
                    select(Question).where(Question.id == q_data.id)
                )
                existing_q = result.scalar_one_or_none()
                if existing_q and existing_q.survey_id == survey.id:
                    existing_q.sort_order = q_data.sort_order
                    existing_q.question_type = q_data.question_type
                    existing_q.title = q_data.title
                    existing_q.options = (
                        [opt.model_dump() for opt in q_data.options]
                        if q_data.options
                        else None
                    )
                    existing_q.required = q_data.required
                    existing_q.settings = q_data.settings
            else:
                # 创建新题目
                new_q = Question(
                    survey_id=survey.id,
                    sort_order=q_data.sort_order,
                    question_type=q_data.question_type,
                    title=q_data.title,
                    options=(
                        [opt.model_dump() for opt in q_data.options]
                        if q_data.options
                        else None
                    ),
                    required=q_data.required,
                    settings=q_data.settings,
                )
                self.db.add(new_q)

        # 删除不在列表中的已有题目
        to_delete = existing_ids - incoming_ids
        if to_delete:
            await self.db.execute(delete(Question).where(Question.id.in_(to_delete)))

    async def _generate_unique_share_code(self) -> str:
        """生成唯一的 share_code"""
        for _ in range(10):
            code = generate_share_code()
            result = await self.db.execute(
                select(Survey).where(Survey.share_code == code)
            )
            if not result.scalar_one_or_none():
                return code
        raise AppException(code=50001, message="生成分享码失败", status_code=500)

    def _check_survey_available(self, survey: Survey) -> None:
        """检查问卷是否可填写"""
        if survey.status != "collecting":
            raise AppException(code=40003, message="问卷已结束", status_code=400)

        if survey.expired_at and survey.expired_at < datetime.now(timezone.utc):
            raise AppException(code=40003, message="问卷已过期", status_code=400)

        if survey.response_limit and survey.response_count >= survey.response_limit:
            raise AppException(
                code=40003, message="问卷已达到回收上限", status_code=400
            )

    async def _validate_answers(self, survey: Survey, answers: list[dict]) -> None:
        """
        校验提交的答案

        1. 所有必填题必须有答案
        2. question_id 必须属于该问卷
        3. value 类型匹配题型
        """
        # 构建 question map
        question_map = {str(q.id): q for q in survey.questions}
        answered_ids = set()

        for ans in answers:
            q_id = str(ans.get("question_id", ""))
            if q_id not in question_map:
                raise AppException(
                    code=40002,
                    message=f"题目 {q_id} 不属于该问卷",
                    status_code=400,
                )
            answered_ids.add(q_id)

            q = question_map[q_id]
            value = ans.get("value")

            # 类型校验
            if q.question_type in ("radio", "select"):
                if not isinstance(value, str):
                    raise AppException(
                        code=40002,
                        message=f"题目「{q.title}」答案类型错误",
                        status_code=400,
                    )
                # 校验选项是否有效
                if q.options:
                    valid_ids = {opt.get("id") for opt in q.options}
                    if value not in valid_ids:
                        raise AppException(
                            code=40002,
                            message=f"题目「{q.title}」无效选项",
                            status_code=400,
                        )

            elif q.question_type == "checkbox":
                if not isinstance(value, list):
                    raise AppException(
                        code=40002,
                        message=f"题目「{q.title}」答案类型错误",
                        status_code=400,
                    )
                if q.options:
                    valid_ids = {opt.get("id") for opt in q.options}
                    for v in value:
                        if v not in valid_ids:
                            raise AppException(
                                code=40002,
                                message=f"题目「{q.title}」无效选项",
                                status_code=400,
                            )

            elif q.question_type == "rating":
                if not isinstance(value, int):
                    raise AppException(
                        code=40002,
                        message=f"题目「{q.title}」答案类型错误",
                        status_code=400,
                    )
                # 评分范围校验
                min_val = q.settings.get("min", 1) if q.settings else 1
                max_val = q.settings.get("max", 5) if q.settings else 5
                if not (min_val <= value <= max_val):
                    raise AppException(
                        code=40002,
                        message=f"题目「{q.title}」评分超出范围",
                        status_code=400,
                    )

            elif q.question_type == "text":
                if not isinstance(value, str):
                    raise AppException(
                        code=40002,
                        message=f"题目「{q.title}」答案类型错误",
                        status_code=400,
                    )
                if len(value) > 5000:
                    raise AppException(
                        code=40002,
                        message=f"题目「{q.title}」文本不能超过 5000 字符",
                        status_code=400,
                    )

        # 检查必填题是否都已回答
        for q_id, q in question_map.items():
            if q.required and q_id not in answered_ids:
                raise AppException(
                    code=40003,
                    message=f"必填题「{q.title}」未作答",
                    status_code=400,
                )
