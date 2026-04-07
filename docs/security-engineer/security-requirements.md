# 问卷调查系统 - 安全需求清单

**版本**：0.1.0
**日期**：2026-04-03
**作者**：小虾米（安全工程师）
**状态**：初稿
**方法**：STRIDE 威胁建模

---

## 1. 系统安全边界

### 1.1 外部入口

| 入口 | 协议 | 面向对象 | 风险等级 |
|------|------|----------|----------|
| Nginx 反向代理（:80/:443） | HTTPS | Web 浏览器用户 | 高 |
| Nginx 反向代理（:80/:443） | HTTPS | 微信小程序用户 | 高 |
| 微信开放平台 API 回调 | HTTPS | 后端服务间调用 | 中 |
| SMTP 邮件服务 | SMTP/TLS | 后端服务间调用 | 低 |
| PostgreSQL（:5432） | TCP | 仅后端内部访问 | 中 |
| Redis（:6379） | TCP | 仅后端内部访问 | 中 |

### 1.2 敏感数据资产

| 数据类别 | 存储位置 | 脱敏要求 | 加密要求 |
|----------|----------|----------|----------|
| 用户密码（password_hash） | PostgreSQL USER 表 | 禁止返回前端 | bcrypt 哈希，cost factor >= 12 |
| JWT Secret Key | 环境变量 / 配置文件 | 禁止写入日志 | 传输层 TLS 保护 |
| 用户邮箱（email） | PostgreSQL USER 表 | 响应中可返回完整值；日志中脱敏 | 无额外加密 |
| 微信 OpenID（wechat_openid） | PostgreSQL USER 表 | 禁止返回前端 | 无额外加密 |
| 问卷访问密码（password） | PostgreSQL SURVEY 表 | API 响应中返回 null，禁止回显 | bcrypt 哈希存储 |
| 答卷数据（answers） | PostgreSQL RESPONSE 表 | 无需脱敏 | 无额外加密 |
| IP 地址（ip_address） | PostgreSQL RESPONSE 表 | 明细查询时脱敏 `192.168.1.***` | 无额外加密 |
| 邮箱验证码 | Redis（TTL 5 分钟） | 禁止写入日志 | 无额外加密 |
| Refresh Token | Redis 或 JWT 自包含 | 禁止写入日志 | 传输层 TLS 保护 |

### 1.3 信任边界划分

```
互联网（不可信）
    │
    ▼
┌──────────────────────────────┐
│ Nginx（SSL 终止 / 反向代理）  │ ← 信任边界入口
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ FastAPI 后端（半可信处理层）   │ ← 需校验所有输入
└──────┬───────────┬───────────┘
       │           │
       ▼           ▼
┌────────────┐ ┌────────────┐
│ PostgreSQL │ │   Redis    │ ← 内部可信网络
└────────────┘ └────────────┘

外部服务（微信 / SMTP） ← 不可信，需校验回调
```

---

## 2. STRIDE 威胁分析

### 2.1 Spoofing（身份伪造）

| 编号 | 攻击场景 | 影响范围 | 优先级 |
|------|----------|----------|--------|
| S-01 | 攻击者伪造或篡改 JWT Token，冒充其他用户访问/操作其问卷 | 可越权操作所有问卷资源，泄露答卷数据 | **P0** |
| S-02 | 攻击者伪造微信登录 code，尝试冒充已绑定微信的用户 | 账号劫持，获取受害者所有问卷和数据 | **P0** |
| S-03 | 攻击者盗用他人 Refresh Token 长期维持会话 | 持久性账号劫持 | **P0** |
| S-04 | 攻击者伪造 IP 和 User-Agent 指纹绕过防重复提交 | 恶意刷问卷提交，污染统计数据 | **P1** |

### 2.2 Tampering（数据篡改）

| 编号 | 攻击场景 | 影响范围 | 优先级 |
|------|----------|----------|--------|
| T-01 | 攻击者通过更新问卷接口（PUT）篡改他人问卷的题目或 settings | 破坏数据完整性，可能导致钓鱼问卷 | **P0** |
| T-02 | 攻击者在提交答案中注入恶意 JSONB 内容，篡改数据库查询逻辑 | 可能导致 SQL 注入或数据损坏 | **P0** |
| T-03 | 攻击者篡改问卷状态（绕过状态机直接将 closed 改为 collecting） | 破坏业务逻辑，可能导致已结束问卷重新开放 | **P1** |
| T-04 | 中间人攻击篡改 API 响应内容 | 篡改问卷题目或选项，误导填写者 | **P1** |
| T-05 | 攻击者篡改 survey_id 路径参数，尝试访问/操作其他用户的问卷 | 越权访问，数据泄露或篡改 | **P0** |

