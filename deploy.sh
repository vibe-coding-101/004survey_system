#!/usr/bin/env bash
# ============================================
# 问卷调查系统 - 一键部署脚本
# 用法：./deploy.sh [命令]
#   ./deploy.sh         # 完整部署（构建 + 启动）
#   ./deploy.sh start   # 启动服务
#   ./deploy.sh stop    # 停止服务
#   ./deploy.sh restart # 重启服务
#   ./deploy.sh status  # 查看服务状态
#   ./deploy.sh logs    # 查看日志
#   ./deploy.sh rebuild # 重新构建并部署
#   ./deploy.sh clean   # 清理所有容器和卷（危险）
# ============================================

set -euo pipefail

# ---------- 颜色定义 ----------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# ---------- 工具函数 ----------
info()  { echo -e "${BLUE}[INFO]${NC} $*"; }
ok()    { echo -e "${GREEN}[OK]${NC} $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }

# ---------- 项目目录 ----------
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# ---------- 前置检查 ----------
check_prerequisites() {
    info "检查前置依赖..."

    if ! command -v docker &>/dev/null; then
        error "未安装 docker，请先安装 Docker Engine"
    fi

    if ! docker compose version &>/dev/null; then
        error "未安装 docker compose 插件，请升级 Docker"
    fi

    ok "Docker & Docker Compose 已就绪"
}

# ---------- 环境变量 ----------
setup_env() {
    if [ ! -f .env ]; then
        if [ -f .env.example ]; then
            warn ".env 文件不存在，从 .env.example 复制"
            cp .env.example .env
            warn "请编辑 .env 填入实际配置后重新运行"
            error "中止：请先配置 .env 文件"
        else
            error ".env 和 .env.example 均不存在"
        fi
    fi
    ok ".env 文件已存在"
}

# ---------- 构建并启动 ----------
deploy() {
    info "开始构建并部署服务..."
    docker compose build --parallel
    docker compose up -d
    ok "服务已启动，等待健康检查..."

    # 等待服务就绪
    local retries=30
    while [ $retries -gt 0 ]; do
        if curl -sf http://localhost/health >/dev/null 2>&1; then
            ok "所有服务已就绪！"
            echo ""
            echo "  前端：http://localhost"
            echo "  API：http://localhost/api"
            echo "  文档：http://localhost/docs"
            return 0
        fi
        retries=$((retries - 1))
        sleep 2
    done

    warn "健康检查超时，请手动确认：docker compose ps"
}

# ---------- 启动 ----------
do_start() {
    setup_env
    info "启动服务..."
    docker compose up -d
    ok "服务已启动"
}

# ---------- 停止 ----------
do_stop() {
    info "停止服务..."
    docker compose down
    ok "服务已停止"
}

# ---------- 重启 ----------
do_restart() {
    info "重启服务..."
    docker compose restart
    ok "服务已重启"
}

# ---------- 状态 ----------
do_status() {
    docker compose ps
}

# ---------- 日志 ----------
do_logs() {
    local service="${2:-}"
    if [ -n "$service" ]; then
        docker compose logs -f --tail=100 "$service"
    else
        docker compose logs -f --tail=100
    fi
}

# ---------- 重新构建 ----------
do_rebuild() {
    info "停止旧服务..."
    docker compose down
    deploy
}

# ---------- 清理（危险） ----------
do_clean() {
    warn "即将删除所有容器、镜像和数据卷，此操作不可逆！"
    read -rp "确认清理？输入 YES 继续： " confirm
    if [ "$confirm" != "YES" ]; then
        info "已取消"
        return 0
    fi
    docker compose down -v --rmi local --remove-orphans
    ok "清理完成"
}

# ---------- 主入口 ----------
main() {
    local cmd="${1:-deploy}"

    check_prerequisites

    case "$cmd" in
        deploy)   setup_env && deploy ;;
        start)    do_start ;;
        stop)     do_stop ;;
        restart)  do_restart ;;
        status)   do_status ;;
        logs)     do_logs "$@" ;;
        rebuild)  do_rebuild ;;
        clean)    do_clean ;;
        *)
            echo "用法: $0 {deploy|start|stop|restart|status|logs|rebuild|clean}"
            echo ""
            echo "  deploy   构建并启动（默认）"
            echo "  start    启动已有服务"
            echo "  stop     停止服务"
            echo "  restart  重启服务"
            echo "  status   查看服务状态"
            echo "  logs     查看日志（可选指定服务名）"
            echo "  rebuild  停止 → 重新构建 → 启动"
            echo "  clean    清理容器、镜像和数据卷"
            exit 1
            ;;
    esac
}

main "$@"
