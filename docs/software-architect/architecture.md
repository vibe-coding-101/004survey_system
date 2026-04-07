# 问卷调查系统 - 系统架构文档

**版本**：0.1.0
**日期**：2026-04-03
**作者**：小虾米（软件架构师）
**状态**：初稿

---

## 1. 技术栈选型

| 层级 | 技术 | 选型理由 |
|------|------|----------|
| 前端 Web | Vue 3 + TypeScript + Vite | 团队熟悉度高，组件生态成熟；Vite 开发体验好，HMR 快；TypeScript 提升代码健壮性 |
| 前端 UI 库 | Element Plus | Vue 3 生态最成熟的企业级 UI 库，表格/表单/弹窗组件齐全，适合管理后台场景 |
| 前端图表 | ECharts 5 | 图表类型丰富（饼图/柱状图/趋势图），国内社区活跃，支持按需引入减小体积 |
| 前端拖拽 | vue-draggable-plus | 基于 SortableJS 的 Vue 3 封装，拖拽排序功能开箱即用 |
| 小程序端 | Taro 3 + Vue 3 | 支持 Vue 3 语法，一套代码可编译到微信小程序；相比 uni-app 对 Vue 3 支持更完善 |
| 后端 | Python 3.11 + FastAPI | 异步高性能，自带 OpenAPI 文档生成；类型提示与 Pydantic 模型减少 Bug；Python 生态库丰富（Excel 导出、二维码生成等） |
| ORM | SQLAlchemy 2.0 (async) | Python 最成熟的 ORM，2.0 版本原生支持 async；Alembic 数据库迁移工具链完善 |
| 数据库 | PostgreSQL 15 | 功能最完善的开源关系型数据库；JSONB 类型天然支持问卷题目/选项的灵活结构；全文搜索支持 |
| 缓存 | Redis 7 | 会话管理、验证码存储、API 限流计数器、问卷热门数据缓存 |
| 消息队列 | MVP 阶段不引入 | MVP 用户量 <10,000，无需消息队列解耦；后续 v0.3+ 可引入 Celery + Redis 处理导出等异步任务 |
| 部署 | Docker + Docker Compose + Nginx | 容器化部署保证环境一致性；Docker Compose 简化编排；Nginx 反向代理 + SSL 终止 + 静态资源托管 |
| CI/CD | GitHub Actions | 项目托管在 GitHub，Actions 集成度最高；零成本，配置简单 |

### 选型取舍说明

**为什么选 Vue 3 而非 React**：
- 默认技术栈偏好 Vue 3
- Element Plus 在管理后台场景的组件完备性优于 Ant Design（尤其是表格、表单）
- Taro 对 Vue 3 的支持成熟，可复用前端逻辑代码

**为什么选 Taro 而非 uni-app**：
- Taro 对 Vue 3 + Composition API 支持更完整
- Taro 编译产物更接近原生小程序代码，性能更好
- 长期维护更活跃（京东团队持续投入）

**为什么选 FastAPI 而非 Django**：
- MVP 阶段不需要 Django Admin 等重型功能
- FastAPI 异步特性天然适合高并发问卷提交场景
- 自动生成 OpenAPI 文档，前后端协作效率高
- Pydantic 模型与 TypeScript 接口定义可自动同步

**为什么 MVP 不引入消息队列**：
- MVP 用户量 <10,000，数据导出等操作可直接同步处理
- 减少 MVP 基础设施复杂度
- Redis 本身可作为轻量级任务队列（后续可平滑迁移到 Celery）

---

## 2. 系统架构图

### 2.1 整体架构

