"""
问卷调查系统 - 配置管理模块

从环境变量读取所有配置项，敏感信息禁止硬编码。
"""

import json
from typing import List

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置，自动从 .env 文件和环境变量读取"""

    # ---------- 应用 ----------
    APP_NAME: str = "SurveySystem"
    APP_ENV: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # ---------- 数据库 ----------
    DATABASE_URL: str = Field(
        ...,
        description="PostgreSQL 异步连接串，例: postgresql+asyncpg://user:pass@localhost/db",
    )

    # ---------- Redis ----------
    REDIS_URL: str = Field(
        ...,
        description="Redis 连接串，例: redis://:password@localhost:6379/0",
    )

    # ---------- JWT ----------
    JWT_SECRET_KEY: str = Field(
        ...,
        min_length=32,
        description="JWT 签名密钥，生产环境至少 32 字节随机值",
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ---------- 微信 ----------
    WECHAT_APP_ID: str = ""
    WECHAT_APP_SECRET: str = ""

    # ---------- 邮件 ----------
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    # ---------- CORS ----------
    CORS_ORIGINS: str = '["http://localhost:3000","http://localhost:5173"]'

    # ---------- 业务 ----------
    SHARE_CODE_BASE_URL: str = "https://s.example.com/f"

    # ---------- 限流 ----------
    RATE_LIMIT_ENABLED: bool = True

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }

    @property
    def cors_origins_list(self) -> List[str]:
        """解析 CORS_ORIGINS 为列表"""
        return json.loads(self.CORS_ORIGINS)

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


settings = Settings()
