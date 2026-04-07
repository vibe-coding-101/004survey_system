"""
测试配置和 fixtures

使用 SQLite 内存数据库模拟 PostgreSQL，用 mock 替代 Redis。
提供测试客户端、模拟用户、认证头等通用 fixtures。
"""
from __future__ import annotations

import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import StaticPool
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# 必须在 import app 之前设置测试环境变量
import os

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault(
    "JWT_SECRET_KEY", "test-secret-key-at-least-32-bytes-long-for-testing"
)
os.environ.setdefault("CORS_ORIGINS", '["http://localhost:3000"]')

# 在 import app 之前 patch create_async_engine，避免 SQLite 不支持 pool 参数
import sqlalchemy.ext.asyncio
_real_create_async_engine = sqlalchemy.ext.asyncio.create_async_engine


def _patched_create_async_engine(url, **kwargs):
    """SQLite 不支持 pool_size/max_overflow/pool_timeout 参数，测试时移除"""
    if "sqlite" in str(url):
        for key in ("pool_size", "max_overflow", "pool_timeout", "pool_recycle"):
            kwargs.pop(key, None)
    return _real_create_async_engine(url, **kwargs)


sqlalchemy.ext.asyncio.create_async_engine = _patched_create_async_engine

from app.database import Base, get_db
from app.models.user import User
from app.models.survey import Survey
from app.models.question import Question
from app.models.response import Response as ResponseModel
from app.core.security import hash_password, create_token_pair


# ============================================================
# 测试数据库引擎
# ============================================================

# 使用 aiosqlite 内存数据库
test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False,
)

TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """为整个测试会话创建一个事件循环"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    """创建和销毁测试数据库表"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """提供独立的测试数据库会话，每次测试后回滚"""
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """提供测试用 HTTP 客户端"""

    async def override_get_db():
        yield db_session

    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    # mock Redis 相关函数
    with patch("app.core.rate_limit.get_redis") as mock_redis_getter, patch(
        "app.services.auth_service.get_redis"
    ) as mock_auth_redis, patch(
        "app.routers.auth.get_redis"
    ) as mock_router_redis:
        # 创建 mock Redis 客户端
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)
        mock_redis.set = AsyncMock(return_value=True)
        mock_redis.delete = AsyncMock(return_value=1)
        mock_redis.incr = AsyncMock(return_value=1)
        mock_redis.expire = AsyncMock(return_value=True)
        mock_redis.sadd = AsyncMock(return_value=1)
        mock_redis.scard = AsyncMock(return_value=0)
        mock_redis.pipeline = MagicMock()
        mock_redis.zremrangebyscore = AsyncMock(return_value=0)
        mock_redis.zcard = AsyncMock(return_value=0)
        mock_redis.zadd = AsyncMock(return_value=1)
        mock_redis.get = AsyncMock(return_value=None)

        mock_redis_getter.return_value = mock_redis
        mock_auth_redis.return_value = mock_redis
        mock_router_redis.return_value = mock_redis

        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport, base_url="http://test"
        ) as ac:
            yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    """创建测试用户"""
    user = User(
        id=uuid4(),
        email="test@example.com",
        password_hash=hash_password("Test1234"),
        nickname="测试用户",
        user_type="personal",
        status="active",
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest_asyncio.fixture
async def test_user_token(test_user: User) -> str:
    """获取测试用户的 Access Token"""
    tokens = create_token_pair(str(test_user.id))
    return tokens["access_token"]


@pytest_asyncio.fixture
async def auth_headers(test_user_token: str) -> dict:
    """获取认证请求头"""
    return {"Authorization": f"Bearer {test_user_token}"}


@pytest_asyncio.fixture
async def second_user(db_session: AsyncSession) -> User:
    """创建第二个测试用户（用于权限测试）"""
    user = User(
        id=uuid4(),
        email="test2@example.com",
        password_hash=hash_password("Test1234"),
        nickname="测试用户2",
        user_type="personal",
        status="active",
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest_asyncio.fixture
async def test_survey(db_session: AsyncSession, test_user: User) -> Survey:
    """创建测试问卷（草稿状态）"""
    survey = Survey(
        id=uuid4(),
        user_id=test_user.id,
        title="测试问卷",
        description="这是一个测试问卷",
        status="draft",
        settings={},
    )
    db_session.add(survey)
    await db_session.flush()
    return survey


@pytest_asyncio.fixture
async def test_survey_with_questions(
    db_session: AsyncSession, test_user: User
) -> Survey:
    """创建带题目的测试问卷"""
    survey = Survey(
        id=uuid4(),
        user_id=test_user.id,
        title="带题目的测试问卷",
        description="包含多个题目的测试问卷",
        status="draft",
        settings={},
    )
    db_session.add(survey)
    await db_session.flush()

    # 添加题目
    q1 = Question(
        id=uuid4(),
        survey_id=survey.id,
        sort_order=1,
        question_type="radio",
        title="您的满意度如何？",
        options=[
            {"id": "opt_1", "content": "非常满意"},
            {"id": "opt_2", "content": "满意"},
            {"id": "opt_3", "content": "一般"},
        ],
        required=True,
        settings={},
    )
    q2 = Question(
        id=uuid4(),
        survey_id=survey.id,
        sort_order=2,
        question_type="text",
        title="您有什么建议？",
        options=None,
        required=False,
        settings={},
    )
    db_session.add_all([q1, q2])
    await db_session.flush()
    return survey
