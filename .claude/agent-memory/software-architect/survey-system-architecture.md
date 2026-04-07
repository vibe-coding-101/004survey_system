---
name: Survey System Architecture
description: 问卷调查系统 MVP v0.1.0 架构决策记录
type: project
---

## 技术栈
- 前端 Web: Vue 3 + TypeScript + Vite + Element Plus + ECharts
- 小程序: Taro 3 + Vue 3
- 后端: Python 3.11 + FastAPI + SQLAlchemy 2.0 (async)
- 数据库: PostgreSQL 15 + Redis 7
- 部署: Docker Compose + Nginx 单体部署

## 关键架构决策
- 题目选项用 JSONB 存储，题目用独立表
- 答题数据每条提交一个 RESPONSE 记录，答案存 JSONB
- JWT 双 Token 认证（Access 15min + Refresh 7d）
- 6 位 Base62 短链分享码
- MVP 不引入消息队列，Redis 兼作轻量队列

## 输出产物
- `/docs/software-architect/architecture.md` — 系统架构文档
- `/docs/software-architect/api-spec.md` — API 接口规范

**Why:** 记录架构决策背景，后续后端工程师、安全工程师、运维工程师消费这些文档时需要理解决策理由。

**How to apply:** 当下游角色对技术选型或 API 设计有疑问时，以此为基准解释。v0.2+ 迭代时需回顾这些决策是否仍然适用。
