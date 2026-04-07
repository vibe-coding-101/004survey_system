---
name: Survey System Backend
description: 问卷调查系统后端实现记录，包含技术栈、架构决策和安全措施
type: project
---

后端基于 FastAPI + SQLAlchemy 2.0 async + PostgreSQL + Redis 实现。

**技术决策**：
- JWT 双 Token（access 15min + refresh 7天）
- bcrypt 密码哈希（cost=12）
- Redis 滑动窗口限流
- SQLAlchemy ORM 参数化查询防注入
- Pydantic 严格输入校验
- 全局异常处理禁止泄露堆栈

**目录结构**：`src/backend/app/` 下按 models/schemas/services/routers/core 分层

**Why:** 遵循架构师的 architecture.md 和 api-spec.md 设计，安全工程师的 P0 要求全部在首次开发中落实。

**How to apply:** 后续 bug 修复或功能迭代时，参考 backend-notes.md 中的接口清单和变更记录。