```mermaid
flowchart TD
    subgraph Client["客户端"]
        Web["Web 浏览器<br/>Vue 3 + Element Plus"]
        MiniApp["微信小程序<br/>Taro 3 + Vue 3"]
    end

    subgraph Gateway["接入层"]
        Nginx["Nginx<br/>反向代理 / SSL / 静态资源"]
    end

    subgraph Backend["后端服务"]
        API["FastAPI 应用"]
        Auth["认证模块<br/>JWT + 微信 OAuth"]
        SurveyService["问卷服务"]
        AnswerService["答题服务"]
        StatsService["统计服务"]
        UserService["用户服务"]
    end

    subgraph Storage["存储层"]
        PG["PostgreSQL<br/>主数据库"]
        Redis["Redis<br/>缓存 / 会话 / 限流"]
    end

    subgraph External["外部服务"]
        WeChat["微信开放平台<br/>登录 / 小程序码"]
        Email["邮件服务<br/>SMTP（验证码/找回密码）"]
    end

    Web --> Nginx
    MiniApp --> Nginx
    Nginx --> API

    API --> Auth
    API --> SurveyService
    API --> AnswerService
    API --> StatsService
    API --> UserService

    Auth --> Redis
    Auth --> WeChat
    UserService --> PG
    UserService --> Email
    SurveyService --> PG
    SurveyService --> Redis
    AnswerService --> PG
    AnswerService --> Redis
    StatsService --> PG

    API -.->|"静态资源请求"| Nginx
```

### 2.2 数据流

```mermaid
sequenceDiagram
    participant U as 用户/填写者
    participant W as Web/小程序
    participant N as Nginx
    participant A as FastAPI
    participant R as Redis
    participant D as PostgreSQL
    participant E as 外部服务

    Note over U,E: 问卷创建流程
    U->>W: 创建问卷
    W->>N: POST /api/v1/surveys
    N->>A: 转发请求
    A->>R: 校验 JWT Token
    A->>D: INSERT survey + questions
    D-->>A: 返回 survey_id
    A-->>N: 201 Created
    N-->>W: 返回问卷数据
    W-->>U: 显示编辑器

    Note over U,E: 问卷提交流程
    U->>W: 填写并提交
    W->>N: POST /api/v1/surveys/{id}/submit
    N->>A: 转发请求
    A->>R: 检查限流 + 防重复
    A->>D: 校验问卷状态
    A->>D: INSERT responses
    D-->>A: 写入成功
    A-->>N: 200 OK
    N-->>W: 返回成功
    W-->>U: 显示感谢页
```

---

## 3. 模块划分

### 3.1 用户模块 (User Module)

- **职责**：用户注册、登录、鉴权、个人信息管理
- **对外接口**：
  - `POST /api/v1/auth/register` — 邮箱注册
  - `POST /api/v1/auth/login` — 邮箱登录
  - `POST /api/v1/auth/wechat/login` — 微信登录
  - `POST /api/v1/auth/password/reset` — 密码重置
  - `GET /api/v1/users/me` — 获取当前用户信息
  - `PUT /api/v1/users/me` — 更新用户信息
- **依赖模块**：无（基础模块）
- **核心逻辑**：
  - JWT Access Token（15 分钟） + Refresh Token（7 天）双 Token 方案
  - 微信登录：小程序 `wx.login()` 获取 code → 后端调用微信 API 换取 OpenID → 绑定/创建用户
  - 密码 bcrypt 加盐哈希存储
  - 邮箱验证码存储在 Redis（5 分钟过期）

### 3.2 问卷模块 (Survey Module)

- **职责**：问卷 CRUD、题目管理、问卷状态流转、问卷发布
- **对外接口**：
  - `POST /api/v1/surveys` — 创建问卷
  - `GET /api/v1/surveys` — 问卷列表（分页/筛选）
  - `GET /api/v1/surveys/{id}` — 问卷详情（创建者视角，含题目）
  - `PUT /api/v1/surveys/{id}` — 更新问卷（含题目批量更新）
  - `DELETE /api/v1/surveys/{id}` — 删除问卷
  - `POST /api/v1/surveys/{id}/publish` — 发布问卷
  - `POST /api/v1/surveys/{id}/close` — 停止收集
  - `POST /api/v1/surveys/{id}/duplicate` — 复制问卷
  - `GET /api/v1/surveys/{id}/publish-info` — 获取发布信息（链接/二维码）
