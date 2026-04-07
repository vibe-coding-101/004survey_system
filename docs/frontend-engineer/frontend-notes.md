# 问卷调查系统 - 前端开发说明

**版本**：0.1.0
**日期**：2026-04-03
**作者**：小虾米（前端工程师）
**状态**：初版

---

## 1. 项目概述

问卷调查系统前端包含两个端：

| 端 | 技术栈 | 目录 |
|---|--------|------|
| 网页端（Web） | Vue 3 + Vite + TypeScript + Tailwind CSS + Pinia + Vue Router | `src/frontend/web/` |
| 小程序端（WeApp） | Taro 3 + Vue 3 + TypeScript + NutUI | `src/frontend/miniapp/` |

---

## 2. 环境要求

| 依赖 | 版本要求 |
|------|---------|
| Node.js | >= 18.0.0 |
| npm | >= 9.0.0 |

---

## 3. 网页端（Web）

### 3.1 本地启动

```bash
# 进入网页端目录
cd src/frontend/web

# 安装依赖
npm install

# 配置环境变量
cp .env.example .env
# 编辑 .env，确认 VITE_API_BASE_URL 指向后端地址

# 启动开发服务器
npm run dev
# 访问 http://localhost:3000

# 构建生产包
npm run build
```

### 3.2 目录说明

```
src/frontend/web/
├── index.html                 # HTML 入口
├── package.json               # 依赖与脚本
├── vite.config.ts             # Vite 配置（代理、别名）
├── tsconfig.json              # TypeScript 配置
├── tailwind.config.js         # Tailwind CSS 设计系统配置
├── postcss.config.js          # PostCSS 配置
├── .env.example               # 环境变量模板
└── src/
    ├── main.ts                # 应用入口
    ├── App.vue                # 根组件
    ├── env.d.ts               # 环境变量类型声明
    ├── router/index.ts        # Vue Router 路由配置 + 导航守卫
    ├── stores/
    │   ├── user.ts            # 用户状态（登录/注册/Token 管理）
    │   └── survey.ts          # 问卷状态（列表/详情/CRUD 操作）
    ├── api/
    │   ├── request.ts         # Axios 封装（Token 自动注入、刷新、错误处理、Toast）
    │   ├── auth.ts            # 认证 API（登录/注册/验证码/密码）
    │   ├── survey.ts          # 问卷 API（CRUD/发布/填写/提交）
    │   └── statistics.ts      # 统计 API（概览/题目统计/答卷明细/导出）
    ├── components/
    │   ├── Navbar.vue         # 导航栏（含顶部栏 + 布局容器）
    │   ├── Sidebar.vue        # 侧边栏导航
    │   ├── QuestionEditor.vue # 题目编辑组件（编辑器用）
    │   └── QuestionRenderer.vue # 题目渲染组件（填写页用，5 种题型）
    ├── views/
    │   ├── Login.vue          # 登录/注册页
    │   ├── Dashboard.vue      # 工作台（问卷列表/管理）
    │   ├── SurveyEditor.vue   # 问卷编辑器（三栏布局）
    │   ├── SurveyFill.vue     # 问卷填写页（公开，无需登录）
    │   └── DataAnalysis.vue   # 数据分析页
    └── styles/
        └── index.css          # 全局样式 + Tailwind + 动画 + 设计系统
```

### 3.3 环境变量说明

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `VITE_API_BASE_URL` | 后端 API 地址 | `http://localhost:8000/api/v1` |

### 3.4 路由说明

| 路由 | 页面 | 需登录 |
|------|------|--------|
| `/login` | 登录/注册页 | 否 |
| `/` | 工作台 | 是 |
| `/survey/create` | 创建问卷 | 是 |
| `/survey/:id/edit` | 编辑问卷 | 是 |
| `/survey/:id/analysis` | 数据分析 | 是 |
| `/fill/:shareCode` | 填写问卷 | 否 |

### 3.5 已实现页面清单

| 页面 | 路由 | 状态 |
|------|------|------|
| 登录/注册 | `/login` | 已完成 |
| 工作台 | `/` | 已完成 |
| 问卷编辑器 | `/survey/create`, `/survey/:id/edit` | 已完成 |
| 问卷填写 | `/fill/:shareCode` | 已完成 |
| 数据分析 | `/survey/:id/analysis` | 已完成 |

### 3.6 API 层设计

