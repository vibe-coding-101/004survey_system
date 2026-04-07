---
name: deploy-infra-v0.1
description: 问卷调查系统 v0.1.0 部署基础设施清单
type: project
---

v0.1.0 部署基础设施已创建完成，包含以下组件：

- 5 个 Docker 服务：nginx(反向代理) + backend(FastAPI:8000) + frontend(Nginx:80) + postgresql:15 + redis:7
- 所有服务在 survey-net bridge 网络中通信
- 健康检查：后端 /health 端点（已添加到 main.py）、pg_isready、redis-cli ping
- CI/CD：GitHub Actions (.github/workflows/ci.yml)，包含 lint + test + build 三个阶段
- SSL 配置已预留（nginx.conf 中注释掉的 HTTPS server block），待申请 Let's Encrypt 证书

**Why:** 部署配置是运维工作流的产出，后续部署操作需引用这些文件路径和配置方式。
**How to apply:** 后续版本升级或环境变更时，更新对应的 Dockerfile / docker-compose.yml / nginx.conf。