- **依赖模块**：用户模块（权限校验）
- **核心逻辑**：
  - 问卷状态机：`draft` → `collecting` → `closed`
  - 题目与问卷采用 JSONB 存储，支持灵活的题型扩展（新增题型无需修改表结构）
  - 自动保存：前端 debounce 30 秒，调用 PUT 接口增量更新
  - 发布时生成唯一短链标识（6 位 Base62 编码）
  - 二维码通过后端生成（qrcode 库），缓存在 Redis

### 3.3 答题模块 (Answer Module)

- **职责**：问卷填写、提交、防重复、密码校验
- **对外接口**：
  - `GET /api/v1/public/surveys/{code}` — 获取问卷详情（填写者视角，公开接口）
  - `POST /api/v1/public/surveys/{code}/verify` — 密码校验
  - `POST /api/v1/public/surveys/{code}/submit` — 提交问卷
- **依赖模块**：问卷模块（获取问卷信息）
- **核心逻辑**：
  - 公开接口，无需登录即可访问
  - 防重复提交：基于 Redis Set 存储 `survey:{id}:submitters`，以 IP + User-Agent 指纹为 key
  - 提交前校验：问卷状态是否为 `collecting`、是否超过截止时间、是否超过回收上限
  - 答题数据以 JSONB 格式存储，一个提交一条记录

### 3.4 统计模块 (Statistics Module)

- **职责**：数据统计、图表数据、数据导出
- **对外接口**：
  - `GET /api/v1/surveys/{id}/stats/overview` — 统计概览
  - `GET /api/v1/surveys/{id}/stats/questions` — 题目维度统计
  - `GET /api/v1/surveys/{id}/responses` — 答卷明细列表
  - `GET /api/v1/surveys/{id}/responses/{rid}` — 单条答卷详情
  - `GET /api/v1/surveys/{id}/export` — 导出数据
- **依赖模块**：问卷模块、答题模块
- **核心逻辑**：
  - 统计概览使用 PostgreSQL 聚合查询，热数据可缓存到 Redis（TTL 30 秒）
  - 题目维度统计按题型分别计算：选择题用 COUNT + GROUP BY，评分题用 AVG + 分布统计
  - 数据导出：MVP 阶段同步生成 Excel/CSV 文件，利用 Python openpyxl 库
  - 后续 v0.3+ 可改为异步生成 + 下载链接

### 3.5 模板模块 (Template Module)

- **职责**：模板市场、模板使用（P2 阶段实现，MVP 仅预留接口和数据结构）
- **对外接口**（MVP 预留）：
  - `GET /api/v1/templates` — 模板列表
  - `GET /api/v1/templates/{id}` — 模板详情
  - `POST /api/v1/surveys/from-template/{id}` — 从模板创建问卷
- **依赖模块**：问卷模块
- **说明**：MVP 阶段仅实现数据库表结构和接口骨架，前端不展示模板市场

---

## 4. 数据模型

### 4.1 ER 图

```mermaid
erDiagram
    USER {
        uuid id PK
        string email UK
        string phone UK
        string password_hash
        string nickname
        string avatar_url
        string wechat_openid UK
        string user_type "personal | enterprise"
        string status "active | disabled"
        timestamp created_at
        timestamp updated_at
    }

    SURVEY {
        uuid id PK
        uuid user_id FK
        string title
        text description
        string status "draft | collecting | closed"
        string share_code UK
        string password
        jsonb settings
        int response_limit
        timestamp expired_at
        int response_count
        timestamp published_at
        timestamp created_at
        timestamp updated_at
    }

    QUESTION {
        uuid id PK
        uuid survey_id FK
        int sort_order
        string question_type "radio | checkbox | text | rating | select"
        text title
        jsonb options
        boolean required
        jsonb settings
        timestamp created_at
        timestamp updated_at
    }

    RESPONSE {
        uuid id PK
        uuid survey_id FK
        string submitter_fingerprint
        string ip_address
        string user_agent
        int duration_seconds
        jsonb answers
        timestamp submitted_at
    }

    TEMPLATE {
        uuid id PK
        string title
        text description
        string category
        jsonb questions
        string cover_url
        int use_count
        boolean is_official
        string status "active | disabled"
        timestamp created_at
    }

    USER ||--o{ SURVEY : creates
    SURVEY ||--o{ QUESTION : contains
    SURVEY ||--o{ RESPONSE : receives
```

