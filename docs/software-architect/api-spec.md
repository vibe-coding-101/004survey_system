# 问卷调查系统 - API 接口规范

**版本**：0.1.0
**日期**：2026-04-03
**作者**：小虾米（软件架构师）
**状态**：初稿

---

## 1. 全局约定

### 1.1 Base URL

```
生产环境：https://api.example.com
测试环境：https://api-staging.example.com
开发环境：http://localhost:8000
```

### 1.2 API 版本管理

- URL 路径版本：`/api/v1/...`
- 当前版本：v1
- 版本升级策略：v2 引入不兼容变更时，v1 至少保留 6 个月的过渡期

### 1.3 鉴权方式

| 接口类型 | 鉴权方式 |
|---------|---------|
| 需登录接口 | Bearer Token (JWT)，请求头 `Authorization: Bearer <access_token>` |
| 公开接口（填写/提交） | 无需鉴权；可选密码保护 |
| 管理接口 | Bearer Token + 资源归属校验（只能操作自己的问卷） |

### 1.4 统一响应格式

**成功响应**：

```json
{
  "code": 200,
  "message": "success",
  "data": { ... }
}
```

**错误响应**：

```json
{
  "code": 400,
  "message": "参数缺失或格式错误",
  "data": null
}
```

**分页响应**：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [ ... ],
    "total": 100,
    "page": 1,
    "page_size": 20,
    "total_pages": 5
  }
}
```

### 1.5 HTTP 状态码使用

| 状态码 | 含义 |
|--------|------|
| 200 | 请求成功 |
| 201 | 创建成功 |
| 204 | 删除成功（无响应体） |
| 400 | 参数错误 / 业务逻辑校验失败 |
| 401 | 未认证（Token 缺失或过期） |
| 403 | 无权限（资源不属于当前用户） |
| 404 | 资源不存在 |
| 409 | 冲突（重复提交、已存在等） |
| 422 | 请求体格式错误（Pydantic 校验失败） |
| 429 | 请求过于频繁（限流） |
| 500 | 服务器内部错误 |

### 1.6 错误码规范

| 错误码 | 含义 | 适用场景 |
|--------|------|---------|
| 40001 | 参数缺失 | 必填字段为空 |
| 40002 | 参数格式错误 | 邮箱格式、UUID 格式等 |
| 40003 | 业务逻辑错误 | 问卷标题为空、无题目就发布等 |
| 40101 | Token 缺失 | 未携带 Authorization 头 |
| 40102 | Token 过期 | Access Token 已过期 |
| 40103 | Token 无效 | Token 解析失败或被篡改 |
| 40301 | 无权限 | 操作他人资源 |
| 40401 | 资源不存在 | 问卷/用户/答卷不存在 |
| 40901 | 重复提交 | 同一用户重复填写问卷 |
| 40902 | 资源已存在 | 邮箱已注册 |
| 42901 | 请求限流 | 超出速率限制 |
| 50001 | 服务器内部错误 | 未预期异常 |

### 1.7 分页、排序、筛选规范

**分页参数**（Query String）：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| page | int | 1 | 页码（从 1 开始） |
| page_size | int | 20 | 每页数量（最大 100） |

**排序参数**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| sort_by | string | created_at | 排序字段 |
| sort_order | string | desc | 排序方向：asc / desc |

**筛选参数**：各接口单独定义，通过 Query String 传递。

---

## 2. 认证相关接口

### 2.1 邮箱注册

- 路径：`POST /api/v1/auth/register`
- 描述：用户通过邮箱注册账号
- 鉴权：无需鉴权
- 请求体：

```json
{
  "email": "string, 必填, 邮箱格式",
  "password": "string, 必填, 8-32位",
  "nickname": "string, 必填, 2-50位",
  "verification_code": "string, 必填, 6位数字验证码"
}
```

- 响应体（201）：

```json
{
  "code": 201,
  "message": "注册成功",
  "data": {
    "user": {
      "id": "uuid",
      "email": "user@example.com",
      "nickname": "张三"
    },
    "access_token": "string, JWT Access Token",
    "refresh_token": "string, JWT Refresh Token",
    "token_type": "bearer",
    "expires_in": 900
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40001 | 邮箱、密码、昵称或验证码缺失 |
| 40002 | 邮箱格式错误或密码长度不符 |
| 40902 | 邮箱已被注册 |
| 40003 | 验证码错误或已过期 |

- 限流：5 次/分钟/IP

### 2.2 发送注册验证码

- 路径：`POST /api/v1/auth/send-verification`
- 描述：发送邮箱验证码（注册用）
- 鉴权：无需鉴权
- 请求体：

```json
{
  "email": "string, 必填, 邮箱格式",
  "purpose": "string, 必填, 枚举: register | reset_password"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "验证码已发送",
  "data": null
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40001 | 邮箱缺失 |
| 40002 | 邮箱格式错误 |
| 40902 | purpose=register 时邮箱已注册 |
| 42901 | 发送过于频繁（60 秒内重复发送） |

- 限流：1 次/60秒/邮箱，10 次/小时/IP

### 2.3 邮箱登录

- 路径：`POST /api/v1/auth/login`
- 描述：用户通过邮箱和密码登录
- 鉴权：无需鉴权
- 请求体：

```json
{
  "email": "string, 必填",
  "password": "string, 必填"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "登录成功",
  "data": {
    "user": {
      "id": "uuid",
      "email": "user@example.com",
      "nickname": "张三",
      "avatar_url": "string | null",
      "user_type": "personal"
    },
    "access_token": "string",
    "refresh_token": "string",
    "token_type": "bearer",
    "expires_in": 900
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40001 | 邮箱或密码缺失 |
| 40103 | 邮箱或密码错误 |
| 40003 | 账号已被禁用 |

- 限流：10 次/分钟/IP

### 2.4 微信登录

- 路径：`POST /api/v1/auth/wechat/login`
- 描述：微信小程序登录，通过 code 换取用户信息
- 鉴权：无需鉴权
- 请求体：

```json
{
  "code": "string, 必填, wx.login() 获取的 code",
  "nickname": "string, 可选, 用户昵称",
  "avatar_url": "string, 可选, 用户头像 URL"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "登录成功",
  "data": {
    "user": {
      "id": "uuid",
      "email": "string | null",
      "nickname": "微信用户",
      "avatar_url": "string | null",
      "user_type": "personal",
      "is_new": true
    },
    "access_token": "string",
    "refresh_token": "string",
    "token_type": "bearer",
    "expires_in": 900
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40001 | code 缺失 |
| 40003 | 微信 code 无效或已过期 |

- 限流：10 次/分钟/IP

### 2.5 刷新 Token

- 路径：`POST /api/v1/auth/refresh`
- 描述：使用 Refresh Token 获取新的 Access Token
- 鉴权：无需 Access Token
- 请求体：

```json
{
  "refresh_token": "string, 必填"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "access_token": "string, 新的 Access Token",
    "refresh_token": "string, 新的 Refresh Token",
    "token_type": "bearer",
    "expires_in": 900
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40103 | Refresh Token 无效或已过期 |

### 2.6 密码重置

- 路径：`POST /api/v1/auth/password/reset`
- 描述：通过邮箱验证码重置密码
- 鉴权：无需鉴权
- 请求体：

```json
{
  "email": "string, 必填",
  "verification_code": "string, 必填, 6位数字",
  "new_password": "string, 必填, 8-32位"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "密码重置成功",
  "data": null
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40001 | 必填字段缺失 |
| 40002 | 密码长度不符 |
| 40003 | 验证码错误或已过期 |
| 40401 | 邮箱未注册 |

### 2.7 修改密码

- 路径：`PUT /api/v1/auth/password/change`
- 描述：已登录用户修改密码
- 鉴权：需要 Access Token
- 请求头：`Authorization: Bearer <token>`
- 请求体：

```json
{
  "old_password": "string, 必填",
  "new_password": "string, 必填, 8-32位"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "密码修改成功",
  "data": null
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40001 | 必填字段缺失 |
| 40002 | 新密码长度不符 |
| 40103 | 旧密码错误 |

---

## 3. 用户管理接口

### 3.1 获取当前用户信息

- 路径：`GET /api/v1/users/me`
- 描述：获取当前登录用户信息
- 鉴权：需要 Access Token
- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": "uuid",
    "email": "user@example.com",
    "nickname": "张三",
    "avatar_url": "string | null",
    "user_type": "personal",
    "status": "active",
    "created_at": "2026-04-03T10:00:00Z"
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40102 | Token 过期 |

### 3.2 更新用户信息

- 路径：`PUT /api/v1/users/me`
- 描述：更新当前用户的昵称和头像
- 鉴权：需要 Access Token
- 请求体：

```json
{
  "nickname": "string, 可选, 2-50位",
  "avatar_url": "string, 可选, URL格式"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "更新成功",
  "data": {
    "id": "uuid",
    "email": "user@example.com",
    "nickname": "新昵称",
    "avatar_url": "https://...",
    "user_type": "personal",
    "status": "active",
    "created_at": "2026-04-03T10:00:00Z"
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40002 | 昵称长度不符或 URL 格式错误 |

---

## 4. 问卷管理接口

### 4.1 创建问卷

- 路径：`POST /api/v1/surveys`
- 描述：创建一份新问卷（空白问卷）
- 鉴权：需要 Access Token
- 请求体：

```json
{
  "title": "string, 必填, 1-200位",
  "description": "string, 可选, 问卷描述"
}
```

- 响应体（201）：

```json
{
  "code": 201,
  "message": "创建成功",
  "data": {
    "id": "uuid",
    "title": "我的问卷",
    "description": "",
    "status": "draft",
    "settings": {},
    "questions": [],
    "response_count": 0,
    "created_at": "2026-04-03T10:00:00Z",
    "updated_at": "2026-04-03T10:00:00Z"
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40001 | 标题缺失 |

### 4.2 获取问卷列表

- 路径：`GET /api/v1/surveys`
- 描述：获取当前用户的问卷列表，支持分页、筛选、排序
- 鉴权：需要 Access Token
- 请求参数（Query String）：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页数量（最大 100） |
| status | string | 否 | 全部 | 筛选状态：draft / collecting / closed |
| keyword | string | 否 | 无 | 按标题关键词搜索 |
| sort_by | string | 否 | updated_at | 排序字段：created_at / updated_at / response_count |
| sort_order | string | 否 | desc | 排序方向：asc / desc |

- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "uuid",
        "title": "客户满意度调查",
        "status": "collecting",
        "response_count": 42,
        "question_count": 10,
        "published_at": "2026-04-01T08:00:00Z",
        "expired_at": null,
        "created_at": "2026-03-30T10:00:00Z",
        "updated_at": "2026-04-01T08:00:00Z"
      }
    ],
    "total": 50,
    "page": 1,
    "page_size": 20,
    "total_pages": 3
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |

### 4.3 获取问卷详情

- 路径：`GET /api/v1/surveys/{survey_id}`
- 描述：获取问卷完整信息（含题目列表），仅创建者可访问
- 鉴权：需要 Access Token，且为问卷创建者
- 路径参数：

| 参数 | 类型 | 说明 |
|------|------|------|
| survey_id | uuid | 问卷 ID |

- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": "uuid",
    "title": "客户满意度调查",
    "description": "请花几分钟完成此调查",
    "status": "collecting",
    "share_code": "Ab3xK9",
    "password": null,
    "settings": {
      "theme_color": "#2563EB",
      "brand_logo_url": null,
      "thank_you_message": "感谢您的参与！",
      "thank_you_redirect_url": null
    },
    "response_limit": null,
    "expired_at": null,
    "response_count": 42,
    "published_at": "2026-04-01T08:00:00Z",
    "questions": [
      {
        "id": "uuid",
        "sort_order": 1,
        "question_type": "radio",
        "title": "您的整体满意度如何？",
        "options": [
          { "id": "opt_1", "content": "非常满意" },
          { "id": "opt_2", "content": "满意" },
          { "id": "opt_3", "content": "一般" },
          { "id": "opt_4", "content": "不满意" },
          { "id": "opt_5", "content": "非常不满意" }
        ],
        "required": true,
        "settings": {}
      }
    ],
    "created_at": "2026-03-30T10:00:00Z",
    "updated_at": "2026-04-01T08:00:00Z"
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40401 | 问卷不存在 |
| 40301 | 无权访问他人问卷 |

### 4.4 更新问卷

- 路径：`PUT /api/v1/surveys/{survey_id}`
- 描述：更新问卷基本信息和题目（全量更新题目列表）
- 鉴权：需要 Access Token，且为问卷创建者
- 路径参数：

| 参数 | 类型 | 说明 |
|------|------|------|
| survey_id | uuid | 问卷 ID |

- 请求体：

```json
{
  "title": "string, 可选, 1-200位",
  "description": "string, 可选",
  "settings": {
    "theme_color": "string, 可选, Hex色值",
    "brand_logo_url": "string, 可选",
    "thank_you_message": "string, 可选",
    "thank_you_redirect_url": "string, 可选"
  },
  "password": "string, 可选, null 表示取消密码保护",
  "response_limit": "int, 可选, null 表示不限制",
  "expired_at": "string, 可选, ISO 8601 时间格式, null 表示不限制",
  "questions": [
    {
      "id": "uuid, 可选, 已有题目传入 id, 新题目不传 id",
      "sort_order": 1,
      "question_type": "radio",
      "title": "您的整体满意度如何？",
      "options": [
        { "id": "opt_1", "content": "非常满意" },
        { "id": "opt_2", "content": "满意" }
      ],
      "required": true,
      "settings": {}
    }
  ]
}
```

- 响应体（200）：同 4.3 问卷详情结构

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权操作 |
| 40401 | 问卷不存在 |
| 40003 | 问卷状态为 collecting 或 closed 时不允许编辑题目 |
| 40001 | 标题为空 |

### 4.5 删除问卷

- 路径：`DELETE /api/v1/surveys/{survey_id}`
- 描述：删除问卷及其所有题目和答卷数据
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（204）：无响应体

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权操作 |
| 40401 | 问卷不存在 |
| 40003 | 收集中的问卷不允许直接删除，需先停止收集 |

### 4.6 发布问卷

- 路径：`POST /api/v1/surveys/{survey_id}/publish`
- 描述：将草稿问卷发布，生成分享链接和二维码
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（200）：

```json
{
  "code": 200,
  "message": "发布成功",
  "data": {
    "id": "uuid",
    "status": "collecting",
    "share_code": "Ab3xK9",
    "share_url": "https://s.example.com/f/Ab3xK9",
    "qr_code_url": "https://api.example.com/api/v1/surveys/uuid/qr-code",
    "published_at": "2026-04-03T10:00:00Z"
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权操作 |
| 40401 | 问卷不存在 |
| 40003 | 标题为空或无题目 |

### 4.7 停止收集

- 路径：`POST /api/v1/surveys/{survey_id}/close`
- 描述：停止问卷收集
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（200）：

```json
{
  "code": 200,
  "message": "已停止收集",
  "data": {
    "id": "uuid",
    "status": "closed"
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权操作 |
| 40401 | 问卷不存在 |
| 40003 | 问卷不处于 collecting 状态 |

### 4.8 复制问卷

- 路径：`POST /api/v1/surveys/{survey_id}/duplicate`
- 描述：复制一份问卷（草稿状态，不含答卷数据）
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（201）：同创建问卷响应结构，状态为 draft

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权操作 |
| 40401 | 原问卷不存在 |

### 4.9 获取发布信息

- 路径：`GET /api/v1/surveys/{survey_id}/publish-info`
- 描述：获取已发布问卷的分享链接和二维码
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "share_code": "Ab3xK9",
    "share_url": "https://s.example.com/f/Ab3xK9",
    "qr_code_url": "https://api.example.com/api/v1/surveys/uuid/qr-code",
    "miniapp_qr_code_url": "https://api.example.com/api/v1/surveys/uuid/miniapp-qr-code"
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权操作 |
| 40401 | 问卷不存在 |
| 40003 | 问卷尚未发布 |

---

## 5. 公开接口（问卷填写）

> 以下接口无需登录，面向填写者。

### 5.1 获取问卷填写信息

- 路径：`GET /api/v1/public/surveys/{share_code}`
- 描述：填写者通过分享码获取问卷详情（含题目，不含统计）
- 鉴权：无需鉴权
- 路径参数：

| 参数 | 类型 | 说明 |
|------|------|------|
| share_code | string | 6 位分享码 |

- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "title": "客户满意度调查",
    "description": "请花几分钟完成此调查",
    "status": "collecting",
    "has_password": false,
    "brand_logo_url": null,
    "theme_color": "#2563EB",
    "questions": [
      {
        "id": "uuid",
        "sort_order": 1,
        "question_type": "radio",
        "title": "您的整体满意度如何？",
        "options": [
          { "id": "opt_1", "content": "非常满意" },
          { "id": "opt_2", "content": "满意" },
          { "id": "opt_3", "content": "一般" },
          { "id": "opt_4", "content": "不满意" },
          { "id": "opt_5", "content": "非常不满意" }
        ],
        "required": true,
        "settings": {}
      }
    ]
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40401 | 问卷不存在或已删除 |
| 40003 | 问卷已结束（status=closed 或已过期或达到上限） |

- 限流：60 次/分钟/IP

### 5.2 问卷密码校验

- 路径：`POST /api/v1/public/surveys/{share_code}/verify`
- 描述：校验密码保护问卷的访问密码
- 鉴权：无需鉴权
- 请求体：

```json
{
  "password": "string, 必填"
}
```

- 响应体（200）：

```json
{
  "code": 200,
  "message": "验证通过",
  "data": {
    "verified": true,
    "survey": {  }
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40001 | 密码缺失 |
| 40103 | 密码错误 |

### 5.3 提交问卷

- 路径：`POST /api/v1/public/surveys/{share_code}/submit`
- 描述：填写者提交问卷答案
- 鉴权：无需鉴权
- 请求体：

```json
{
  "answers": [
    {
      "question_id": "uuid",
      "value": "string | array | number, 根据题型不同"
    }
  ],
  "duration_seconds": 120,
  "password": "string, 可选, 密码保护问卷需传入"
}
```

**各题型 value 格式**：

| 题型 | value 格式 | 示例 |
|------|-----------|------|
| radio | string（选项 ID） | `"opt_1"` |
| checkbox | string[]（选项 ID 数组） | `["opt_1", "opt_3"]` |
| text | string（文本内容） | `"很好的一次体验"` |
| rating | number（评分值） | `4` |
| select | string（选项 ID） | `"opt_2"` |

- 响应体（200）：

```json
{
  "code": 200,
  "message": "提交成功",
  "data": {
    "thank_you_message": "感谢您的参与！",
    "redirect_url": null
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40001 | answers 缺失 |
| 40002 | answer 格式错误（题型不匹配） |
| 40003 | 必填题未作答 / 问卷已结束 / 已达到回收上限 |
| 40901 | 重复提交（同一设备/IP 已提交过） |
| 40103 | 密码错误 |

- 限流：10 次/分钟/IP

---

## 6. 数据统计接口

### 6.1 统计概览

- 路径：`GET /api/v1/surveys/{survey_id}/stats/overview`
- 描述：获取问卷回收数据概览
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "total_responses": 42,
    "completion_rate": 0.85,
    "avg_duration_seconds": 180,
    "today_responses": 5,
    "week_responses": 18,
    "daily_trend": [
      { "date": "2026-04-01", "count": 10 },
      { "date": "2026-04-02", "count": 15 },
      { "date": "2026-04-03", "count": 5 }
    ]
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权访问 |
| 40401 | 问卷不存在 |

### 6.2 题目维度统计

- 路径：`GET /api/v1/surveys/{survey_id}/stats/questions`
- 描述：获取每个题目的统计数据
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "questions": [
      {
        "question_id": "uuid",
        "title": "您的整体满意度如何？",
        "question_type": "radio",
        "response_count": 42,
        "stats": {
          "option_counts": [
            { "option_id": "opt_1", "content": "非常满意", "count": 15, "percentage": 0.357 },
            { "option_id": "opt_2", "content": "满意", "count": 12, "percentage": 0.286 },
            { "option_id": "opt_3", "content": "一般", "count": 10, "percentage": 0.238 },
            { "option_id": "opt_4", "content": "不满意", "count": 3, "percentage": 0.071 },
            { "option_id": "opt_5", "content": "非常不满意", "count": 2, "percentage": 0.048 }
          ]
        }
      },
      {
        "question_id": "uuid",
        "title": "请给我们的服务打分",
        "question_type": "rating",
        "response_count": 40,
        "stats": {
          "avg_score": 4.2,
          "score_distribution": [
            { "score": 1, "count": 1 },
            { "score": 2, "count": 2 },
            { "score": 3, "count": 5 },
            { "score": 4, "count": 15 },
            { "score": 5, "count": 17 }
          ]
        }
      },
      {
        "question_id": "uuid",
        "title": "您有什么建议？",
        "question_type": "text",
        "response_count": 35,
        "stats": {
          "recent_answers": [
            "希望能增加更多功能",
            "界面很友好",
            "加载速度可以更快"
          ]
        }
      }
    ]
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权访问 |
| 40401 | 问卷不存在 |

### 6.3 答卷明细列表

- 路径：`GET /api/v1/surveys/{survey_id}/responses`
- 描述：获取答卷提交记录列表
- 鉴权：需要 Access Token，且为问卷创建者
- 请求参数（Query String）：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页数量 |
| start_date | string | 否 | 无 | 起始日期 ISO 8601 |
| end_date | string | 否 | 无 | 截止日期 ISO 8601 |

- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "uuid",
        "ip_address": "192.168.1.***",
        "duration_seconds": 180,
        "submitted_at": "2026-04-03T10:30:00Z",
        "answers_preview": {
          "question_id_1": "非常满意",
          "question_id_2": 4
        }
      }
    ],
    "total": 42,
    "page": 1,
    "page_size": 20,
    "total_pages": 3
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权访问 |
| 40401 | 问卷不存在 |

### 6.4 单条答卷详情

- 路径：`GET /api/v1/surveys/{survey_id}/responses/{response_id}`
- 描述：获取单条答卷的详细答案
- 鉴权：需要 Access Token，且为问卷创建者
- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": "uuid",
    "survey_id": "uuid",
    "duration_seconds": 180,
    "submitted_at": "2026-04-03T10:30:00Z",
    "answers": [
      {
        "question_id": "uuid",
        "question_title": "您的整体满意度如何？",
        "question_type": "radio",
        "value": "opt_1",
        "value_display": "非常满意"
      },
      {
        "question_id": "uuid",
        "question_title": "请给我们的服务打分",
        "question_type": "rating",
        "value": 4,
        "value_display": "4分"
      },
      {
        "question_id": "uuid",
        "question_title": "您有什么建议？",
        "question_type": "text",
        "value": "希望能增加更多功能"
      }
    ]
  }
}
```

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权访问 |
| 40401 | 问卷或答卷不存在 |

### 6.5 导出数据

- 路径：`GET /api/v1/surveys/{survey_id}/export`
- 描述：导出问卷答卷数据为 Excel 或 CSV
- 鉴权：需要 Access Token，且为问卷创建者
- 请求参数（Query String）：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| format | string | 否 | xlsx | 导出格式：xlsx / csv |
| start_date | string | 否 | 无 | 起始日期 |
| end_date | string | 否 | 无 | 截止日期 |

- 响应体（200）：文件流

| 响应头 | 值 |
|--------|-----|
| Content-Type | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`（xlsx）或 `text/csv` |
| Content-Disposition | `attachment; filename="survey_{share_code}_responses.xlsx"` |

- 错误码：

| 错误码 | 含义 |
|--------|------|
| 40101 | 未登录 |
| 40301 | 无权访问 |
| 40401 | 问卷不存在 |
| 40003 | 暂无数据可导出 |

- 限流：5 次/分钟/用户

---

## 7. 模板接口（MVP 预留）

### 7.1 获取模板列表

- 路径：`GET /api/v1/templates`
- 描述：获取问卷模板列表
- 鉴权：需要 Access Token
- 请求参数（Query String）：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页数量 |
| category | string | 否 | 全部 | 分类筛选 |
| keyword | string | 否 | 无 | 关键词搜索 |

- 响应体（200）：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "uuid",
        "title": "客户满意度调查模板",
        "description": "适用于产品/服务满意度调查",
        "category": "满意度调查",
        "cover_url": "string | null",
        "use_count": 128,
        "question_count": 10
      }
    ],
    "total": 20,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  }
}
```

### 7.2 获取模板详情

- 路径：`GET /api/v1/templates/{template_id}`
- 描述：获取模板详情（含题目结构）
- 鉴权：需要 Access Token
- 响应体（200）：包含完整的 questions 结构

### 7.3 从模板创建问卷

- 路径：`POST /api/v1/surveys/from-template/{template_id}`
- 描述：使用模板创建一份新问卷
- 鉴权：需要 Access Token
- 请求体：

```json
{
  "title": "string, 可选, 默认使用模板标题"
}
```

- 响应体（201）：同创建问卷响应结构

---

## 8. 接口汇总

### 8.1 需鉴权接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/surveys | 创建问卷 |
| GET | /api/v1/surveys | 问卷列表 |
| GET | /api/v1/surveys/{id} | 问卷详情 |
| PUT | /api/v1/surveys/{id} | 更新问卷 |
| DELETE | /api/v1/surveys/{id} | 删除问卷 |
| POST | /api/v1/surveys/{id}/publish | 发布问卷 |
| POST | /api/v1/surveys/{id}/close | 停止收集 |
| POST | /api/v1/surveys/{id}/duplicate | 复制问卷 |
| GET | /api/v1/surveys/{id}/publish-info | 发布信息 |
| GET | /api/v1/surveys/{id}/stats/overview | 统计概览 |
| GET | /api/v1/surveys/{id}/stats/questions | 题目统计 |
| GET | /api/v1/surveys/{id}/responses | 答卷列表 |
| GET | /api/v1/surveys/{id}/responses/{rid} | 答卷详情 |
| GET | /api/v1/surveys/{id}/export | 导出数据 |
| GET | /api/v1/users/me | 用户信息 |
| PUT | /api/v1/users/me | 更新用户信息 |
| PUT | /api/v1/auth/password/change | 修改密码 |
| GET | /api/v1/templates | 模板列表 |
| GET | /api/v1/templates/{id} | 模板详情 |
| POST | /api/v1/surveys/from-template/{id} | 从模板创建 |

### 8.2 公开接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/public/surveys/{share_code} | 问卷填写页 |
| POST | /api/v1/public/surveys/{share_code}/verify | 密码校验 |
| POST | /api/v1/public/surveys/{share_code}/submit | 提交问卷 |

### 8.3 认证接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/auth/register | 邮箱注册 |
| POST | /api/v1/auth/send-verification | 发送验证码 |
| POST | /api/v1/auth/login | 邮箱登录 |
| POST | /api/v1/auth/wechat/login | 微信登录 |
| POST | /api/v1/auth/refresh | 刷新 Token |
| POST | /api/v1/auth/password/reset | 密码重置 |

---

## 9. 安全策略

### 9.1 API 限流策略

| 接口类别 | 限流规则 | 说明 |
|---------|---------|------|
| 认证接口 | 10 次/分钟/IP | 防暴力破解 |
| 发送验证码 | 1 次/60秒/邮箱, 10 次/小时/IP | 防短信/邮件轰炸 |
| 问卷提交 | 10 次/分钟/IP | 防恶意刷提交 |
| 公开查询 | 60 次/分钟/IP | 防爬虫 |
| 数据导出 | 5 次/分钟/用户 | 防大量导出压垮服务器 |
| 通用接口 | 60 次/分钟/用户 | 默认限流 |

### 9.2 数据安全

- 所有 API 通信强制 HTTPS
- 用户密码 bcrypt 加盐哈希存储
- JWT Token 签名使用 HS256 + 服务端密钥
- 答卷明细中 IP 地址脱敏显示（`192.168.1.***`）
- 日志中不记录密码、Token 等敏感字段
- 用户只能访问/操作自己创建的问卷资源

### 9.3 防护措施

| 攻击类型 | 防护方案 |
|---------|---------|
| SQL 注入 | SQLAlchemy ORM 参数化查询 |
| XSS | 响应数据不包含 HTML；前端使用框架默认转义 |
| CSRF | API 使用 Bearer Token，不使用 Cookie 认证 |
| 暴力破解 | 登录接口限流 + 连续失败锁定（5 次失败锁定 15 分钟） |
| 恶意提交 | IP + UA 指纹去重 + 限流 |
| 越权访问 | 每个接口校验资源归属（survey.user_id == current_user.id） |
