"""
认证接口测试

覆盖：注册、登录、Token 刷新、密码重置、密码修改、验证码发送。
"""

import re
from unittest.mock import AsyncMock, patch

import pytest


# ============================================================
# 注册接口测试
# ============================================================


class TestRegister:
    """POST /api/v1/auth/register"""

    @pytest.mark.asyncio
    async def test_register_success(self, client, db_session):
        """正常注册流程（需 mock 验证码校验通过）"""
        # mock 验证码校验 — Redis 返回匹配的验证码
        with patch("app.services.auth_service.get_redis") as mock_redis:
            redis = AsyncMock()
            redis.get = AsyncMock(return_value="123456")
            redis.delete = AsyncMock(return_value=1)
            mock_redis.return_value = redis

            resp = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "newuser@example.com",
                    "password": "Test1234",
                    "nickname": "新用户",
                    "verification_code": "123456",
                },
            )

        assert resp.status_code == 201
        data = resp.json()
        assert data["code"] == 201
        assert data["message"] == "注册成功"
        assert data["data"]["user"]["email"] == "newuser@example.com"
        assert data["data"]["user"]["nickname"] == "新用户"
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_register_missing_fields(self, client):
        """缺少必填字段"""
        resp = await client.post(
            "/api/v1/auth/register",
            json={"email": "test@example.com"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_invalid_email(self, client):
        """邮箱格式错误"""
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "password": "Test1234",
                "nickname": "用户",
                "verification_code": "123456",
            },
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_password_too_short(self, client):
        """密码长度不足 8 位"""
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "password": "Ab1",
                "nickname": "用户",
                "verification_code": "123456",
            },
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_password_no_letter(self, client):
        """密码缺少字母"""
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "password": "12345678",
                "nickname": "用户",
                "verification_code": "123456",
            },
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_password_no_digit(self, client):
        """密码缺少数字"""
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "password": "abcdefgh",
                "nickname": "用户",
                "verification_code": "123456",
            },
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_wrong_verification_code(self, client, db_session):
        """验证码错误"""
        with patch("app.services.auth_service.get_redis") as mock_redis:
            redis = AsyncMock()
            # Redis 中存储的验证码与请求不同
            redis.get = AsyncMock(return_value="654321")
            mock_redis.return_value = redis

            resp = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "user2@example.com",
                    "password": "Test1234",
                    "nickname": "用户2",
                    "verification_code": "123456",
                },
            )

        assert resp.status_code == 400
        assert resp.json()["code"] == 40003

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client, test_user):
        """重复邮箱注册"""
        with patch("app.services.auth_service.get_redis") as mock_redis:
            redis = AsyncMock()
            redis.get = AsyncMock(return_value="123456")
            redis.delete = AsyncMock(return_value=1)
            mock_redis.return_value = redis

            resp = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": test_user.email,
                    "password": "Test1234",
                    "nickname": "重复用户",
                    "verification_code": "123456",
                },
            )

        assert resp.status_code == 409
        assert resp.json()["code"] == 40902


# ============================================================
# 登录接口测试
# ============================================================


class TestLogin:
    """POST /api/v1/auth/login"""

    @pytest.mark.asyncio
    async def test_login_success(self, client, test_user):
        """正常登录"""
        resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
                "password": "Test1234",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 200
        assert data["data"]["user"]["email"] == "test@example.com"
        assert "access_token" in data["data"]

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client, test_user):
        """密码错误"""
        resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
                "password": "WrongPassword1",
            },
        )
        assert resp.status_code == 401
        assert resp.json()["code"] == 40103

    @pytest.mark.asyncio
    async def test_login_nonexistent_email(self, client):
        """不存在的邮箱"""
        resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "nobody@example.com",
                "password": "Test1234",
            },
        )
        assert resp.status_code == 401
        assert resp.json()["code"] == 40103

    @pytest.mark.asyncio
    async def test_login_missing_fields(self, client):
        """缺少字段"""
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_login_disabled_account(self, client, db_session):
        """禁用账号登录"""
        from app.core.security import hash_password
        from app.models.user import User

        disabled_user = User(
            email="disabled@example.com",
            password_hash=hash_password("Test1234"),
            nickname="禁用用户",
            status="disabled",
        )
        db_session.add(disabled_user)
        await db_session.flush()

        resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "disabled@example.com",
                "password": "Test1234",
            },
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == 40003


# ============================================================
# Token 刷新测试
# ============================================================