### 4.2 字段说明

#### USER 表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK, DEFAULT gen_random_uuid() | 主键 |
| email | VARCHAR(255) | UNIQUE, NULLABLE | 邮箱，支持微信登录用户无邮箱 |
| phone | VARCHAR(20) | UNIQUE, NULLABLE | 手机号，预留 |
| password_hash | VARCHAR(255) | NULLABLE | bcrypt 哈希，微信登录用户无密码 |
| nickname | VARCHAR(100) | NOT NULL | 昵称 |
| avatar_url | VARCHAR(500) | NULLABLE | 头像 URL |
| wechat_openid | VARCHAR(100) | UNIQUE, NULLABLE | 微信 OpenID |
| user_type | VARCHAR(20) | NOT NULL, DEFAULT 'personal' | 用户类型 |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'active' | 账号状态 |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | 更新时间 |

#### SURVEY 表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| user_id | UUID | FK → USER.id, NOT NULL | 创建者 |
| title | VARCHAR(200) | NOT NULL | 问卷标题 |
| description | TEXT | NULLABLE | 问卷描述 |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'draft' | 状态 |
| share_code | VARCHAR(10) | UNIQUE, NULLABLE | 分享短链标识，发布时生成 |
| password | VARCHAR(50) | NULLABLE | 访问密码（可选） |
| settings | JSONB | NOT NULL, DEFAULT '{}' | 扩展设置（品牌 Logo、主题色、感谢页配置等） |
| response_limit | INTEGER | NULLABLE | 回收上限，NULL 表示不限制 |
| expired_at | TIMESTAMPTZ | NULLABLE | 截止时间，NULL 表示不限制 |
| response_count | INTEGER | NOT NULL, DEFAULT 0 | 回收数量（冗余计数，避免每次 COUNT） |
| published_at | TIMESTAMPTZ | NULLABLE | 发布时间 |
| created_at | TIMESTAMPTZ | NOT NULL | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL | 更新时间 |

#### QUESTION 表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| survey_id | UUID | FK → SURVEY.id, ON DELETE CASCADE | 所属问卷 |
| sort_order | INTEGER | NOT NULL | 排序序号 |
| question_type | VARCHAR(20) | NOT NULL | 题型：radio / checkbox / text / rating / select |
| title | TEXT | NOT NULL | 题干 |
| options | JSONB | NULLABLE | 选项列表 `[{"id": "xxx", "content": "选项A"}]`，填空题无此项 |
| required | BOOLEAN | NOT NULL, DEFAULT true | 是否必填 |
| settings | JSONB | NOT NULL, DEFAULT '{}' | 扩展设置（最大长度、评分范围、随机选项等） |
| created_at | TIMESTAMPTZ | NOT NULL | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL | 更新时间 |

#### RESPONSE 表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| survey_id | UUID | FK → SURVEY.id | 所属问卷 |
| submitter_fingerprint | VARCHAR(100) | NOT NULL | 提交者指纹（IP + UA hash） |
| ip_address | VARCHAR(45) | NULLABLE | IP 地址 |
| user_agent | TEXT | NULLABLE | 浏览器 User-Agent |
| duration_seconds | INTEGER | NOT NULL, DEFAULT 0 | 填写耗时（秒） |
| answers | JSONB | NOT NULL | 答题数据 `[{"question_id": "xxx", "value": "..."}]` |
| submitted_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | 提交时间 |

#### TEMPLATE 表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| title | VARCHAR(200) | NOT NULL | 模板标题 |
| description | TEXT | NULLABLE | 模板描述 |
| category | VARCHAR(50) | NOT NULL | 分类（满意度调查、市场调研等） |
| questions | JSONB | NOT NULL | 题目列表（快照结构） |
| cover_url | VARCHAR(500) | NULLABLE | 封面图 |
| use_count | INTEGER | NOT NULL, DEFAULT 0 | 使用次数 |
| is_official | BOOLEAN | NOT NULL, DEFAULT false | 是否官方模板 |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'active' | 状态 |
| created_at | TIMESTAMPTZ | NOT NULL | 创建时间 |