### 2.3 Repudiation（抵赖）

| 编号 | 攻击场景 | 影响范围 | 优先级 |
|------|----------|----------|--------|
| R-01 | 用户否认创建/删除了某份问卷，系统无操作日志可追溯 | 无法追责，纠纷无法仲裁 | **P1** |
| R-02 | 用户否认导出了答卷数据（含隐私信息），系统无审计记录 | 数据泄露无法溯源 | **P1** |
| R-03 | 管理员否认执行了账号禁用等操作 | 权限滥用无法追溯 | **P2** |

### 2.4 Information Disclosure（信息泄露）

| 编号 | 攻击场景 | 影响范围 | 优先级 |
|------|----------|----------|--------|
| I-01 | 问卷提交接口在错误消息中泄露服务器内部信息（堆栈跟踪、SQL 语句） | 暴露系统架构，辅助进一步攻击 | **P0** |
| I-02 | 攻击者通过遍历 survey_id（UUID）访问他人问卷详情或答卷数据 | 泄露用户问卷内容和填答者隐私 | **P0** |
| I-03 | 攻击者通过遍历 share_code（6 位 Base62）枚举所有公开问卷 | 发现并访问未设密码的私有问卷 | **P1** |
| I-04 | 日志中记录了密码、Token、验证码等敏感字段 | 日志泄露导致账号批量被盗 | **P0** |
| I-05 | 数据导出接口被滥用，批量下载含隐私信息的答卷数据 | GDPR/个人信息保护法合规风险 | **P0** |
| I-06 | API 响应中返回了 password 字段（问卷访问密码）或 wechat_openid | 敏感字段泄露 | **P0** |
| I-07 | PostgreSQL / Redis 未配置认证，被同网络其他容器直接访问 | 数据全量泄露 | **P0** |

### 2.5 Denial of Service（拒绝服务）

| 编号 | 攻击场景 | 影响范围 | 优先级 |
|------|----------|----------|--------|
| D-01 | 攻击者大量请求发送验证码接口，耗尽 SMTP 发送配额 | 合法用户无法收到验证码，无法注册/重置密码 | **P0** |
| D-02 | 攻击者大量提交问卷，耗尽 Redis 内存或数据库连接池 | 服务不可用，所有用户受影响 | **P0** |
| D-03 | 攻击者大量请求公开问卷详情接口（GET /public/surveys/{code}） | 数据库查询压力过大，影响整体服务 | **P1** |
| D-04 | 攻击者提交超大 JSONB payload（如单个 answer 价值数 MB 文本） | 存储和内存被耗尽 | **P0** |
| D-05 | 数据导出接口同步生成大文件，阻塞 FastAPI 事件循环 | 导出请求占满 worker，其他请求超时 | **P1** |

### 2.6 Elevation of Privilege（权限提升）

| 编号 | 攻击场景 | 影响范围 | 优先级 |
|------|----------|----------|--------|
| E-01 | 攻击者通过修改 JWT payload 中的 user_id 或 user_type 字段提升权限 | 越权访问任意用户资源或获得管理员权限 | **P0** |
| E-02 | 攻击者利用路径遍历或参数注入访问管理接口 | 获取未授权的管理功能 | **P0** |
| E-03 | 微信小程序端代码被反编译，提取 API 地址和通信逻辑 | 了解系统内部结构，辅助构造攻击 | **P1** |
| E-04 | Docker 容器以 root 用户运行，容器逃逸后获取宿主机权限 | 完全控制服务器 | **P0** |

---

## 3. 高风险接口清单

