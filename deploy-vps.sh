#!/bin/bash
# VPS 一键部署脚本
# 在 阿里云/腾讯云 Ubuntu 22.04+ 上执行
#
# 使用方法：
#   1. 把整个项目 scp 到服务器
#   2. ssh 登录服务器后运行: bash deploy-vps.sh

set -e

PROJECT_DIR="$HOME/ai-news"
NGINX_CONF="/etc/nginx/sites-available/ai-news"

echo "=== 1. 安装依赖 ==="
sudo apt update
sudo apt install -y python3 python3-pip nginx
pip3 install -r "$PROJECT_DIR/backend/requirements.txt"

echo "=== 2. 配置 Nginx ==="
sudo tee "$NGINX_CONF" > /dev/null <<'NGINX'
server {
    listen 80;
    server_name _;  # 改成你的域名，如 ai-news.example.com

    root /home/ubuntu/ai-news;
    index index.html;

    # 静态文件缓存
    location ~* \.(html|js|css)$ {
        expires 5m;
    }

    location /data/ {
        expires 10m;
        add_header Cache-Control "public, no-transform";
    }

    # 禁止访问敏感文件
    location ~* \.(db|py|sh|plist)$ {
        deny all;
    }
}
NGINX

sudo ln -sf "$NGINX_CONF" /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

echo "=== 3. 设置定时任务（每天 8:00 抓取）==="
(crontab -l 2>/dev/null; echo "0 8 * * * cd $PROJECT_DIR && /usr/bin/python3 -u backend/main.py >> data/digest-cron.log 2>&1") | crontab -

echo "=== 4. 立即运行一次 ==="
cd "$PROJECT_DIR"
python3 -u backend/main.py

echo ""
echo "部署完成！"
echo "访问 http://<服务器IP> 查看"
echo "如需绑定域名，修改 /etc/nginx/sites-available/ai-news 中的 server_name"
