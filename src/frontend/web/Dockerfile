# ============================================
# 问卷调查系统 - 前端 Dockerfile
# 阶段 1：Node 20 构建 Vue 产物
# 阶段 2：Nginx 托管静态文件
# ============================================

# ---- 阶段 1：构建 ----
FROM node:20-alpine AS builder

WORKDIR /app

# 设置 npm 淘宝镜像源
RUN npm config set registry https://registry.npmmirror.com

# 先复制依赖文件，利用 Docker 缓存层
COPY package.json package-lock.json* ./

# 安装依赖
RUN npm ci --prefer-offline

# 复制源代码
COPY . .

# 构建生产产物（输出到 dist/）
RUN npm run build

# ---- 阶段 2：Nginx 运行 ----
FROM nginx:1.25-alpine

LABEL maintainer="devops-engineer"
LABEL description="问卷调查系统 - 前端静态资源服务"

# 删除 Nginx 默认配置
RUN rm /etc/nginx/conf.d/default.conf

# 复制自定义 Nginx 配置
COPY <<'EOF' /etc/nginx/conf.d/default.conf
server {
    listen 80;
    server_name localhost;
    root /usr/share/nginx/html;
    index index.html;

    # SPA 路由回退：所有未匹配的路径返回 index.html
    location / {
        try_files $uri $uri/ /index.html;
    }

    # 静态资源缓存（JS/CSS/图片/字体）
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # 禁止访问隐藏文件
    location ~ /\. {
        deny all;
    }
}
EOF

# 从 builder 阶段复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 暴露端口
EXPOSE 80

# 健康检查：请求根路径
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
