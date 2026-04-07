# ============================================
# 问卷调查系统 - 后端 Dockerfile
# 多阶段构建：依赖安装 -> 生产镜像
# ============================================

# ---- 阶段 1：安装依赖 ----
FROM python:3.11-slim AS builder

WORKDIR /app

# 配置 pip 国内源 + 安装 uv
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple && \
    pip install --no-cache-dir uv

# 配置 apt 国内源（清华）
RUN sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources

# 安装系统编译依赖（asyncpg / bcrypt 需要）
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# 先复制依赖文件，利用 Docker 缓存层
COPY pyproject.toml uv.lock ./

# 使用 uv 安装依赖到 /install
RUN uv pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple --prefix=/install .

# ---- 阶段 2：生产镜像 ----
FROM python:3.11-slim

LABEL maintainer="devops-engineer"
LABEL description="问卷调查系统 - 后端 API 服务"

# 配置 apt 国内源（清华）
RUN sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources

# 安装运行时依赖（asyncpg 需要 libpq，curl 用于健康检查）
RUN apt-get update && \
    apt-get install -y --no-install-recommends libpq5 curl && \
    rm -rf /var/lib/apt/lists/*

# 创建非 root 用户
RUN groupadd -r appuser && useradd -r -g appuser -d /app -s /sbin/nologin appuser

WORKDIR /app

# 从 builder 阶段复制已安装的 Python 包
COPY --from=builder /install /usr/local

# 复制应用代码
COPY . .

# 切换到非 root 用户
USER appuser

# 暴露端口
EXPOSE 8000

# 健康检查：请求 /health 端点
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令：uvicorn 监听 8000 端口
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
