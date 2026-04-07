"""
问卷 CRUD 测试

覆盖：创建、读取列表、读取详情、更新、删除、发布、停止收集、复制。
"""

from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest


# ============================================================
# 创建问卷
# ============================================================


class TestCreateSurvey:
    """POST /api/v1/surveys"""

    @pytest.mark.asyncio
    async def test_create_survey_success(self, client, auth_headers):
        """正常创建问卷"""
        resp = await client.post(
            "/api/v1/surveys",
            json={"title": "新建问卷"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["code"] == 201
        assert data["data"]["title"] == "新建问卷"
        assert data["data"]["status"] == "draft"
        assert data["data"]["response_count"] == 0

    @pytest.mark.asyncio
    async def test_create_survey_with_description(self, client, auth_headers):
        """创建带描述的问卷"""
        resp = await client.post(
            "/api/v1/surveys",
            json={"title": "带描述问卷", "description": "这是问卷描述"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["description"] == "这是问卷描述"

    @pytest.mark.asyncio
    async def test_create_survey_no_auth(self, client):
        """未认证创建问卷"""
        resp = await client.post(
            "/api/v1/surveys",
            json={"title": "无认证问卷"},
        )
        assert resp.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_create_survey_missing_title(self, client, auth_headers):
        """标题缺失"""
        resp = await client.post(
            "/api/v1/surveys",
            json={},
            headers=auth_headers,
        )
        assert resp.status_code == 422


# ============================================================
# 问卷列表
# ============================================================


class TestListSurveys:
    """GET /api/v1/surveys"""

    @pytest.mark.asyncio
    async def test_list_surveys_success(self, client, test_survey, auth_headers):
        """正常获取问卷列表"""
        resp = await client.get(
            "/api/v1/surveys",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 200
        assert "items" in data["data"]
        assert "total" in data["data"]
        assert data["data"]["page"] == 1

    @pytest.mark.asyncio
    async def test_list_surveys_with_status_filter(
        self, client, test_survey, auth_headers
    ):
        """按状态筛选"""
        resp = await client.get(
            "/api/v1/surveys?status=draft",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        items = resp.json()["data"]["items"]
        for item in items:
            assert item["status"] == "draft"

    @pytest.mark.asyncio
    async def test_list_surveys_with_keyword(
        self, client, test_survey, auth_headers
    ):
        """按关键词搜索"""
        resp = await client.get(
            "/api/v1/surveys?keyword=测试",
            headers=auth_headers,
        )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_list_surveys_pagination(self, client, test_survey, auth_headers):
        """分页参数"""
        resp = await client.get(
            "/api/v1/surveys?page=1&page_size=5",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["page"] == 1
        assert data["page_size"] == 5

    @pytest.mark.asyncio
    async def test_list_surveys_no_auth(self, client):
        """未认证获取列表"""
        resp = await client.get("/api/v1/surveys")
        assert resp.status_code in (401, 403)


# ============================================================
# 问卷详情
# ============================================================


class TestGetSurveyDetail:
    """GET /api/v1/surveys/{survey_id}"""

    @pytest.mark.asyncio
    async def test_get_survey_detail_success(
        self, client, test_survey, auth_headers
    ):
        """正常获取问卷详情"""
        resp = await client.get(
            f"/api/v1/surveys/{test_survey.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["title"] == "测试问卷"
        assert data["status"] == "draft"

    @pytest.mark.asyncio
    async def test_get_survey_detail_not_found(self, client, auth_headers):
        """问卷不存在"""
        fake_id = uuid4()
        resp = await client.get(
            f"/api/v1/surveys/{fake_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 404
        assert resp.json()["code"] == 40401

    @pytest.mark.asyncio
    async def test_get_survey_detail_other_user(
        self, client, test_survey, second_user
    ):
        """访问其他用户的问卷"""
        # 用第二个用户的 Token
        from app.core.security import create_token_pair

        tokens = create_token_pair(str(second_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.get(
            f"/api/v1/surveys/{test_survey.id}",
            headers=headers,
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == 40301


# ============================================================
# 更新问卷
# ============================================================


class TestUpdateSurvey:
    """PUT /api/v1/surveys/{survey_id}"""

    @pytest.mark.asyncio
    async def test_update_survey_title(
        self, client, test_survey, auth_headers
    ):
        """更新问卷标题"""
        resp = await client.put(
            f"/api/v1/surveys/{test_survey.id}",
            json={"title": "更新后的标题"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["title"] == "更新后的标题"

    @pytest.mark.asyncio
    async def test_update_survey_add_questions(
        self, client, test_survey, auth_headers
    ):
        """草稿状态下添加题目"""
        resp = await client.put(
            f"/api/v1/surveys/{test_survey.id}",
            json={
                "questions": [
                    {
                        "sort_order": 1,
                        "question_type": "radio",
                        "title": "单选题测试",
                        "options": [
                            {"id": "opt_1", "content": "选项A"},
                            {"id": "opt_2", "content": "选项B"},
                        ],
                        "required": True,
                        "settings": {},
                    }
                ],
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert len(resp.json()["data"]["questions"]) == 1

    @pytest.mark.asyncio
    async def test_update_survey_collecting_forbidden(
        self, client, db_session, test_user
    ):
        """收集中不允许编辑题目"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="收集中问卷",
            status="collecting",
            share_code="TST123",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.put(
            f"/api/v1/surveys/{survey.id}",
            json={
                "questions": [
                    {
                        "sort_order": 1,
                        "question_type": "text",
                        "title": "新题目",
                        "required": False,
                        "settings": {},
                    }
                ],
            },
            headers=headers,
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40003

    @pytest.mark.asyncio
    async def test_update_survey_other_user(
        self, client, test_survey, second_user
    ):
        """更新其他用户的问卷"""
        from app.core.security import create_token_pair

        tokens = create_token_pair(str(second_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.put(
            f"/api/v1/surveys/{test_survey.id}",
            json={"title": "越权修改"},
            headers=headers,
        )
        assert resp.status_code == 403


# ============================================================
# 删除问卷
# ============================================================


class TestDeleteSurvey:
    """DELETE /api/v1/surveys/{survey_id}"""

    @pytest.mark.asyncio
    async def test_delete_draft_survey(
        self, client, db_session, test_user
    ):
        """删除草稿问卷"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="待删除问卷",
            status="draft",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.delete(
            f"/api/v1/surveys/{survey.id}",
            headers=headers,
        )
        assert resp.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_collecting_survey_forbidden(
        self, client, db_session, test_user
    ):
        """不允许删除收集中的问卷"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="收集中的问卷",
            status="collecting",
            share_code="DEL123",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.delete(
            f"/api/v1/surveys/{survey.id}",
            headers=headers,
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40003

    @pytest.mark.asyncio
    async def test_delete_other_user_survey(
        self, client, test_survey, second_user
    ):
        """删除其他用户的问卷"""
        from app.core.security import create_token_pair

        tokens = create_token_pair(str(second_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.delete(
            f"/api/v1/surveys/{test_survey.id}",
            headers=headers,
        )
        assert resp.status_code == 403


# ============================================================
# 发布问卷
# ============================================================


class TestPublishSurvey:
    """POST /api/v1/surveys/{survey_id}/publish"""

    @pytest.mark.asyncio
    async def test_publish_survey_success(
        self, client, test_survey_with_questions, auth_headers
    ):
        """正常发布问卷（带题目）"""
        resp = await client.post(
            f"/api/v1/surveys/{test_survey_with_questions.id}/publish",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["status"] == "collecting"
        assert data["share_code"] is not None
        assert "share_url" in data

    @pytest.mark.asyncio
    async def test_publish_survey_without_questions(
        self, client, test_survey, auth_headers
    ):
        """发布空问卷（无题目）"""
        resp = await client.post(
            f"/api/v1/surveys/{test_survey.id}/publish",
            headers=auth_headers,
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40003

    @pytest.mark.asyncio
    async def test_publish_already_collecting(
        self, client, db_session, test_user
    ):
        """重复发布"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="已发布问卷",
            status="collecting",
            share_code="PUB123",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.post(
            f"/api/v1/surveys/{survey.id}/publish",
            headers=headers,
        )
        assert resp.status_code == 400


# ============================================================
# 停止收集
# ============================================================


class TestCloseSurvey:
    """POST /api/v1/surveys/{survey_id}/close"""

    @pytest.mark.asyncio
    async def test_close_survey_success(self, client, db_session, test_user):
        """正常停止收集"""
        from app.models.survey import Survey

        survey = Survey(
            id=uuid4(),
            user_id=test_user.id,
            title="收集中的问卷",
            status="collecting",
            share_code="CLS123",
            settings={},
        )
        db_session.add(survey)
        await db_session.flush()

        from app.core.security import create_token_pair

        tokens = create_token_pair(str(test_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.post(
            f"/api/v1/surveys/{survey.id}/close",
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "closed"

    @pytest.mark.asyncio
    async def test_close_draft_survey(self, client, test_survey, auth_headers):
        """关闭草稿问卷（不允许）"""
        resp = await client.post(
            f"/api/v1/surveys/{test_survey.id}/close",
            headers=auth_headers,
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40003


# ============================================================
# 复制问卷
# ============================================================


class TestDuplicateSurvey:
    """POST /api/v1/surveys/{survey_id}/duplicate"""

    @pytest.mark.asyncio
    async def test_duplicate_survey_success(
        self, client, test_survey_with_questions, auth_headers
    ):
        """正常复制问卷"""
        resp = await client.post(
            f"/api/v1/surveys/{test_survey_with_questions.id}/duplicate",
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["title"].endswith("（副本）")
        assert data["status"] == "draft"
        assert data["response_count"] == 0

    @pytest.mark.asyncio
    async def test_duplicate_other_user_survey(
        self, client, test_survey, second_user
    ):
        """复制其他用户的问卷"""
        from app.core.security import create_token_pair

        tokens = create_token_pair(str(second_user.id))
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        resp = await client.post(
            f"/api/v1/surveys/{test_survey.id}/duplicate",
            headers=headers,
        )
        assert resp.status_code == 403
