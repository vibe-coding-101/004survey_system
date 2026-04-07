# 问卷调查系统 - 部署文档

**版本**：0.1.0
**日期**：2026-04-03
**运维工程师**：小虾米

---

## 1. 部署记录

| 字段 | 内容 |
|------|------|
| 部署时间 | 2026-04-03 |
| 部署版本 | 0.1.0 (commit 63bb34c) |
| 目标环境 | 生产 |
| 操作人 | devops-engineer |
| 部署方式 | docker-compose |
| 部署状态 | 待执行 |

### 前置检查

- [x] test-report.md 上线建议：可放行上线（第 2 轮回归测试通过）
- [x] P0 Bug 数量：0
- [x] 安全审计已修复：13/14（M004 为已知风险可接受）

---

## 2. 服务清单与端口映射

| 服务 | 容器名 | 内部端口 | 外部端口 | 镜像来源 |
|------|--------|----------|----------|----------|
| Nginx | survey-nginx | 80 | 80 (HTTP) / 443 (HTTPS) | nginx:1.25-alpine |
| 后端 API | survey-backend | 8000 | 无（Nginx 代理） | 本地构建 (Python 3.11-slim) |
| 前端 Web | survey-frontend | 80 | 无（Nginx 代理） | 本地构建 (node:20-alpine + nginx:1.25-alpine) |
| PostgreSQL | survey-db | 5432 | 无（仅内部网络） | postgres:15-alpine |
| Redis | survey-redis | 6379 | 无（仅内部网络） | redis:7-alpine |

### 网络架构

```
Internet → :80/:443 (Nginx)
                ├── /api/*  → backend:8000
                ├── /docs   → backend:8000（仅非生产环境）
                └── /*      → frontend:80

backend:8000 → db:5432 (PostgreSQL)
backend:8000 → redis:6379 (Redis)
```

---

## 3. 环境变量说明

### 必须配置的变量

| 变量名 | 说明 | 配置方式 |
|--------|------|----------|
| `POSTGRES_PASSWORD` | 数据库密码（强密码） | .env 文件 |
| `JWT_SECRET_KEY` | JWT 签名密钥（>=32 字节） | .env 文件，用 `openssl rand -hex 32` 生成 |
| `DATABASE_URL` | PostgreSQL 连接串 | .env 文件，引用 POSTGRES_USER/PASSWORD |
| `REDIS_URL` | Redis 连接串 | .env 文件 |
| `CORS_ORIGINS` | 允许跨域的域名 | .env 文件，JSON 数组格式 |
| `SHARE_CODE_BASE_URL` | 分享链接基础 URL | .env 文件，生产域名 |

### 可选配置的变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `WECHAT_APP_ID` | 空 | 微信登录需要时配置 |
| `WECHAT_APP_SECRET` | 空 | 微信登录需要时配置 |
| `SMTP_HOST` | 空 | 邮件发送功能需要时配置 |
| `SMTP_PASSWORD` | 空 | 邮件发送功能需要时配置 |
| `RATE_LIMIT_ENABLED` | true | 是否启用 API 限流 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 15 | Access Token 过期时间 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Refresh Token 过期时间 |

### 敏感变量安全要求

- 所有密码、密钥必须通过 `.env` 文件注入，不得硬编码
- `.env` 文件已在 `.gitignore` 中排除，不会提交至代码仓库
- 生产环境建议使用 Docker secrets 或云服务商的密钥管理服务

---

## 4. 启动 / 停止命令

### 首次部署

```bash
# 1. 克隆代码
git clone <repo-url> && cd survey-system

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入真实密钥和配置

# 3. 构建并启动所有服务
docker compose up -d --build

# 4. 执行数据库迁移
docker compose exec backend alembic upgrade head

# 5. 验证服务状态
docker compose ps
docker compose logs -f
```

### 日常运维

```bash
# 启动所有服务
docker compose up -d

# 停止所有服务
docker compose down

# 重启单个服务
docker compose restart backend

# 查看服务日志
docker compose logs -f backend
docker compose logs -f nginx
docker compose logs --tail=100 db

# 进入后端容器调试
docker compose exec backend bash

# 重新构建并启动（代码更新后）
docker compose up -d --build
```

---

## 5. 健康检查

