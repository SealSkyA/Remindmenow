#!/bin/bash
set -e

DEPLOY_DIR="/home/shixiaoguanli/workspace"
BACKEND_DIR="$DEPLOY_DIR/backend"
FRONTEND_DIR="$DEPLOY_DIR/frontend"
VENV_DIR="$DEPLOY_DIR/venv"

echo "=== 时效管家 部署脚本 ==="
echo "部署目录: $DEPLOY_DIR"
echo ""

# 检查 MySQL 数据库
echo "[1/6] 检查 MySQL 数据库..."
if ! mysql -u root -p'100Trust!@' -e "CREATE DATABASE IF NOT EXISTS shixiaoguanli CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" 2>/dev/null; then
    echo "提示: 请确保 MySQL 已安装且 root 密码正确"
    echo "手动创建数据库: CREATE DATABASE IF NOT EXISTS shixiaoguanli CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
fi

# 创建目录结构
echo "[2/6] 创建部署目录..."
mkdir -p "$DEPLOY_DIR"
mkdir -p "$DEPLOY_DIR/uploads"

# 安装 Python 虚拟环境
echo "[3/6] 安装 Python 依赖..."
if [ ! -d "$VENV_DIR" ]; then
    python3.11 -m venv "$VENV_DIR"
fi
source "$VENV_DIR/bin/activate"
pip install --upgrade pip -q
pip install -r "$BACKEND_DIR/requirements.txt" -q

# 激活生产环境配置
cp "$BACKEND_DIR/.env.production" "$BACKEND_DIR/.env"
echo "已激活生产环境配置"

# 构建前端
echo "[4/6] 构建前端..."
cd "$FRONTEND_DIR"
npm install --legacy-peer-deps
npm run build

# 启动服务
echo "[5/6] 重启后端服务..."
systemctl restart shixiaoguanjia 2>/dev/null || {
    echo "systemd 服务未安装，使用 nohup 启动..."
    pkill -f "uvicorn src.main:app" 2>/dev/null || true
    sleep 1
    source "$VENV_DIR/bin/activate"
    nohup python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 > "$DEPLOY_DIR/server.log" 2>&1 &
    echo "后端 PID: $!"
}

# 验证服务
echo "[6/6] 验证服务..."
sleep 3
if curl -s http://localhost:8000/api/health | grep -q "ok"; then
    echo ""
    echo "=== 部署成功 ==="
    echo "访问地址: http://$(hostname -I | awk '{print $1}'):8000"
    echo "日志文件: $DEPLOY_DIR/server.log"
else
    echo "服务启动失败，请检查日志: $DEPLOY_DIR/server.log"
fi