| 接口 | 方法 | 路径 | 风险等级 | 主要风险 |
|------|------|------|----------|----------|
| 提交问卷 | POST | `/api/v1/public/surveys/{share_code}/submit` | **Critical** | 无需鉴权 + 公开暴露 + JSONB 注入 + 恶意刷提交 |
| 发送验证码 | POST | `/api/v1/auth/send-verification` | **Critical** | 无需鉴权 + 可触发外部邮件发送 + 资源耗尽型 DoS |
| 密码校验 | POST | `/api/v1/public/surveys/{share_code}/verify` | **High** | 无需鉴权 + 密码暴力破解 |
| 邮箱登录 | POST | `/api/v1/auth/login` | **High** | 无需鉴权 + 暴力破解密码 |
| 密码重置 | POST | `/api/v1/auth/password/reset` | **High** | 无需鉴权 + 验证码爆破 + 账号接管 |
| 问卷详情（管理） | GET | `/api/v1/surveys/{survey_id}` | **High** | UUID 遍历 + 越权访问 |
| 更新问卷 | PUT | `/api/v1/surveys/{survey_id}` | **High** | 越权篡改 + JSONB 注入 |
| 删除问卷 | DELETE | `/api/v1/surveys/{survey_id}` | **High** | 越权删除 + 数据不可恢复 |
| 导出数据 | GET | `/api/v1/surveys/{survey_id}/export` | **High** | 批量隐私数据泄露 |
| 公开问卷详情 | GET | `/api/v1/public/surveys/{share_code}` | **Medium** | share_code 枚举 + 信息泄露 |
| 注册 | POST | `/api/v1/auth/register` | **Medium** | 批量注册垃圾账号 |
| 微信登录 | POST | `/api/v1/auth/wechat/login` | **Medium** | code 重放 + 账号劫持 |
| 刷新 Token | POST | `/api/v1/auth/refresh` | **Medium** | Token 盗用后长期有效 |
| 答卷明细 | GET | `/api/v1/surveys/{survey_id}/responses` | **Medium** | 越权访问 + 隐私数据泄露 |
| 更新用户信息 | PUT | `/api/v1/users/me` | **Low** | XSS via nickname/avatar_url |

---

## 4. 数据敏感点识别

### 4.1 用户隐私数据

| 数据 | 字段 | 表 | 保护措施 |
|------|------|-----|----------|
| 登录密码 | password_hash | USER | bcrypt 哈希（cost >= 12），禁止回显 |
| 邮箱地址 | email | USER | 日志中脱敏；API 可返回 |
| 手机号码 | phone | USER | 日志中脱敏；当前 MVP 未启用 |
| 微信 OpenID | wechat_openid | USER | 禁止在 API 响应中返回 |
| 用户头像 | avatar_url | USER | URL 校验（防 SSRF） |
| 用户昵称 | nickname | USER | XSS 过滤（防存储型 XSS） |

### 4.2 问卷数据

| 数据 | 字段 | 表 | 保护措施 |
|------|------|-----|----------|
| 问卷访问密码 | password | SURVEY | bcrypt 哈希存储，API 返回 null |
| 问卷内容 | title / description / settings | SURVEY / QUESTION | 资源归属校验 |
| 答卷内容 | answers | RESPONSE | 仅创建者可访问 |
| 提交者 IP | ip_address | RESPONSE | 明细查询时脱敏 |
| 提交者指纹 | submitter_fingerprint | RESPONSE | 不对外暴露 |
| 分享码 | share_code | SURVEY | 仅 6 位，可被枚举，依赖密码保护 |

### 4.3 系统凭证

| 凭证 | 存储方式 | 保护措施 |
|------|----------|----------|
| JWT Secret Key | 环境变量 `JWT_SECRET_KEY` | 不入代码仓库；生产环境至少 32 字节随机值；HMAC-SHA256 签名 |
| 微信 AppSecret | 环境变量 `WECHAT_APP_SECRET` | 不入代码仓库；禁止日志记录 |
| 数据库连接串 | 环境变量 `DATABASE_URL` | 不入代码仓库；生产环境使用强密码 |
| Redis 连接密码 | 环境变量 `REDIS_PASSWORD` | 不入代码仓库；开启 requirepass |
| SMTP 凭证 | 环境变量 `SMTP_*` | 不入代码仓库 |
| bcrypt pepper（可选） | 环境变量 `PASSWORD_PEPPER` | 不入代码仓库；在哈希前拼入密码 |

---

## 5. 安全加固要求

### 5.1 P0 — 必须实现

#### 5.1.1 认证鉴权

