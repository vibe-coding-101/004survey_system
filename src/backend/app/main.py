"""
问卷调查系统 - FastAPI 应用入口

职责：创建应用实例、注册中间件、挂载路由、配置异常处理。
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.config import settings
from app.core.exceptions import (
    AppException,
    app_exception_handler,
    global_exception_handler,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info(
        "应用启动",
        extra={"app_name": settings.APP_NAME, "env": settings.APP_ENV},
    )
    yield
    logger.info("应用关闭")


def create_app() -> FastAPI:
    """创建 FastAPI 应用实例"""
    _app = FastAPI(
        title="问卷调查系统",
        description="问卷调查系统后端 API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
    )

    # ---------- 中间件 ----------

    # CORS
    _app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
        max_age=86400,
    )

    # GZip 压缩
    _app.add_middleware(GZipMiddleware, minimum_size=1000)

    # ---------- 请求日志 + 安全头 ----------
    @_app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        start_time = time.time()
        response: Response = await call_next(request)

        # 安全响应头
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        # B015: 添加 Content-Security-Policy 响应头（docs 页面放宽限制）
        # if request.url.path in ("/docs", "/redoc", "/openapi.json"):
        #     response.headers["Content-Security-Policy"] = (
        #         "default-src 'self' 'unsafe-inline' 'unsafe-eval'; "
        #         "img-src 'self' data: https:; "
        #         "style-src 'self' 'unsafe-inline'; "
        #         "font-src 'self' https://fonts.gstatic.com; "
        #         "frame-ancestors 'none'"
        #     )
        # else:
        #     response.headers["Content-Security-Policy"] = (
        #         "default-src 'self'; "
        #         "script-src 'self'; "
        #         "style-src 'self' 'unsafe-inline'; "
        #         "img-src 'self' data: https:; "
        #         "font-src 'self'; "
        #         "connect-src 'self'; "
        #         "frame-ancestors 'none'"
        #     )

        # 结构化请求日志（不记录敏感字段）
        duration_ms = (time.time() - start_time) * 1000
        logger.info(
            "API 请求",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "client_ip": request.client.host if request.client else None,
            },
        )
        return response

    # ---------- 异常处理 ----------
    _app.add_exception_handler(AppException, app_exception_handler)
    _app.add_exception_handler(Exception, global_exception_handler)

    # ---------- 健康检查端点 ----------
    @_app.get("/health", tags=["健康检查"])
    async def health_check():
        """服务健康检查端点，供 Docker HEALTHCHECK 和监控系统使用"""
        return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}

    # ---------- 注册路由 ----------
    from app.routers import auth, public, statistics, surveys, templates, users

    _app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])
    _app.include_router(users.router, prefix="/api/v1/users", tags=["用户"])
    _app.include_router(surveys.router, prefix="/api/v1/surveys", tags=["问卷"])
    _app.include_router(public.router, prefix="/api/v1/public", tags=["公开接口"])
    _app.include_router(statistics.router, prefix="/api/v1", tags=["数据统计"])
    _app.include_router(templates.router, prefix="/api/v1/templates", tags=["模板"])

    return _app


app = create_app()