### 4.3 索引策略

| 表 | 索引字段 | 类型 | 理由 |
|----|---------|------|------|
| USER | email | UNIQUE B-Tree | 邮箱登录查询 + 唯一约束 |
| USER | wechat_openid | UNIQUE B-Tree | 微信登录查询 + 唯一约束 |
| SURVEY | user_id + status | B-Tree | 工作台按用户+状态筛选问卷 |
| SURVEY | share_code | UNIQUE B-Tree | 短链查找，高频访问 |
| SURVEY | status + expired_at | B-Tree | 状态校验与过期清理 |
| QUESTION | survey_id + sort_order | B-Tree | 按问卷查询题目并排序 |
| RESPONSE | survey_id + submitted_at | B-Tree | 按问卷查询答卷并按时间排序 |
| RESPONSE | survey_id + submitter_fingerprint | B-Tree | 防重复提交查询 |
| RESPONSE | answers | GIN | JSONB 索引，支持按题目维度聚合查询 |
| TEMPLATE | category + status | B-Tree | 模板市场按分类筛选 |

### 4.4 数据分层

- **热数据**：状态为 `collecting` 的问卷信息、近期提交的答卷（活跃问卷的统计数据缓存在 Redis，TTL 30 秒）
- **温数据**：已结束问卷的答卷数据、统计数据（仅 PostgreSQL 存储，无需缓存）
- **冷数据**：归档问卷、超过 6 个月的答卷（MVP 阶段不处理，后续可迁移至归档表或对象存储）

---

## 5. 目录结构规划

### 5.1 后端项目结构

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI 应用入口
│   ├── config.py                # 配置管理（环境变量）
│   ├── database.py              # 数据库连接与 Session 管理
│   ├── dependencies.py          # 通用依赖注入（鉴权、分页等）
│   │
│   ├── models/                  # SQLAlchemy ORM 模型
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── survey.py
│   │   ├── question.py
│   │   ├── response.py
│   │   └── template.py
│   │
│   ├── schemas/                 # Pydantic 请求/响应模型
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── survey.py
│   │   ├── question.py
│   │   ├── response.py
│   │   ├── stats.py
│   │   └── common.py            # 通用模型（分页、错误响应等）
│   │
│   ├── routers/                 # API 路由
│   │   ├── __init__.py
│   │   ├── auth.py              # 认证相关
│   │   ├── users.py             # 用户管理
│   │   ├── surveys.py           # 问卷 CRUD
│   │   ├── public.py            # 公开接口（填写/提交）
│   │   ├── stats.py             # 数据统计
│   │   └── templates.py         # 模板（预留）
│   │
│   ├── services/                # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── user_service.py
│   │   ├── survey_service.py
│   │   ├── answer_service.py
│   │   ├── stats_service.py
│   │   ├── auth_service.py
│   │   └── export_service.py
│   │
│   ├── utils/                   # 工具函数
│   │   ├── __init__.py
│   │   ├── security.py          # 密码哈希、JWT、限流
│   │   ├── qrcode.py            # 二维码生成
│   │   ├── share_code.py        # 短链生成
│   │   └── fingerprint.py       # 设备指纹生成
│   │
│   └── middleware/              # 中间件
│       ├── __init__.py
│       ├── rate_limit.py        # 限流
│       └── cors.py              # CORS 配置
│
├── alembic/                     # 数据库迁移
│   ├── versions/
│   └── env.py
├── alembic.ini
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

### 5.2 前端 Web 项目结构

