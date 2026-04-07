# 问卷调查系统 - 后端开发说明

**版本**：0.1.0
**日期**：2026-04-03
**作者**：小虾米（后端工程师）
**状态**：初版

---

## 1. 环境要求

| 依赖 | 版本要求 |
|------|---------|
| Python | >= 3.11 |
| PostgreSQL | >= 15 |
| Redis | >= 7 |
| pip | 最新版 |

## 2. 本地启动

```bash
# 1. 进入后端目录
cd src/backend

# 2. 创建并激活虚拟环境（B019: 推荐使用 Python >= 3.11）
python3.11 -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入实际的数据库连接串、Redis 地址、JWT 密钥等

# 5. 执行数据库迁移
alembic upgrade head

# 6. 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 7. 访问 API 文档
# Swagger UI: http://localhost:8000/docs
# ReDoc:       http://localhost:8000/redoc
```

## 3. 目录说明

```
src/backend/
├── app/
│   ├── main.py              # FastAPI 应用入口，中间件、路由注册
│   ├── config.py             # 配置管理，从环境变量读取所有配置
│   ├── database.py           # 数据库连接与会话管理（async）
│   │
│   ├── models/               # SQLAlchemy ORM 模型
│   │   ├── user.py           # 用户模型
│   │   ├── survey.py         # 问卷模型
│   │   ├── question.py       # 题目模型
│   │   ├── response.py       # 答卷模型
│   │   └── template.py       # 模板模型
│   │
│   ├── schemas/              # Pydantic 请求/响应模型
│   │   ├── user.py           # 用户相关 Schema
│   │   ├── survey.py         # 问卷相关 Schema
│   │   └── response.py       # 答卷/统计相关 Schema
│   │
│   ├── routers/              # API 路由
│   │   ├── auth.py           # 认证（注册/登录/微信/密码）
│   │   ├── users.py          # 用户管理
│   │   ├── surveys.py        # 问卷 CRUD + 发布
│   │   ├── public.py         # 公开接口（填写/提交）
│   │   ├── statistics.py     # 数据统计
│   │   └── templates.py      # 模板（MVP 预留）
│   │
│   ├── services/             # 业务逻辑层
│   │   ├── auth_service.py   # 认证业务逻辑
│   │   ├── survey_service.py # 问卷业务逻辑
│   │   └── statistics_service.py  # 统计业务逻辑
│   │
│   └── core/                 # 核心模块
│       ├── security.py       # JWT 双 Token、bcrypt 密码
│       ├── deps.py           # 依赖注入（当前用户、分页、客户端信息）
│       ├── exceptions.py     # 全局异常处理
│       └── rate_limit.py     # Redis 滑动窗口限流
│
├── alembic/                  # 数据库迁移
│   ├── env.py                # 迁移环境配置
│   ├── script.py.mako        # 迁移脚本模板
│   └── versions/             # 迁移版本文件
│
├── alembic.ini               # Alembic 配置
├── requirements.txt          # Python 依赖
└── .env.example              # 环境变量模板
```

## 4. 环境变量说明

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `DATABASE_URL` | PostgreSQL 异步连接串 | `postgresql+asyncpg://user:pass@localhost:5432/survey_db` |
| `REDIS_URL` | Redis 连接串 | `redis://:password@localhost:6379/0` |
| `JWT_SECRET_KEY` | JWT 签名密钥（>=32字节随机值） | `openssl rand -hex 32` 生成 |
| `JWT_ALGORITHM` | JWT 算法 | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access Token 过期时间（分钟） | `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh Token 过期时间（天） | `7` |
| `WECHAT_APP_ID` | 微信开放平台 AppID | `wx...` |
| `WECHAT_APP_SECRET` | 微信开放平台 AppSecret | `...` |
| `CORS_ORIGINS` | 允许的跨域来源（JSON 数组） | `["http://localhost:3000"]` |
| `SHARE_CODE_BASE_URL` | 分享链接基础 URL | `https://s.example.com/f` |
| `RATE_LIMIT_ENABLED` | 是否启用限流 | `true` |

## 5. 已实现接口清单

### 认证接口

| 接口 | 方法 | 状态 |
|------|------|------|
| `/api/v1/auth/register` | POST | 已完成 |
| `/api/v1/auth/send-verification` | POST | 已完成 |
| `/api/v1/auth/login` | POST | 已完成 |
| `/api/v1/auth/wechat/login` | POST | 已完成 |
| `/api/v1/auth/refresh` | POST | 已完成 |
| `/api/v1/auth/logout` | POST | 已完成（B008 新增） |
| `/api/v1/auth/password/reset` | POST | 已完成 |
| `/api/v1/auth/password/change` | PUT | 已完成 |

### 用户管理

| 接口 | 方法 | 状态 |
|------|------|------|
| `/api/v1/users/me` | GET | 已完成 |
| `/api/v1/users/me` | PUT | 已完成 |

### 问卷管理