- [ ] **JWT 安全配置**
  - Secret Key 从环境变量读取，生产环境必须 >= 32 字节随机值，禁止硬编码
  - 使用 `HS256` 算法签名，禁止使用 `none` 算法
  - Access Token 过期时间 15 分钟，Refresh Token 过期时间 7 天
  - Token 中包含 `user_id`、`exp`、`iat`，禁止包含 `password_hash`、`openid` 等敏感字段
  - Refresh Token 轮换：每次刷新时签发新的 Refresh Token，旧 Token 立即失效
  - 实现 Refresh Token 黑名单（Redis SET），注销时将 Token 加入黑名单

- [ ] **资源归属校验**
  - 所有 `/api/v1/surveys/{survey_id}` 路径的接口，必须校验 `survey.user_id == current_user.id`
  - 校验失败返回 403（而非 404，避免信息泄露），统一错误消息为 "无权访问或资源不存在"
  - 将归属校验封装为 FastAPI Dependency，所有管理接口统一引用

- [ ] **登录防暴力破解**
  - 连续登录失败 5 次，锁定该 IP 15 分钟（Redis key: `lockout:{ip}`）
  - 锁定期间返回 429 + 错误码 42901
  - 登录成功后清除失败计数

- [ ] **微信登录安全**
  - 后端调用微信 API 时校验 `session_key` 签名
  - 微信 code 仅可使用一次，使用后立即失效
  - OpenID 与用户绑定关系变更时（换绑），需二次验证

#### 5.1.2 输入校验

- [ ] **Pydantic 模型严格校验**
  - 所有请求体通过 Pydantic Model 校验，禁止直接读取 `request.json()` 后无校验使用
  - 字符串字段设置最大长度限制：title <= 200，description <= 5000，nickname <= 50
  - 数值字段设置合理范围：rating 1-5，duration_seconds 0-7200，page_size 1-100
  - UUID 路径参数使用 Pydantic `UUID` 类型校验，拒绝非法格式

- [ ] **JSONB 答案校验**
  - 提交接口必须校验 `answers` 数组中每个元素：
    - `question_id` 必须属于该问卷
    - `value` 类型必须匹配题目类型（radio → str，checkbox → list，text → str，rating → int，select → str）
    - text 类型 `value` 最大长度 <= 5000 字符
    - checkbox 类型 `value` 元素个数不超过该题选项数
    - 所有 options 中的 ID 必须是该题的有效选项
  - 拒绝包含未知字段的 answer 对象

- [ ] **URL / 文件路径校验**
  - `avatar_url`、`brand_logo_url`、`thank_you_redirect_url` 等 URL 字段：
    - 仅允许 `http://` 或 `https://` 协议（防 SSRF）
    - 禁止内网 IP 地址（`10.*`、`172.16-31.*`、`192.168.*`、`127.*`、`0.0.0.0`）
    - 使用 Pydantic `HttpUrl` 类型校验

- [ ] **问卷访问密码校验**
  - 密码长度限制 1-50 字符
  - 密码使用 bcrypt 哈希后存储，禁止明文存储
  - API 响应中 `password` 字段始终返回 `null`，`has_password` 返回布尔值标识是否存在密码
  - 密码验证接口限制尝试频率：同一 share_code 同一 IP 最多 10 次/分钟

#### 5.1.3 限流防刷

- [ ] **分级限流策略**（基于 Redis 滑动窗口实现）

  | 接口 | 限流维度 | 限流规则 | 超限响应 |
  |------|---------|---------|---------|
  | `POST /auth/register` | IP | 5 次/分钟 | 429 |
  | `POST /auth/send-verification` | 邮箱 + IP | 1 次/60秒/邮箱，10 次/小时/IP | 429 |
  | `POST /auth/login` | IP | 10 次/分钟 | 429 |
  | `POST /auth/wechat/login` | IP | 10 次/分钟 | 429 |
  | `POST /auth/password/reset` | IP | 5 次/分钟 | 429 |
  | `POST /public/surveys/{code}/submit` | IP + 指纹 | 10 次/分钟/IP | 429 |
  | `POST /public/surveys/{code}/verify` | IP + share_code | 10 次/分钟/IP | 429 |
  | `GET /public/surveys/{code}` | IP | 60 次/分钟 | 429 |
  | `GET /surveys/{id}/export` | 用户 | 5 次/分钟 | 429 |
  | 通用需鉴权接口 | 用户 | 60 次/分钟 | 429 |

- [ ] **提交防重复**
  - 基于 Redis Set 存储 `survey:{id}:submitters`，key 为 `sha256(ip + user_agent)`
  - 提交前检查指纹是否已存在，存在则返回 409 + 错误码 40901
  - Redis Key TTL 与问卷截止时间对齐（或默认 30 天）

