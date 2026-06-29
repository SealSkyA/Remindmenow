#!/bin/bash
set -e

SERVICE_NAME="shixiaoguanjia"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
DEPLOY_DIR="/home/shixiaoguanli/workspace"

echo "=== 时效管家 systemd 服务安装 ==="

# 复制 service 文件
cp "$DEPLOY_DIR/shixiaoguanjia.service" "$SERVICE_FILE"
echo "已安装: $SERVICE_FILE"

# 重载 systemd
systemctl daemon-reload

# 启用开机自启
systemctl enable "$SERVICE_NAME"
echo "已启用开机自启"

# 启动服务
systemctl restart "$SERVICE_NAME"
echo "已启动服务"

# 查看状态
sleep 2
echo ""
systemctl status "$SERVICE_NAME" --no-pager

echo ""
echo "=== 常用命令 ==="
echo "查看状态: systemctl status $SERVICE_NAME"
echo "查看日志: journalctl -u $SERVICE_NAME -f"
echo "重启服务: systemctl restart $SERVICE_NAME"
echo "停止服务: systemctl stop $SERVICE_NAME"