| 服务 | 健康检查方式 | 检查间隔 | 预期响应 |
|------|-------------|----------|----------|
| Nginx | `curl -f http://localhost:80/` | 30s | HTTP 200 |
| 后端 API | `curl -f http://localhost:8000/health` | 30s | HTTP 200 |
| 前端 | `curl -f http://localhost:80/` | 30s | HTTP 200 |
| PostgreSQL | `pg_isready -U survey_user` | 10s | accepting connections |
| Redis | `redis-cli ping` | 10s | PONG |

### 手动验证

```bash
# 验证后端健康
curl http://localhost/api/v1/auth/login  # 应返回 422（参数校验失败，说明服务正常）

# 验证前端
curl http://localhost/  # 应返回 HTML 页面

# 验证数据库
docker compose exec db pg_isready -U survey_user

# 验证 Redis
docker compose exec redis redis-cli ping
```

---

## 6. 监控与告警建议

### 基础监控项

| 监控项 | 指标 | 告警阈值 | 建议 |
|--------|------|----------|------|
| 服务存活 | 容器状态 | 容器非 running 状态持续 > 1min | 立即告警 |
| API 响应时间 | P95 延迟 | > 1000ms | 警告 |
| API 错误率 | 5xx 比例 | > 1% | 警告；> 5% 立即告警 |
| 数据库连接数 | 活跃连接 | > 80（默认最大 100） | 警告 |
| Redis 内存 | 已用内存 | > 200MB（限制 256MB） | 警告 |
| 磁盘使用 | 已用百分比 | > 80% | 警告；> 90% 立即告警 |
| CPU 使用率 | 整体 CPU | > 80% 持续 5min | 警告 |
| 内存使用率 | 整体内存 | > 85% 持续 5min | 警告 |

### 推荐监控工具

- **轻量方案**：docker stats + cron 定时脚本 + 邮件告警
- **标准方案**：Prometheus + Grafana + Alertmanager
- **云服务方案**：阿里云 ARMS / 腾讯云 APM

---

## 7. 备份策略

### 数据库备份

```bash
# 手动备份
docker compose exec db pg_dump -U survey_user survey_db > backup_$(date +%Y%m%d_%H%M%S).sql

# 定时备份（crontab 示例：每天凌晨 3 点）
0 3 * * * docker compose -f /path/to/docker-compose.yml exec -T db pg_dump -U survey_user survey_db | gzip > /path/to/backups/survey_db_$(date +\%Y\%m\%d).sql.gz
```

### 备份保留策略

| 备份类型 | 保留时间 | 频率 |
|----------|----------|------|
| 每日备份 | 30 天 | 每天凌晨 3:00 |
| 每周备份 | 3 个月 | 每周日凌晨 3:00 |
| 每月备份 | 1 年 | 每月 1 日凌晨 3:00 |

### 恢复步骤

```bash
# 停止后端服务（避免数据写入）
docker compose stop backend

# 恢复数据库
gunzip -c backup_20260403.sql.gz | docker compose exec -T db psql -U survey_user survey_db

# 重启后端
docker compose start backend
```

---

## 8. 回滚方案

| 字段 | 内容 |
|------|------|
| 回滚命令 | `git checkout <previous-tag> && docker compose up -d --build` |
| 回滚版本 | 上一个稳定版本 tag |
| 回滚条件 | 服务启动失败、健康检查持续不通过、线上严重 Bug |

### 回滚操作步骤

```bash
# 1. 查看历史版本
git tag -l

# 2. 切换到上一版本
git checkout v0.0.1

# 3. 重新构建并启动
docker compose up -d --build

# 4. 验证服务正常
docker compose ps
curl http://localhost/api/v1/auth/login
```

---

## 9. 服务启动验证记录

| 服务 | 健康检查 | 状态 |
|------|----------|------|
| backend | GET /health -> 200 | 待验证 |
| frontend | Nginx 80 端口响应 | 待验证 |
| db | pg_isready 通过 | 待验证 |
| redis | redis-cli ping -> PONG | 待验证 |
| nginx | 反向代理转发正常 | 待验证 |

---

## 10. 异常记录

暂无异常记录。

---

## 11. 遗留事项

| 遗留项 | 说明 | 计划 |
|--------|------|------|
| SSL 证书 | Nginx HTTPS 配置已预留，需申请 Let's Encrypt 证书 | 部署后第一优先级 |
| SMTP 邮件 | MVP 阶段仅日志输出，需接入真实 SMTP | v0.2 |
| 微信登录 | 需申请微信开放平台 AppID | 产品侧确认后配置 |
| 监控接入 | 建议 Prometheus + Grafana | v0.2 |
| 备份自动化 | crontab 定时备份 + 异地存储 | 部署后配置 |
