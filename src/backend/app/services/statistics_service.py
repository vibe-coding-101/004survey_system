"""
统计服务

处理数据统计概览、题目维度统计、答卷明细查询、数据导出。
"""

import io
import csv
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, and_, extract
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppException
from app.models.survey import Survey
from app.models.question import Question
from app.models.response import Response as ResponseModel
from app.schemas.response import (
    StatsOverview,
    DailyTrendItem,
    QuestionStat,
)

logger = logging.getLogger(__name__)


class StatisticsService:
    """统计服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _get_survey_with_owner_check(
        self, survey_id: UUID, user_id: UUID
    ) -> Survey:
        """获取问卷并校验归属权"""
        result = await self.db.execute(
            select(Survey).where(Survey.id == survey_id)
        )
        survey = result.scalar_one_or_none()

        if not survey:
            raise AppException(
                code=40401, message="无权访问或资源不存在", status_code=404
            )

        if survey.user_id != user_id:
            raise AppException(
                code=40301, message="无权访问或资源不存在", status_code=403
            )

        return survey

    async def get_overview(
        self, survey_id: UUID, user_id: UUID
    ) -> StatsOverview:
        """统计概览"""
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        # 总提交数
        total = survey.response_count

        # 今日提交数
        today = datetime.now(timezone.utc).date()
        today_result = await self.db.execute(
            select(func.count()).select_from(ResponseModel).where(
                and_(
                    ResponseModel.survey_id == survey_id,
                    func.date(ResponseModel.submitted_at) == today,
                )
            )
        )
        today_responses = today_result.scalar() or 0

        # 本周提交数
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        week_result = await self.db.execute(
            select(func.count()).select_from(ResponseModel).where(
                and_(
                    ResponseModel.survey_id == survey_id,
                    ResponseModel.submitted_at >= week_ago,
                )
            )
        )
        week_responses = week_result.scalar() or 0

        # 平均填写时间
        avg_result = await self.db.execute(
            select(func.avg(ResponseModel.duration_seconds)).where(
                ResponseModel.survey_id == survey_id
            )
        )
        avg_duration = avg_result.scalar() or 0

        # 最近 7 天趋势
        daily_trend = []
        for i in range(6, -1, -1):
            d = datetime.now(timezone.utc).date() - timedelta(days=i)
            count_result = await self.db.execute(
                select(func.count()).select_from(ResponseModel).where(
                    and_(
                        ResponseModel.survey_id == survey_id,
                        func.date(ResponseModel.submitted_at) == d,
                    )
                )
            )
            daily_trend.append(
                DailyTrendItem(date=d.isoformat(), count=count_result.scalar() or 0)
            )

        # 完成率（简化：有答案的都算完成）
        completion_rate = 1.0 if total > 0 else 0.0

        return StatsOverview(
            total_responses=total,
            completion_rate=completion_rate,
            avg_duration_seconds=int(avg_duration),
            today_responses=today_responses,
            week_responses=week_responses,
            daily_trend=daily_trend,
        )

    async def get_question_stats(
        self, survey_id: UUID, user_id: UUID
    ) -> dict:
        """题目维度统计"""
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        # 获取题目
        q_result = await self.db.execute(
            select(Question)
            .where(Question.survey_id == survey_id)
            .order_by(Question.sort_order)
        )
        questions = q_result.scalars().all()

        # 获取所有答卷
        r_result = await self.db.execute(
            select(ResponseModel.answers).where(
                ResponseModel.survey_id == survey_id
            )
        )
        all_answers = r_result.scalars().all()

        question_stats = []
        for q in questions:
            q_id_str = str(q.id)
            # 收集该题的所有答案
            q_answers = []
            for ans_list in all_answers:
                if isinstance(ans_list, list):
                    for ans in ans_list:
                        if str(ans.get("question_id")) == q_id_str:
                            q_answers.append(ans.get("value"))

            stats = {}
            if q.question_type in ("radio", "select"):
                # 选项统计
                option_counts = []
                total_count = len(q_answers)
                for opt in (q.options or []):
                    count = q_answers.count(opt.get("id", ""))
                    percentage = round(count / total_count, 3) if total_count > 0 else 0
                    option_counts.append({
                        "option_id": opt.get("id"),
                        "content": opt.get("content"),
                        "count": count,
                        "percentage": percentage,
                    })
                stats["option_counts"] = option_counts

            elif q.question_type == "checkbox":
                # 多选统计
                option_counts = []
                total_count = len(q_answers)
                for opt in (q.options or []):
                    count = sum(
                        1 for a in q_answers
                        if isinstance(a, list) and opt.get("id") in a
                    )
                    percentage = round(count / total_count, 3) if total_count > 0 else 0
                    option_counts.append({
                        "option_id": opt.get("id"),
                        "content": opt.get("content"),
                        "count": count,
                        "percentage": percentage,
                    })
                stats["option_counts"] = option_counts

            elif q.question_type == "rating":
                # 评分统计
                scores = [a for a in q_answers if isinstance(a, int)]
                avg_score = round(sum(scores) / len(scores), 1) if scores else 0
                distribution = {}
                for s in scores:
                    distribution[s] = distribution.get(s, 0) + 1
                stats["avg_score"] = avg_score
                stats["score_distribution"] = [
                    {"score": k, "count": v}
                    for k, v in sorted(distribution.items())
                ]

            elif q.question_type == "text":
                # 文本统计 — 最近 10 条
                texts = [a for a in q_answers if isinstance(a, str)]
                stats["recent_answers"] = texts[-10:]

            question_stats.append(
                QuestionStat(
                    question_id=q_id_str,
                    title=q.title,
                    question_type=q.question_type,
                    response_count=len(q_answers),
                    stats=stats,
                )
            )

        return {"questions": question_stats}

    async def list_responses(
        self,
        survey_id: UUID,
        user_id: UUID,
        page: int = 1,
        page_size: int = 20,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        """答卷明细列表"""
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        conditions = [ResponseModel.survey_id == survey_id]
        if start_date:
            conditions.append(
                ResponseModel.submitted_at >= datetime.fromisoformat(start_date)
            )
        if end_date:
            conditions.append(
                ResponseModel.submitted_at <= datetime.fromisoformat(end_date)
            )

        # 总数
        total_result = await self.db.execute(
            select(func.count()).select_from(ResponseModel).where(*conditions)
        )
        total = total_result.scalar() or 0

        # 分页
        offset = (page - 1) * page_size
        stmt = (
            select(ResponseModel)
            .where(*conditions)
            .order_by(ResponseModel.submitted_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        responses = result.scalars().all()

        # 获取题目映射用于生成答案预览
        q_result = await self.db.execute(
            select(Question).where(Question.survey_id == survey_id)
        )
        questions = q_result.scalars().all()
        q_map = {str(q.id): q for q in questions}

        items = []
        for r in responses:
            # IP 脱敏
            masked_ip = self._mask_ip(r.ip_address) if r.ip_address else None

            # 答案预览（取前几个题目的答案）
            answers_preview = {}
            if isinstance(r.answers, list):
                for ans in r.answers[:3]:
                    q_id = str(ans.get("question_id", ""))
                    q = q_map.get(q_id)
                    if q:
                        value = ans.get("value")
                        if q.question_type in ("radio", "select") and q.options:
                            for opt in q.options:
                                if opt.get("id") == value:
                                    value = opt.get("content")
                                    break
                        answers_preview[q_id] = value

            items.append({
                "id": str(r.id),
                "ip_address": masked_ip,
                "duration_seconds": r.duration_seconds,
                "submitted_at": r.submitted_at.isoformat() if r.submitted_at else None,
                "answers_preview": answers_preview,
            })

        total_pages = (total + page_size - 1) // page_size
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        }

    async def get_response_detail(
        self, survey_id: UUID, response_id: UUID, user_id: UUID
    ) -> dict:
        """单条答卷详情"""
        await self._get_survey_with_owner_check(survey_id, user_id)

        result = await self.db.execute(
            select(ResponseModel).where(
                and_(
                    ResponseModel.id == response_id,
                    ResponseModel.survey_id == survey_id,
                )
            )
        )
        response = result.scalar_one_or_none()

        if not response:
            raise AppException(
                code=40401, message="答卷不存在", status_code=404
            )

        # 获取题目映射
        q_result = await self.db.execute(
            select(Question).where(Question.survey_id == survey_id)
        )
        questions = q_result.scalars().all()
        q_map = {str(q.id): q for q in questions}

        answers_detail = []
        if isinstance(response.answers, list):
            for ans in response.answers:
                q_id = str(ans.get("question_id", ""))
                q = q_map.get(q_id)
                if q:
                    value = ans.get("value")
                    value_display = self._format_value(q, value)
                    answers_detail.append({
                        "question_id": q_id,
                        "question_title": q.title,
                        "question_type": q.question_type,
                        "value": value,
                        "value_display": value_display,
                    })

        return {
            "id": str(response.id),
            "survey_id": str(response.survey_id),
            "duration_seconds": response.duration_seconds,
            "submitted_at": response.submitted_at.isoformat() if response.submitted_at else None,
            "answers": answers_detail,
        }

    async def export_data(
        self,
        survey_id: UUID,
        user_id: UUID,
        export_format: str = "xlsx",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> tuple:
        """
        导出数据

        返回 (content: bytes, filename: str, content_type: str)
        """
        survey = await self._get_survey_with_owner_check(survey_id, user_id)

        if survey.response_count == 0:
            raise AppException(
                code=40003, message="暂无数据可导出", status_code=400
            )

        # 获取题目
        q_result = await self.db.execute(
            select(Question)
            .where(Question.survey_id == survey_id)
            .order_by(Question.sort_order)
        )
        questions = q_result.scalars().all()

        # 获取答卷
        conditions = [ResponseModel.survey_id == survey_id]
        if start_date:
            conditions.append(
                ResponseModel.submitted_at >= datetime.fromisoformat(start_date)
            )
        if end_date:
            conditions.append(
                ResponseModel.submitted_at <= datetime.fromisoformat(end_date)
            )

        r_result = await self.db.execute(
            select(ResponseModel)
            .where(*conditions)
            .order_by(ResponseModel.submitted_at.asc())
        )
        responses = r_result.scalars().all()

        if not responses:
            raise AppException(
                code=40003, message="暂无数据可导出", status_code=400
            )

        q_map = {str(q.id): q for q in questions}

        if export_format == "csv":
            return self._export_csv(questions, responses, q_map, survey.share_code)
        else:
            return self._export_xlsx(questions, responses, q_map, survey.share_code)

    # ---------- 私有方法 ----------

    def _mask_ip(self, ip: str) -> str:
        """IP 脱敏：192.168.1.*** """
        if not ip:
            return "***"
        parts = ip.split(".")
        if len(parts) == 4:
            return f"{parts[0]}.{parts[1]}.{parts[2]}.***"
        return "***"

    def _format_value(self, question, value) -> str:
        """格式化答案为可读文本"""
        if question.question_type in ("radio", "select"):
            if question.options:
                for opt in question.options:
                    if opt.get("id") == value:
                        return opt.get("content", str(value))
            return str(value)

        elif question.question_type == "checkbox":
            if isinstance(value, list) and question.options:
                contents = []
                for opt in question.options:
                    if opt.get("id") in value:
                        contents.append(opt.get("content"))
                return ", ".join(contents) if contents else str(value)
            return str(value)

        elif question.question_type == "rating":
            return f"{value}分"

        return str(value) if value else ""

    def _export_csv(self, questions, responses, q_map, share_code) -> tuple:
        """导出 CSV"""
        output = io.StringIO()
        writer = csv.writer(output)

        # 表头
        headers = ["提交时间", "填写耗时(秒)", "IP地址"]
        for q in questions:
            headers.append(q.title)
        writer.writerow(headers)

        # 数据行
        for r in responses:
            row = [
                r.submitted_at.isoformat() if r.submitted_at else "",
                r.duration_seconds,
                self._mask_ip(r.ip_address) if r.ip_address else "",
            ]
            answer_map = {}
            if isinstance(r.answers, list):
                for ans in r.answers:
                    answer_map[str(ans.get("question_id"))] = ans.get("value")

            for q in questions:
                value = answer_map.get(str(q.id), "")
                row.append(self._format_value(q, value))
            writer.writerow(row)

        content = output.getvalue().encode("utf-8-sig")
        filename = f"survey_{share_code or 'data'}_responses.csv"
        return content, filename, "text/csv"

    def _export_xlsx(self, questions, responses, q_map, share_code) -> tuple:
        """导出 Excel"""
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "答卷数据"

        # 表头
        headers = ["提交时间", "填写耗时(秒)", "IP地址"]
        for q in questions:
            headers.append(q.title)
        ws.append(headers)

        # 数据行
        for r in responses:
            row = [
                r.submitted_at.isoformat() if r.submitted_at else "",
                r.duration_seconds,
                self._mask_ip(r.ip_address) if r.ip_address else "",
            ]
            answer_map = {}
            if isinstance(r.answers, list):
                for ans in r.answers:
                    answer_map[str(ans.get("question_id"))] = ans.get("value")

            for q in questions:
                value = answer_map.get(str(q.id), "")
                row.append(self._format_value(q, value))
            ws.append(row)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        content = output.getvalue()
        filename = f"survey_{share_code or 'data'}_responses.xlsx"
        content_type = (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        return content, filename, content_type