- [ ] **Payload 大小限制**
  - Nginx 层设置 `client_max_body_size 1m`，拒绝超大请求体
  - FastAPI 层对 `answers` 数组长度限制：不超过该问卷题目数量
  - 单个 `text` 类型答案最大 5000 字符
  - 总请求体 JSON 不超过 100KB

#### 5.1.4 数据加密

- [ ] **传输加密**
  - Nginx 强制 HTTPS，HTTP 301 跳转到 HTTPS
  - TLS 版本 >= 1.2，禁用 TLS 1.0/1.1
  - 禁用弱密码套件（RC4、DES、3DES、MD5）
  - 开启 HSTS 头：`Strict-Transport-Security: max-age=31536000; includeSubDomains`

- [ ] **存储加密**
  - 密码字段：bcrypt 哈希，cost factor >= 12
  - 问卷访问密码：bcrypt 哈希存储
  - JWT Secret：环境变量，不落盘到代码仓库
  - 数据库凭证：环境变量，不落盘到代码仓库
  - Redis 开启 `requirepass`，禁止无密码访问

#### 5.1.5 CORS / CSP

- [ ] **CORS 配置**
  - FastAPI CORS 中间件仅允许指定域名：
    - 生产环境：问卷系统域名（如 `https://s.example.com`）
    - 测试环境：`http://localhost:*`
  - 禁止使用 `Access-Control-Allow-Origin: *`
  - `Access-Control-Allow-Credentials: true`
  - `Access-Control-Allow-Methods` 仅列出实际使用的方法（GET, POST, PUT, DELETE, OPTIONS）
  - `Access-Control-Max-Age: 86400`

- [ ] **安全响应头**
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `X-XSS-Protection: 1; mode=block`
  - `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self' https://api.example.com`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: camera=(), microphone=(), geolocation=()`

#### 5.1.6 小程序安全

- [ ] **通信安全**
  - 小程序与后端通信强制 HTTPS（微信平台强制要求）
  - 敏感 API（登录、支付等）使用微信安全通道
  - 后端校验请求来源 User-Agent 包含 `MicroMessenger`

- [ ] **代码保护**
  - 小程序代码发布前开启代码混淆
  - API 地址使用环境变量注入，不硬编码
  - 不在前端存储敏感信息（Token 存 wx.storage 并设置过期清理）

#### 5.1.7 日志审计

- [ ] **日志记录规范**
  - 每个管理接口请求记录：时间戳、请求方法、路径、用户 ID、IP、响应状态码、耗时
  - 关键操作单独记录（创建/删除问卷、发布/停止收集、数据导出、密码修改、登录/注册）
  - 日志格式：JSON 结构化，便于 ELK 等工具采集

- [ ] **敏感信息过滤**
  - 以下字段禁止出现在日志中：password、password_hash、token、access_token、refresh_token、verification_code、wechat_openid、JWT secret
  - 使用日志过滤器自动脱敏 email（如 `z***@example.com`）

---

### 5.2 P1 — 建议实现

#### 5.2.1 认证鉴权增强

- [ ] 支持 JWT Token 注销（黑名单机制）：用户主动退出登录时将 Access Token 的 `jti` 加入 Redis 黑名单，TTL 等于 Token 剩余有效期
- [ ] 异地登录检测：同一用户从新 IP 登录时发送邮件通知
- [ ] 密码复杂度策略：至少包含大小写字母 + 数字，8-32 位

#### 5.2.2 防刷增强

- [ ] 提交问卷时增加图形验证码（可选开启）：问卷创建者可配置是否需要验证码
- [ ] 微信小程序端使用微信安全内容检测 API，校验提交内容是否合规
- [ ] 单 IP 每日提交总量上限（可配置，如单 IP 每日最多提交 100 份问卷）

#### 5.2.3 数据保护增强

- [ ] 数据导出文件名使用随机标识而非 share_code，防止文件被枚举
- [ ] 导出文件设置下载链接有效期（如 1 小时后失效）
- [ ] 用户注销账号时软删除，30 天后硬删除关联数据
- [ ] 数据库备份文件加密存储

#### 5.2.4 运维安全

- [ ] 数据库每日自动备份 + 备份文件上传至对象存储（加密）
- [ ] Redis 开启 AOF 持久化，防止缓存数据丢失
- [ ] FastAPI 运行在非 root 用户下（Docker 容器内使用 `USER app` 指令）
- [ ] 定期更新 Docker 基础镜像，修复已知 CVE

#### 5.2.5 监控告警

- [ ] 登录失败率异常告警（单 IP 1 分钟内失败 > 10 次）
- [ ] 问卷提交量突增告警（单问卷 1 分钟内提交 > 正常值 5 倍）
- [ ] API 错误率异常告警（5xx 错误率 > 1%）

---

### 5.3 P2 — 后续跟进

- [ ] 接入 WAF（Web Application Firewall），防御 OWASP Top 10 攻击
- [ ] 实现安全 CSP 迁移（从 report-only 到 enforce 模式）
- [ ] 数据库字段级加密（如 email 使用 pgcrypto 加密存储）
- [ ] 引入安全扫描工具到 CI/CD 流水线（如 Bandit 扫描 Python 代码、Trivy 扫描容器镜像）
- [ ] 定期进行渗透测试（每季度或重大版本发布前）
- [ ] 安全合规评估（GDPR / 《个人信息保护法》合规自查）
- [ ] 实现账号操作二次验证（修改邮箱/解绑微信需验证码确认）

---

## 6. 安全编码规范

### 6.1 FastAPI 后端

#### 6.1.1 SQL 注入防护

```python
# 禁止：字符串拼接 SQL
# query = f"SELECT * FROM surveys WHERE id = '{survey_id}'"