- **request.ts**：Axios 实例封装
  - 请求拦截器：自动注入 Bearer Token
  - 响应拦截器：统一错误处理 + 401 自动刷新 Token（含请求队列管理）
  - 全局 Toast 提示函数
- **auth.ts**：7 个认证接口（登录/注册/验证码/微信登录/Token 刷新/密码重置/修改密码）
- **survey.ts**：12 个问卷接口（CRUD/发布/停止/复制/发布信息/公开接口/提交）
- **statistics.ts**：5 个统计接口（概览/题目统计/答卷列表/答卷详情/导出）

### 3.7 设计系统

通过 `tailwind.config.js` 实现：
- **色彩**：primary/secondary/gray/success/warning/error/info 完整色阶
- **字体**：Plus Jakarta Sans + system-ui fallback
- **间距**：4px 基准单位（space-1 ~ space-16）
- **圆角**：sm(4px)/md(8px)/lg(12px)/xl(16px)/full(9999px)
- **阴影**：sm/md/lg/xl 四级
- **渐变**：bg-gradient-primary/bg-gradient-header/bg-gradient-accent/bg-gradient-progress
- **动画**：fade-in/slide-up/slide-down/scale-in/skeleton

---

## 4. 小程序端（WeApp）

### 4.1 本地启动

```bash
# 进入小程序端目录
cd src/frontend/miniapp

# 安装依赖
npm install

# 配置环境变量
cp .env.example .env

# 编译微信小程序
npm run dev:weapp
# 使用微信开发者工具打开 dist 目录预览

# 构建生产包
npm run build:weapp
```

### 4.2 目录说明

```
src/frontend/miniapp/
├── package.json               # 依赖与脚本
├── config/
│   ├── index.ts               # Taro 配置
│   └── dev.ts                 # 开发环境配置
├── .env.example               # 环境变量模板
└── src/
    ├── app.ts                 # 应用入口
    ├── app.config.ts          # 小程序页面与 TabBar 配置
    ├── app.scss               # 全局样式
    ├── api/
    │   ├── request.ts         # Taro.request 封装（Token 管理）
    │   └── survey.ts          # 问卷 API（获取/校验/提交/微信登录）
    └── pages/
        ├── index/index.vue    # 首页（问卷码输入 + 最近填写）
        ├── fill/index.vue     # 问卷填写页（5 种题型渲染）
        └── result/index.vue   # 提交成功页
```

### 4.3 环境变量说明

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `TARO_APP_API_BASE_URL` | 后端 API 地址 | `http://localhost:8000/api/v1` |

---

## 5. 核心功能说明

### 5.1 Token 自动刷新机制

网页端 `request.ts` 中实现了完整的 JWT Token 自动刷新流程：
1. 请求拦截器自动注入 `Authorization: Bearer <access_token>`
2. 响应拦截器捕获 401 错误
3. 使用 refresh_token 调用 `/auth/refresh` 获取新 Token
4. 刷新期间其他请求进入等待队列，刷新成功后统一重发
5. 刷新失败则清除认证信息并跳转登录页

### 5.2 问卷编辑器

- 三栏布局：题型面板（240px）+ 编辑区（弹性宽度）+ 属性面板（300px）
- 支持 5 种题型：单选/多选/填空/评分/下拉选择
- 支持题目添加/删除/属性编辑
- 30 秒自动保存
- 预览功能（弹窗展示）
- 发布功能（生成分享链接 + 二维码）
- 响应式适配（移动端题型选择折叠到底部）

### 5.3 问卷填写页

- 公开页面，无需登录
- 支持密码保护问卷
- 分页展示（每页 5 题）
- 进度条实时更新
- 必填题校验 + 错误高亮
- 提交成功显示感谢页
- 异常状态处理：已结束/已填写/密码错误/提交失败

### 5.4 题目渲染（QuestionRenderer）

支持 5 种题型的统一渲染：
| 题型 | 渲染方式 | 数据格式 |
|------|---------|---------|
| 单选（radio） | Radio 按钮组 + 选中高亮 | string（选项 ID） |
| 多选（checkbox） | Checkbox 按钮组 | string[]（选项 ID 数组） |
| 填空（text） | Textarea | string（文本内容） |
| 评分（rating） | 星级组件（1-5 星） | number（评分值） |
| 下拉选择（select） | Select 下拉框 | string（选项 ID） |

---

## 6. 变更记录

- [2026-04-03] [新增] 初版前端代码，包含网页端（Vue 3）和小程序端（Taro 3）
