# 时效管家 - 服务器部署指南

## 环境要求

| 组件 | 版本 |
|------|------|
| 操作系统 | Linux (openEuler 22.03 SP1) |
| Python | 3.11.9 |
| Node.js + npm | npm 10.8.2 |
| MySQL | 5.7+ / 8.0+ |
| 部署路径 | /home/shixiaoguanli |

## 1. 上传代码到服务器

```bash
# 将整个项目目录上传到服务器
scp -r ./backend ./frontend ./deploy.sh ./shixiaoguanli.service root@YOUR_SERVER_IP:/home/shixiaoguanli/
```

## 2. 准备 MySQL 数据库

```bash
# 登录 MySQL
mysql -u root -p'100Trust!@'

# 创建数据库
CREATE DATABASE IF NOT EXISTS shixiaoguanli CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
exit
```

## 3. 执行部署脚本

```bash
cd /home/shixiaoguanli
chmod +x deploy.sh
./deploy.sh
```

脚本会自动完成：
- 安装 Python 虚拟环境和依赖
- 构建前端（npm install + npm run build）
- 启动后端服务（uvicorn on port 8000）
- 所有数据表自动创建

## 4. 访问系统

```
http://YOUR_SERVER_IP:8000
```

## 5. 设置开机自启（推荐）

使用 systemd 管理服务：

```bash
# 复制服务文件
cp /home/shixiaoguanli/shixiaoguanli.service /etc/systemd/system/

# 重载 systemd
systemctl daemon-reload

# 启用开机自启
systemctl enable shixiaoguanli

# 启动服务
systemctl start shixiaoguanli

# 查看状态
systemctl status shixiaoguanli
```

## 配置说明

### 环境变量 (.env)

配置文件位于 `backend/.env`（首次部署从 `.env.production` 自动复制）：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| DATABASE_URL | MySQL 连接地址 | mysql+aiomysql://root:***@localhost:3306/shixiaoguanli |
| JWT_SECRET | JWT 签名密钥 | 已预设 |
| UPLOAD_DIR | 文件上传目录 | /home/shixiaoguanli/uploads |
| CORS_ORIGINS | 跨域白名单 | ["*"] |

### 常用管理命令

```bash
# 查看服务状态
systemctl status shixiaoguanli

# 重启服务
systemctl restart shixiaoguanli

# 查看日志
tail -f /home/shixiaoguanli/server.log

# 停止服务
systemctl stop shixiaoguanli
```

### 使用 Nginx 反向代理（可选）

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```