# 正确：使用 SQLAlchemy ORM 参数化查询
stmt = select(Survey).where(Survey.id == survey_id)
result = await session.execute(stmt)

# 正确：使用 SQLAlchemy Core 参数化
stmt = survey_table.select().where(survey_table.c.id == survey_id)
```

#### 6.1.2 JWT 处理

```python
# 禁止：使用 none 算法
# 禁止：Secret 硬编码

# 正确：从环境变量读取密钥
from app.config import settings

def create_access_token(user_id: str) -> str:
    payload = {
        "sub": user_id,         # 用户 ID
        "exp": datetime.utcnow() + timedelta(minutes=15),
        "iat": datetime.utcnow(),
        "type": "access",
        "jti": str(uuid4()),    # Token 唯一标识，用于黑名单
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm="HS256")

def verify_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
        # 检查黑名单
        if await is_token_revoked(payload["jti"]):
            raise HTTPException(status_code=401, detail="Token 已失效")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token 已过期")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token 无效")
```

#### 6.1.3 密码处理

```python
import bcrypt

# 哈希密码
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)  # cost factor = 12
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

# 验证密码
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8")
    )
```

#### 6.1.4 错误处理

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)

app = FastAPI()

# 全局异常处理器：禁止泄露堆栈信息
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": 50001,
            "message": "服务器内部错误",  # 不暴露 exc 内容
            "data": None
        }
    )
```

#### 6.1.5 Pydantic 输入校验示例

```python
from pydantic import BaseModel, Field, EmailStr, HttpUrl, field_validator
import re

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=32)
    nickname: str = Field(..., min_length=2, max_length=50)
    verification_code: str = Field(..., pattern=r"^\d{6}$")

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("密码必须同时包含字母和数字")
        return v

class AnswerSubmit(BaseModel):
    question_id: UUID
    value: str | list[str] | int  # 根据 question_type 区分

    @field_validator("value")
    @classmethod
    def validate_text_length(cls, v):
        if isinstance(v, str) and len(v) > 5000:
            raise ValueError("文本答案不能超过 5000 字符")
        return v
```

### 6.2 Vue 3 / Taro 前端

#### 6.2.1 XSS 防护

```typescript
// Vue 3 默认转义 HTML，以下场景需特别注意：

// 禁止：v-html 渲染用户输入
// <div v-html="userInput" />  // 危险！

// 正确：使用文本插值或组件
// <div>{{ userInput }}</div>  // 安全，自动转义

// 如果必须渲染富文本（如问卷感谢页），使用 DOMPurify 清洗
import DOMPurify from "dompurify";
const safeHtml = DOMPurify.sanitize(userRichText);
```

#### 6.2.2 Token 存储