| 接口 | 方法 | 状态 |
|------|------|------|
| `/api/v1/surveys` | POST | 已完成 |
| `/api/v1/surveys` | GET | 已完成 |
| `/api/v1/surveys/{id}` | GET | 已完成 |
| `/api/v1/surveys/{id}` | PUT | 已完成 |
| `/api/v1/surveys/{id}` | DELETE | 已完成 |
| `/api/v1/surveys/{id}/publish` | POST | 已完成 |
| `/api/v1/surveys/{id}/close` | POST | 已完成 |
| `/api/v1/surveys/{id}/duplicate` | POST | 已完成 |
| `/api/v1/surveys/{id}/publish-info` | GET | 已完成 |

### 公开接口

| 接口 | 方法 | 状态 |
|------|------|------|
| `/api/v1/public/surveys/{share_code}` | GET | 已完成 |
| `/api/v1/public/surveys/{share_code}/verify` | POST | 已完成 |
| `/api/v1/public/surveys/{share_code}/submit` | POST | 已完成 |

### 数据统计

| 接口 | 方法 | 状态 |
|------|------|------|
| `/api/v1/surveys/{id}/stats/overview` | GET | 已完成 |
| `/api/v1/surveys/{id}/stats/questions` | GET | 已完成 |
| `/api/v1/surveys/{id}/responses` | GET | 已完成 |
| `/api/v1/surveys/{id}/responses/{rid}` | GET | 已完成 |
| `/api/v1/surveys/{id}/export` | GET | 已完成 |

### 模板接口（MVP 预留）

| 接口 | 方法 | 状态 |
|------|------|------|
| `/api/v1/templates` | GET | 已完成（骨架） |
| `/api/v1/templates/{id}` | GET | 已完成（骨架） |
| `/api/v1/surveys/from-template/{id}` | POST | 已完成（骨架） |

## 6. 安全措施落实情况

| 安全需求 | 优先级 | 落实情况 |
|---------|--------|---------|
| JWT 双 Token（access + refresh） | P0 | 已实现 |
| 密码 bcrypt 加密（cost=12） | P0 | 已实现 |
| Pydantic 严格输入校验 | P0 | 已实现 |
| Redis 滑动窗口限流 | P0 | 已实现 |
| SQL 注入防护（ORM 参数化） | P0 | 已实现 |
| CORS 配置（仅允许指定域名） | P0 | 已实现 |
| 敏感数据不记入日志 | P0 | 已实现 |
| 越权访问校验（问卷归属检查） | P0 | 已实现 |
| 登录防暴力破解（IP 锁定） | P0 | 已实现 |
| 提交防重复（设备指纹） | P0 | 已实现 |
| 全局异常处理（禁止泄露堆栈） | P0 | 已实现 |
| 安全响应头 | P0 | 已实现 |
| 密码强度校验 | P1 | 已实现 |
| IP 地址脱敏 | P0 | 已实现 |
| 验证码 Redis 存储（TTL 5min） | P0 | 已实现 |

## 7. 数据库迁移

```bash
# 生成迁移脚本
alembic revision --autogenerate -m "init tables"

# 执行迁移
alembic upgrade head

# 回滚到上一个版本
alembic downgrade -1

# 查看当前版本
alembic current
```

## 8. 变更记录

- [2026-04-03] [新增] 初版后端代码，完成全部接口实现
- [2026-04-03] [修复] B001/B002/B003/B004: User 模型语法错误、重复字段、缺少 password_hash（已修复）
- [2026-04-03] [修复] B005: 验证码改用 secrets.randbelow（已修复）
- [2026-04-03] [修复] B006: share_code 改用 secrets.choice（已修复）
- [2026-04-03] [修复] B007: Refresh Token 轮换，旧 Token 加入 Redis 黑名单
- [2026-04-03] [修复] B008: 新增 POST /api/v1/auth/logout 注销接口，Access Token 加入黑名单
- [2026-04-03] [修复] B009: SurveyDetail Schema password 字段强制返回 null
- [2026-04-03] [修复] B011: user_agent 字段从 Text 改为 String(1000)，service 层截断
- [2026-04-03] [修复] B012: 验证码比对改用 hmac.compare_digest
- [2026-04-03] [修复] B013: get_client_ip 取 X-Forwarded-For 最后一个值
- [2026-04-03] [修复] B014: CORS allow_headers 从通配符改为显式列表
- [2026-04-03] [修复] B015: 添加 Content-Security-Policy 响应头
- [2026-04-03] [修复] B016: 微信登录校验 errcode，区分 API 故障和 code 无效
- [2026-04-03] [修复] B017: 登录失败锁定改用 Redis Lua 脚本保证原子性
- [2026-04-03] [修复] B019: 补充虚拟环境创建说明，新增 .gitignore
- [2026-04-03] [修复] B020: 验证码生成时打印日志（MVP 阶段）
- [2026-04-03] [修复] B021: 全部 datetime.utcnow() 替换为 datetime.now(timezone.utc)
- [2026-04-03] [修复] B022: QuestionBase title max_length 从 2000 改为 200
