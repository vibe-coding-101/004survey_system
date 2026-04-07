"""
公开接口测试

覆盖：获取公开问卷、密码校验、提交答卷。
"""

from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest


# ============================================================
# 获取公开问卷
# ============================================================


class TestGetPublicSurvey:
    """GET /api/v1/public/surveys/{share_code}"""

    @pytest.mark.asyncio
    async def test_get_public_survey_success(
        self, client, db_session, test_user
    ):
        """正常获取公开问卷"""
        from app.models.survey import Survey
        from app.models.question import Question

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="公开测试问卷",
            status="collecting",
            share_code="PUBLIC1",
            settings={"theme_color": "#2563EB"},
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

        resp = await client.get("/api/v1/public/surveys/PUBLIC1")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["title"] == "公开测试问卷"
        assert data["status"] == "collecting"
        assert data["has_password"] is False
        assert len(data["questions"]) == 1

    @pytest.mark.asyncio
    async def test_get_public_survey_not_found(self, client):
        """不存在的 share_code"""
        resp = await client.get("/api/v1/public/surveys/NOCODE")
        assert resp.status_code == 404
        assert resp.json()["code"] == 40401

    @pytest.mark.asyncio
    async def test_get_public_survey_closed(
        self, client, db_session, test_user
    ):
        """已关闭的问卷"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="已关闭问卷",
            status="closed",
            share_code="CLOSED1",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        resp = await client.get("/api/v1/public/surveys/CLOSED1")
        assert resp.status_code == 400
        assert resp.json()["code"] == 40003


# ============================================================
# 密码校验
# ============================================================


class TestVerifySurveyPassword:
    """POST /api/v1/public/surveys/{share_code}/verify"""

    @pytest.mark.asyncio
    async def test_verify_password_success(
        self, client, db_session, test_user
    ):
        """正确密码校验"""
        from app.core.security import hash_password
        from app.models.survey import Survey
        from app.models.question import Question

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="密码保护问卷",
            status="collecting",
            share_code="PWD123",
            password=hash_password("mypassword"),
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="text",
            title="请输入建议",
            required=False,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        resp = await client.post(
            "/api/v1/public/surveys/PWD123/verify",
            json={"password": "mypassword"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["verified"] is True
        assert data["survey"]["title"] == "密码保护问卷"

    @pytest.mark.asyncio
    async def test_verify_password_wrong(self, client, db_session, test_user):
        """错误密码"""
        from app.core.security import hash_password
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="密码保护问卷2",
            status="collecting",
            share_code="PWD456",
            password=hash_password("correctpwd"),
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        resp = await client.post(
            "/api/v1/public/surveys/PWD456/verify",
            json={"password": "wrongpwd"},
        )
        assert resp.status_code == 401
        assert resp.json()["code"] == 40103

    @pytest.mark.asyncio
    async def test_verify_password_missing(self, client):
        """缺少密码字段"""
        resp = await client.post(
            "/api/v1/public/surveys/SOMECODE/verify",
            json={},
        )
        assert resp.status_code == 422


# ============================================================
# 提交答卷
# ============================================================


class TestSubmitSurvey:
    """POST /api/v1/public/surveys/{share_code}/submit"""

    @pytest.mark.asyncio
    async def test_submit_success(self, client, db_session, test_user):
        """正常提交问卷"""
        from app.models.survey import Survey
        from app.models.question import Question

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="可提交问卷",
            status="collecting",
            share_code="SUB123",
            settings={"thank_you_message": "感谢参与"},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="选择项",
            options=[
                {"id": "opt_1", "content": "选项A"},
                {"id": "opt_2", "content": "选项B"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        # mock 防重复提交
        with patch(
            "app.core.rate_limit.check_duplicate_submission",
            new_callable=AsyncMock,
        ):
            resp = await client.post(
                "/api/v1/public/surveys/SUB123/submit",
                json={
                    "answers": [
                        {
                            "question_id": str(q.id),
                            "value": "opt_1",
                        }
                    ],
                    "duration_seconds": 60,
                },
            )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["thank_you_message"] == "感谢参与"

    @pytest.mark.asyncio
    async def test_submit_missing_required(self, client, db_session, test_user):
        """必填题未作答"""
        from app.models.survey import Survey
        from app.models.question import Question

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="必填题问卷",
            status="collecting",
            share_code="REQ123",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="必填单选",
            options=[
                {"id": "opt_1", "content": "选项A"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        with patch(
            "app.core.rate_limit.check_duplicate_submission",
            new_callable=AsyncMock,
        ):
            resp = await client.post(
                "/api/v1/public/surveys/REQ123/submit",
                json={
                    "answers": [],
                    "duration_seconds": 10,
                },
            )

        assert resp.status_code == 400
        assert resp.json()["code"] == 40003

    @pytest.mark.asyncio
    async def test_submit_invalid_attempt_should_not_block_retry(
        self, client, db_session, test_user
    ):
        """首次提交校验失败后，不应被误判为已提交"""
        from sqlalchemy import func, select

        from app.models.question import Question
        from app.models.response import Response as ResponseModel
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="重试提交问卷",
            status="collecting",
            share_code="RETRY1",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="单选题",
            options=[
                {"id": "opt_1", "content": "选项A"},
                {"id": "opt_2", "content": "选项B"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        submitted_fingerprints = set()

        class FakeRedis:
            async def sadd(self, key, fingerprint):
                if fingerprint in submitted_fingerprints:
                    return 0
                submitted_fingerprints.add(fingerprint)
                return 1

            async def expire(self, key, ttl):
                return True

        fake_redis = FakeRedis()

        with patch(
            "app.routers.public.check_submit_rate_limit",
            new_callable=AsyncMock,
        ), patch(
            "app.core.rate_limit.get_redis",
            new=AsyncMock(return_value=fake_redis),
        ):
            first_resp = await client.post(
                "/api/v1/public/surveys/RETRY1/submit",
                json={
                    "answers": [],
                    "duration_seconds": 10,
                },
            )
            assert first_resp.status_code == 400
            assert first_resp.json()["code"] == 40003

            second_resp = await client.post(
                "/api/v1/public/surveys/RETRY1/submit",
                json={
                    "answers": [
                        {
                            "question_id": str(q.id),
                            "value": "opt_1",
                        }
                    ],
                    "duration_seconds": 20,
                },
            )

        assert second_resp.status_code == 200

        count_result = await db_session.execute(
            select(func.count()).select_from(ResponseModel)
        )
        assert count_result.scalar_one() == 1

    @pytest.mark.asyncio
    async def test_submit_duplicate_should_return_409(
        self, client, db_session, test_user
    ):
        """成功提交后再次提交，应返回 409 且不重复落库"""
        from sqlalchemy import func, select

        from app.models.question import Question
        from app.models.response import Response as ResponseModel
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="重复提交问卷",
            status="collecting",
            share_code="DUP409",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="单选题",
            options=[
                {"id": "opt_1", "content": "选项A"},
                {"id": "opt_2", "content": "选项B"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        payload = {
            "answers": [
                {
                    "question_id": str(q.id),
                    "value": "opt_1",
                }
            ],
            "duration_seconds": 30,
        }

        first_resp = await client.post(
            "/api/v1/public/surveys/DUP409/submit",
            json=payload,
        )
        assert first_resp.status_code == 200

        second_resp = await client.post(
            "/api/v1/public/surveys/DUP409/submit",
            json=payload,
        )
        assert second_resp.status_code == 409
        assert second_resp.json()["code"] == 40901

        count_result = await db_session.execute(
            select(func.count()).select_from(ResponseModel)
        )
        assert count_result.scalar_one() == 1

    @pytest.mark.asyncio
    async def test_submit_invalid_option(self, client, db_session, test_user):
        """无效选项 ID"""
        from app.models.survey import Survey
        from app.models.question import Question

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="选项校验问卷",
            status="collecting",
            share_code="OPT123",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="单选题",
            options=[
                {"id": "opt_1", "content": "选项A"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        with patch(
            "app.core.rate_limit.check_duplicate_submission",
            new_callable=AsyncMock,
        ):
            resp = await client.post(
                "/api/v1/public/surveys/OPT123/submit",
                json={
                    "answers": [
                        {
                            "question_id": str(q.id),
                            "value": "invalid_option",
                        }
                    ],
                    "duration_seconds": 10,
                },
            )

        assert resp.status_code == 400
        assert resp.json()["code"] == 40002

    @pytest.mark.asyncio
    async def test_submit_wrong_type(self, client, db_session, test_user):
        """答案类型错误（radio 应为 string）"""
        from app.models.survey import Survey
        from app.models.question import Question

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="类型校验问卷",
            status="collecting",
            share_code="TYP123",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        q = Question(
            id=uuid4(),
            survey_id=survey.id,
            sort_order=1,
            question_type="radio",
            title="单选题",
            options=[
                {"id": "opt_1", "content": "选项A"},
            ],
            required=True,
            settings={},
        )
        db_session.add(q)
        await db_session.flush()

        with patch(
            "app.core.rate_limit.check_duplicate_submission",
            new_callable=AsyncMock,
        ):
            resp = await client.post(
                "/api/v1/public/surveys/TYP123/submit",
                json={
                    "answers": [
                        {
                            "question_id": str(q.id),
                            "value": 12345,  # radio 应为 string
                        }
                    ],
                    "duration_seconds": 10,
                },
            )

        assert resp.status_code == 400
        assert resp.json()["code"] == 40002

    @pytest.mark.asyncio
    async def test_submit_closed_survey(self, client, db_session, test_user):
        """提交到已关闭的问卷"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="已关闭问卷",
            status="closed",
            share_code="CLSD1",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        resp = await client.post(
            "/api/v1/public/surveys/CLSD1/submit",
            json={
                "answers": [],
                "duration_seconds": 10,
            },
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40003