```typescript
// 禁止：Token 存储在 URL 参数或 localStorage（XSS 可读取）

// Web 端推荐：httpOnly Cookie（需后端配合）或内存存储 + Refresh Token 自动恢复
// 如果使用 localStorage（权衡方案），必须：
// 1. 设置短期 Access Token（15 分钟）
// 2. 页面关闭时清除
// 3. CSP 策略限制外部脚本

// 小程序端推荐：wx.setStorageSync + 过期时间检查
function setToken(token: string, expiresIn: number) {
  const expireAt = Date.now() + expiresIn * 1000;
  wx.setStorageSync("access_token", token);
  wx.setStorageSync("token_expire_at", expireAt);
}
```

#### 6.2.3 API 请求封装

```typescript
// Axios 拦截器：统一处理 Token 和错误
import axios from "axios";

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,  // 环境变量
  timeout: 10000,
});

// 请求拦截：注入 Token
apiClient.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 响应拦截：处理 401 自动刷新
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Token 过期，尝试刷新
      const newToken = await refreshAccessToken();
      if (newToken) {
        error.config.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(error.config);  // 重试
      }
      // 刷新失败，跳转登录
      redirectToLogin();
    }
    return Promise.reject(error);
  }
);
```

### 6.3 数据库配置

#### 6.3.1 PostgreSQL 安全配置

```sql
-- 1. 创建专用数据库用户（禁止使用超级用户运行应用）
CREATE USER survey_app WITH PASSWORD '强随机密码';
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO survey_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO survey_app;
-- 禁止 DDL 权限（表结构变更通过 Alembic 迁移执行）

-- 2. 连接加密
-- postgresql.conf
-- ssl = on
-- ssl_cert_file = '/path/to/server.crt'
-- ssl_key_file = '/path/to/server.key'

-- 3. 访问控制
-- pg_hba.conf
-- TYPE  DATABASE     USER         ADDRESS          METHOD
-- host  survey_db    survey_app   127.0.0.1/32     scram-sha-256
-- 禁止使用 trust 认证方式
```

#### 6.3.2 Redis 安全配置

```conf
# redis.conf

# 1. 绑定地址（仅允许本机和 Docker 内网访问）
bind 127.0.0.1 172.16.0.0/12

# 2. 设置密码
requirepass <强随机密码>

# 3. 禁用危险命令
rename-command FLUSHDB ""
rename-command FLUSHALL ""
rename-command DEBUG ""
rename-command CONFIG ""

# 4. 开启 AOF 持久化
appendonly yes
appendfsync everysec
```

#### 6.3.3 Docker 安全配置

```dockerfile
# Dockerfile
FROM python:3.11-slim

# 创建非 root 用户
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 以非 root 用户运行
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml 关键安全配置
services:
  backend:
    build: ./backend
    user: "1000:1000"  # 非 root
    read_only: true     # 只读文件系统
    tmpfs:
      - /tmp
    environment:
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
      - DATABASE_URL=${DATABASE_URL}
    # 禁止特权模式
    privileged: false
    # 限制资源
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: "1.0"

  postgres:
    image: postgres:15
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - pg_data:/var/lib/postgresql/data
    # 不映射端口到宿主机
    # ports: 不设置，仅容器网络可达

  redis:
    image: redis:7
    command: redis-server --requirepass ${REDIS_PASSWORD}
    # 不映射端口到宿主机
```

---

## 7. 待确认项

- [待确认 1] JWT Secret Key 生成方式：建议使用 `openssl rand -hex 32` 在部署时生成，需确认运维流程
- [待确认 2] 数据库备份策略：pg_dump 频率和保留周期待定，建议每日全量备份 + 保留 7 天
- [待确认 3] WAF 选型：MVP 阶段是否引入？若不引入，需确认 Nginx 层面的基础防护规则
- [待确认 4] 安全扫描工具：CI/CD 中是否集成 Bandit（Python SAST）和 Trivy（容器扫描）？
- [待确认 5] 微信小程序内容安全：是否需要接入微信内容安全 API，对用户提交的文本内容进行合规检测？
- [待确认 6] 个人信息保护合规：系统收集邮箱、IP 地址等个人信息，是否需要进行隐私政策声明和数据收集告知？
- [待确认 7] 密码策略：是否强制要求密码包含大小写字母 + 数字？当前 PRD 仅要求 8-32 位
- [待确认 8] share_code 安全性：6 位 Base62 理论空间 568 亿，但实际可被枚举。是否需要增加长度或引入其他防枚举机制（如 IP 限频 + 验证码）？