```
frontend-web/
├── public/
│   └── favicon.ico
├── src/
│   ├── main.ts                  # 入口
│   ├── App.vue
│   ├── router/                  # 路由配置
│   │   └── index.ts
│   ├── stores/                  # Pinia 状态管理
│   │   ├── user.ts
│   │   └── survey.ts
│   ├── api/                     # API 调用封装
│   │   ├── client.ts            # Axios 实例 + 拦截器
│   │   ├── auth.ts
│   │   ├── survey.ts
│   │   ├── stats.ts
│   │   └── user.ts
│   ├── views/                   # 页面
│   │   ├── Login.vue
│   │   ├── Register.vue
│   │   ├── Dashboard.vue        # 工作台
│   │   ├── SurveyEditor.vue     # 问卷编辑器
│   │   ├── DataAnalysis.vue     # 数据分析
│   │   ├── Profile.vue          # 个人设置
│   │   └── public/
│   │       ├── SurveyFill.vue   # 问卷填写（公开）
│   │       └── ThankYou.vue     # 感谢页
│   ├── components/              # 组件
│   │   ├── common/              # 通用组件
│   │   ├── editor/              # 编辑器组件
│   │   │   ├── QuestionTypePanel.vue
│   │   │   ├── EditArea.vue
│   │   │   ├── PropertyPanel.vue
│   │   │   └── questions/      # 各题型编辑组件
│   │   ├── fill/                # 填写组件
│   │   │   └── questions/      # 各题型填写组件
│   │   └── stats/               # 统计组件
│   ├── composables/             # 组合式函数
│   │   ├── useAuth.ts
│   │   ├── useAutoSave.ts
│   │   └── useDragSort.ts
│   ├── styles/                  # 全局样式
│   └── utils/                   # 工具函数
│
├── index.html
├── vite.config.ts
├── tsconfig.json
└── package.json
```

### 5.3 小程序项目结构

```
frontend-miniapp/
├── src/
│   ├── app.config.ts            # Taro 全局配置
│   ├── app.ts
│   ├── app.scss
│   ├── pages/
│   │   ├── index/               # 首页（问卷列表入口）
│   │   ├── fill/                # 问卷填写页
│   │   ├── thank-you/           # 感谢页
│   │   └── profile/             # 个人中心
│   ├── components/              # 组件
│   │   └── questions/           # 各题型填写组件
│   ├── api/                     # API 调用（复用逻辑）
│   ├── stores/                  # 状态管理
│   └── utils/
├── project.config.json          # 微信小程序配置
├── config/                      # Taro 构建配置
└── package.json
```

---

## 6. 部署拓扑

### 6.1 部署模式

MVP 阶段采用**单体部署**（Docker Compose 编排），一台服务器运行所有服务。

```
┌─────────────────────────────────────────────┐
│              云服务器 (4C 8G)                 │
│                                             │
│  ┌─────────┐  ┌──────────┐  ┌───────────┐  │
│  │  Nginx  │  │ FastAPI  │  │ PostgreSQL │  │
│  │ :80/443 │─→│ :8000    │─→│ :5432      │  │
│  └────┬────┘  └──────────┘  └───────────┘  │
│       │                                     │
│       │   ┌──────────┐                      │
│       ├──→│ 静态资源  │  Vue 3 构建产物       │
│       │   └──────────┘                      │
│       │                                     │
│       │   ┌──────────┐                      │
│       └──→│  Redis   │                      │
│           │ :6379     │                      │
│           └──────────┘                      │
└─────────────────────────────────────────────┘
```

### 6.2 环境划分

| 环境 | 用途 | 数据 | 部署方式 |
|------|------|------|---------|
| 开发 (dev) | 本地开发 | SQLite / 本地 PG | docker-compose up |
| 测试 (staging) | 集成测试、UI 验收 | 测试数据（脱敏） | Docker 部署到测试服务器 |
| 生产 (production) | 线上服务 | 真实数据 | Docker 部署 + Nginx SSL |

### 6.3 扩展策略

- **MVP 阶段**：单实例部署，垂直扩展（升级服务器配置）
- **用户量增长后**：FastAPI 无状态，可水平扩展为多实例 + Nginx 负载均衡
- **数据库扩展**：PostgreSQL 读写分离（主从复制），热点查询走 Redis 缓存
- **存储扩展**：后续文件上传功能接入对象存储（阿里云 OSS / 腾讯云 COS）

---

## 7. 非功能需求落地方案

### 7.1 性能目标

