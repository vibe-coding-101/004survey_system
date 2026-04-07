"""
统计接口测试

覆盖：统计概览、题目维度统计、答卷明细、答卷详情。
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest


# ============================================================
# 统计概览
# ============================================================


class TestStatsOverview:
    """GET /api/v1/surveys/{survey_id}/stats/overview"""

    @pytest.mark.asyncio
    async def test_stats_overview_success(
        self, client, db_session, test_user
    ):
        """正常获取统计概览"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="统计测试问卷",
            status="collecting",
            share_code="STAT1",
            response_count=5,
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/stats/overview",
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total_responses"] == 5
        assert "daily_trend" in data

    @pytest.mark.asyncio
    async def test_stats_overview_not_found(self, client, auth_headers):
        """问卷不存在"""
        fake_id = uuid4()
        resp = await client.get(
            f"/api/v1/surveys/{fake_id}/stats/overview",
            headers=auth_headers,
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_stats_overview_other_user(
        self, client, db_session, test_user, second_user
    ):
        """访问其他用户问卷的统计"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="其他用户问卷",
            status="collecting",
            share_code="STAT2",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(second_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/stats/overview",
            headers=headers,
        )
        assert resp.status_code == 403


# ============================================================
# 题目维度统计
# ============================================================


class TestQuestionStats:
    """GET /api/v1/surveys/{survey_id}/stats/questions"""

    @pytest.mark.asyncio
    async def test_question_stats_success(
        self, client, db_session, test_user
    ):
        """正常获取题目统计"""
        from app.models.survey import Survey
        from app.models.question import Question
        from app.models.response import Response as ResponseModel

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="题目统计问卷",
            status="collecting",
            share_code="QSTAT1",
            response_count=2,
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="满意度",
            options=[
                {"id": "opt_1", "content": "满意"},
                {"id": "opt_2", "content": "不满意"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        # 创建两条答卷
        for val in ["opt_1", "opt_2"]:
            r = ResponseModel(
                id=uuid4(),
                survey_id=survey.id,
                submitter_fingerprint=f"fp_{val}",
                ip_address="127.0.0.1",
                duration_seconds=60,
                answers=[{"question_id": str(q.id), "value": val}],
            )
            db_session.add(r)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/stats/questions",
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data["questions"]) == 1
        assert data["questions"][0]["response_count"] == 2

    @pytest.mark.asyncio
    async def test_question_stats_rating(
        self, client, db_session, test_user
    ):
        """评分题统计"""
        from app.models.survey import Survey
        from app.models.question import Question
        from app.models.response import Response as ResponseModel

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="评分统计问卷",
            status="collecting",
            share_code="RSTAT1",
            response_count=3,
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="rating",
            title="评分题",
            options=None,
            required=True,
            settings={"min": 1, "max": 5},
        )
        db_session.add(q)
        await db_session.flush()

        for score in [3, 4, 5]:
            r = ResponseModel(
                id=uuid4(),
                survey_id=survey.id,
                submitter_fingerprint=f"fp_{score}",
                ip_address="127.0.0.1",
                duration_seconds=30,
                answers=[{"question_id": str(q.id), "value": score}],
            )
            db_session.add(r)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/stats/questions",
            headers=headers,
        )
        assert resp.status_code == 200
        stats = resp.json()["data"]["questions"][0]["stats"]
        assert stats["avg_score"] == 4.0


# ============================================================
# 答卷明细列表
# ============================================================


class TestListResponses:
    """GET /api/v1/surveys/{survey_id}/responses"""

    @pytest.mark.asyncio
    async def test_list_responses_success(
        self, client, db_session, test_user
    ):
        """正常获取答卷列表"""
        from app.models.survey import Survey
        from app.models.response import Response as ResponseModel

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="答卷列表问卷",
            status="collecting",
            share_code="RLIST1",
            response_count=1,
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        r = ResponseModel(
            id=uuid4(),
            survey_id=survey.id,
            submitter_fingerprint="fp_test",
            ip_address="192.168.1.100",
            duration_seconds=120,
            answers=[],
        )
        db_session.add(r)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/responses",
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total"] == 1
        # IP 应脱敏
        ip = data["items"][0]["ip_address"]
        assert ip.endswith(".***")

    @pytest.mark.asyncio
    async def test_list_responses_pagination(
        self, client, db_session, test_user
    ):
        """答卷列表分页"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="分页测试问卷",
            status="collecting",
            share_code="RPAG1",
            response_count=0,
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/responses?page=1&page_size=10",
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["page"] == 1


# ============================================================
# 答卷详情
# ============================================================


class TestResponseDetail:
    """GET /api/v1/surveys/{survey_id}/responses/{response_id}"""

    @pytest.mark.asyncio
    async def test_response_detail_success(
        self, client, db_session, test_user
    ):
        """正常获取答卷详情"""
        from app.models.survey import Survey
        from app.models.question import Question
        from app.models.response import Response as ResponseModel

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="详情测试问卷",
            status="collecting",
            share_code="RDET1",
            response_count=1,
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="选择",
            options=[
                {"id": "opt_1", "content": "是"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        r = ResponseModel(
            id=uuid4(),
            survey_id=survey.id,
            submitter_fingerprint="fp_detail",
            ip_address="10.0.0.1",
            duration_seconds=90,
            answers=[{"question_id": str(q.id), "value": "opt_1"}],
        )
        db_session.add(r)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/responses/{r.id}",
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["duration_seconds"] == 90
        assert len(data["answers"]) == 1
        assert data["answers"][0]["value_display"] == "是"

    @pytest.mark.asyncio
    async def test_response_detail_not_found(
        self, client, db_session, test_user
    ):
        """答卷不存在"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="空问卷",
            status="collecting",
            share_code="RNF1",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        fake_response_id = uuid4()
        resp = await client.get(
            f"/api/v1/surveys/{survey.id}/responses/{fake_response_id}",
            headers=headers,
        )
        assert resp.status_code == 404