class TestRefreshToken:
    """POST /api/v1/auth/refresh"""

    @pytest.mark.asyncio
    async def test_refresh_success(self, client, test_user):
        """正常刷新 Token"""
        from app.core.security import create_refresh_token

        refresh_token_data = create_refresh_token(str(test_user.id))
        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token_data["token"]},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 200
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]

    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self, client):
        """无效 Refresh Token"""
        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid-token"},
        )
        assert resp.status_code == 401
        assert resp.json()["code"] == 40103

    @pytest.mark.asyncio
    async def test_refresh_with_access_token(self, client, test_user):
        """使用 Access Token 刷新（类型错误）"""
        from app.core.security import create_access_token

        access_token_data = create_access_token(str(test_user.id))
        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": access_token_data["token"]},
        )
        assert resp.status_code == 401
        assert resp.json()["code"] == 40103

    @pytest.mark.asyncio
    async def test_refresh_missing_token(self, client):
        """缺少 refresh_token 字段"""
        resp = await client.post(
            "/api/v1/auth/refresh",
            json={},
        )
        assert resp.status_code == 422


# ============================================================
# 密码修改测试
# ============================================================


class TestChangePassword:
    """PUT /api/v1/auth/password/change"""

    @pytest.mark.asyncio
    async def test_change_password_success(self, client, test_user, auth_headers):
        """正常修改密码"""
        resp = await client.put(
            "/api/v1/auth/password/change",
            json={
                "old_password": "Test1234",
                "new_password": "NewPass5678",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["code"] == 200

    @pytest.mark.asyncio
    async def test_change_password_wrong_old(self, client, test_user, auth_headers):
        """旧密码错误"""
        resp = await client.put(
            "/api/v1/auth/password/change",
            json={
                "old_password": "WrongOld1",
                "new_password": "NewPass5678",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 401
        assert resp.json()["code"] == 40103

    @pytest.mark.asyncio
    async def test_change_password_no_auth(self, client):
        """未认证"""
        resp = await client.put(
            "/api/v1/auth/password/change",
            json={
                "old_password": "Test1234",
                "new_password": "NewPass5678",
            },
        )
        assert resp.status_code in (401, 403)


# ============================================================
# 密码重置测试
# ============================================================


class TestResetPassword:
    """POST /api/v1/auth/password/reset"""

    @pytest.mark.asyncio
    async def test_reset_password_success(self, client, test_user):
        """正常密码重置流程"""
        with patch("app.services.auth_service.get_redis") as mock_redis:
            redis = AsyncMock()
            redis.get = AsyncMock(return_value="123456")
            redis.delete = AsyncMock(return_value=1)
            mock_redis.return_value = redis

            resp = await client.post(
                "/api/v1/auth/password/reset",
                json={
                    "email": test_user.email,
                    "verification_code": "123456",
                    "new_password": "ResetPass99",
                },
            )

        assert resp.status_code == 200
        assert resp.json()["message"] == "密码重置成功"

    @pytest.mark.asyncio
    async def test_reset_password_nonexistent_email(self, client):
        """不存在的邮箱"""
        with patch("app.services.auth_service.get_redis") as mock_redis:
            redis = AsyncMock()
            redis.get = AsyncMock(return_value="123456")
            redis.delete = AsyncMock(return_value=1)
            mock_redis.return_value = redis

            resp = await client.post(
                "/api/v1/auth/password/reset",
                json={
                    "email": "nobody@example.com",
                    "verification_code": "123456",
                    "new_password": "ResetPass99",
                },
            )

        assert resp.status_code == 404
        assert resp.json()["code"] == 40401


# ============================================================
# 发送验证码测试
# ============================================================


class TestSendVerification:
    """POST /api/v1/auth/send-verification"""

    @pytest.mark.asyncio
    async def test_send_verification_success(self, client):
        """正常发送验证码"""
        resp = await client.post(
            "/api/v1/auth/send-verification",
            json={
                "email": "test@example.com",
                "purpose": "register",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["message"] == "验证码已发送"

    @pytest.mark.asyncio
    async def test_send_verification_invalid_purpose(self, client):
        """无效 purpose 值"""
        resp = await client.post(
            "/api/v1/auth/send-verification",
            json={
                "email": "test@example.com",
                "purpose": "invalid",
            },
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_send_verification_invalid_email(self, client):
        """无效邮箱格式"""
        resp = await client.post(
            "/api/v1/auth/send-verification",
            json={
                "email": "not-email",
                "purpose": "register",
            },
        )
        assert resp.status_code == 422