| 指标 | PRD 要求 | 落地方案 |
|------|---------|---------|
| API P95 < 500ms | 数据库查询优化 + Redis 缓存热点数据；填空题统计不走 JSONB GIN 索引，改为应用层聚合 |
| 问卷提交 500 QPS | FastAPI 异步处理 + PostgreSQL 连接池；防重复提交走 Redis SET O(1) 操作 |
| PC 首屏 < 2s | Vite 代码分割 + 路由懒加载；Nginx 开启 gzip + 静态资源 CDN（后续） |
| 小程序首屏 < 3s | Taro 分包加载；问卷填写页数据量控制在 100KB 以内 |

### 7.2 高可用策略

- Nginx 健康检查：自动摘除异常 FastAPI 实例（多实例场景）
- PostgreSQL 每日自动备份：`pg_dump` + 定时任务，备份文件上传至对象存储
- Redis 持久化：开启 AOF，避免缓存数据丢失
- FastAPI 进程管理：Uvicorn + Supervisor/Systemd 自动重启

### 7.3 安全基线

| 安全项 | 方案 |
|--------|------|
| HTTPS | Nginx 配置 SSL 证书（Let's Encrypt），强制 HTTP → HTTPS 跳转 |
| 认证鉴权 | JWT 双 Token 方案；Access Token 15 分钟过期，Refresh Token 7 天 |
| 密码存储 | bcrypt 加盐哈希，cost factor = 12 |
| API 限流 | Redis 滑动窗口限流：普通接口 60 次/分钟，提交接口 10 次/分钟 |
| 防注入 | SQLAlchemy ORM 参数化查询，禁止拼接 SQL |
| 防刷 | 提交接口基于 IP + UA 指纹去重 + 单 IP 每日上限可配置 |
| CORS | 仅允许指定域名跨域访问 |
| 敏感数据 | 密码、Token 不落日志；邮箱等 PII 字段脱敏输出 |

---

## 8. 关键技术决策与权衡

### 8.1 题目存储：JSONB vs 独立题目表

**决策**：采用独立 QUESTION 表，选项用 JSONB 存储

**理由**：
- 题目有明确的查询需求（按问卷查询、按排序展示），独立表更易维护索引和约束
- 选项数据不需要单独查询，嵌入 JSONB 减少表关联
- 后续扩展新题型只需在 JSONB 中新增字段，无需改表结构

### 8.2 答题数据：JSONB vs 答题明细表

**决策**：每个提交一条 RESPONSE 记录，答案存 JSONB

**理由**：
- MVP 阶段统计需求相对简单，JSONB + GIN 索引可满足
- 减少表数量和 JOIN 开销
- 导出时直接读 JSONB 转换，无需多表关联
- 后续如果需要更复杂的分析，可通过 ETL 转换到列式存储

### 8.3 认证方案：JWT vs Session

**决策**：JWT 双 Token

**理由**：
- 无状态，天然支持后续水平扩展
- 小程序端不适合依赖服务端 Session（微信环境特殊性）
- Access Token 短过期 + Refresh Token 长过期，兼顾安全性和用户体验

### 8.4 短链生成方案

**决策**：6 位 Base62 编码（a-z, A-Z, 0-9）

**理由**：
- 62^6 = 568 亿种组合，远超 MVP 需求
- 生成的链接短且美观（如 `s.example.com/Ab3xK9`）
- 发布时生成，写入 SURVEY.share_code 字段

---

## 9. 待确认项

- [待确认 1] 微信开放平台账号是否已注册？微信登录需要开放平台的 AppID 和 AppSecret
- [待确认 2] 邮件服务选用哪家？SendGrid / 阿里云邮件推送 / 腾讯云 SES，影响验证码发送的到达率
- [待确认 3] 云服务商选择？阿里云 vs 腾讯云 vs 华为云，影响部署配置和域名备案流程
- [待确认 4] 域名是否已备案？国内服务器部署需要完成 ICP 备案
- [待确认 5] 问卷填写页的「分页模式」：PRD 提到逐页展示，设计稿按每页 3-5 题处理。是否支持创建者自定义每页题数？
