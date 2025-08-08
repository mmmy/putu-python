# 富途牛牛期权交易系统 - 部署指南

## 系统要求

### 硬件要求
- CPU: 2核心以上
- 内存: 4GB以上
- 存储: 10GB可用空间
- 网络: 稳定的互联网连接

### 软件要求
- 操作系统: Windows 10/11, macOS 10.15+, Ubuntu 18.04+
- Python: 3.8 或更高版本
- 富途OpenD: 最新版本

## 安装步骤

### 1. 环境准备

#### 安装Python
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3 python3-pip python3-venv

# macOS (使用Homebrew)
brew install python3

# Windows
# 从 https://python.org 下载并安装Python 3.8+
```

#### 安装富途OpenD
1. 访问 [富途开放平台](https://openapi.futunn.com/)
2. 下载并安装富途OpenD客户端
3. 注册富途账户并开通API权限

### 2. 项目部署

#### 克隆或下载项目
```bash
# 如果使用Git
git clone <repository-url>
cd futu-options-trading

# 或者直接下载项目文件
```

#### 创建虚拟环境
```bash
python3 -m venv venv

# 激活虚拟环境
# Linux/macOS
source venv/bin/activate

# Windows
venv\Scripts\activate
```

#### 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 配置系统

#### 配置账户信息
```bash
# 复制配置文件模板
cp config/accounts.example.yml config/accounts.yml
cp .env.example .env
```

#### 编辑账户配置
编辑 `config/accounts.yml`:

```yaml
accounts:
  - name: "main_account"
    description: "主交易账户"
    enabled: true
    futu_config:
      # 富途账户ID（在富途牛牛中查看）
      account_id: "your_account_id"
      # 交易环境：SIMULATE（模拟）或 REAL（真实）
      trade_env: "SIMULATE"
      # 交易市场：US（美股）或 HK（港股）
      trade_market: "US"
      # 交易密码MD5值
      trade_pwd_md5: "your_password_md5"
    # 企业微信通知（可选）
    wechat_bot:
      webhook_url: "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=your_key"
      enabled: true
```

#### 获取交易密码MD5
```python
import hashlib
password = "your_trading_password"
md5_hash = hashlib.md5(password.encode()).hexdigest()
print(f"MD5: {md5_hash}")
```

#### 编辑环境变量
编辑 `.env` 文件:

```bash
# 服务器配置
HOST=127.0.0.1
PORT=5000
DEBUG=false

# 富途OpenD配置
FUTU_OPEND_HOST=127.0.0.1
FUTU_OPEND_PORT=11111

# 其他配置...
```

### 4. 启动富途OpenD

#### Windows
1. 启动富途OpenD应用程序
2. 登录富途账户
3. 确保OpenD监听 `127.0.0.1:11111`

#### macOS/Linux
```bash
# 启动OpenD（如果支持命令行）
./FutuOpenD --ip=127.0.0.1 --port=11111
```

### 5. 启动系统

#### 使用启动脚本（推荐）
```bash
python start.py
```

#### 直接启动
```bash
python app.py
```

#### 验证启动
访问 `http://127.0.0.1:5000/health` 检查系统状态。

## 生产环境部署

### 1. 使用Gunicorn（Linux/macOS）

#### 安装Gunicorn
```bash
pip install gunicorn
```

#### 创建Gunicorn配置
创建 `gunicorn.conf.py`:

```python
bind = "127.0.0.1:5000"
workers = 2
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2
max_requests = 1000
max_requests_jitter = 100
preload_app = True
```

#### 启动服务
```bash
gunicorn -c gunicorn.conf.py app:app
```

### 2. 使用Nginx反向代理

#### 安装Nginx
```bash
# Ubuntu/Debian
sudo apt install nginx

# CentOS/RHEL
sudo yum install nginx
```

#### 配置Nginx
创建 `/etc/nginx/sites-available/futu-options`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### 启用配置
```bash
sudo ln -s /etc/nginx/sites-available/futu-options /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 3. 使用Systemd服务（Linux）

#### 创建服务文件
创建 `/etc/systemd/system/futu-options.service`:

```ini
[Unit]
Description=Futu Options Trading System
After=network.target

[Service]
Type=exec
User=your-user
Group=your-group
WorkingDirectory=/path/to/futu-options-trading
Environment=PATH=/path/to/futu-options-trading/venv/bin
ExecStart=/path/to/futu-options-trading/venv/bin/gunicorn -c gunicorn.conf.py app:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### 启动服务
```bash
sudo systemctl daemon-reload
sudo systemctl enable futu-options
sudo systemctl start futu-options
sudo systemctl status futu-options
```

## Docker部署

### 1. 创建Dockerfile

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["python", "app.py"]
```

### 2. 构建镜像
```bash
docker build -t futu-options-trading .
```

### 3. 运行容器
```bash
docker run -d \
  --name futu-options \
  -p 5000:5000 \
  -v $(pwd)/config:/app/config \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  futu-options-trading
```

### 4. 使用Docker Compose

创建 `docker-compose.yml`:

```yaml
version: '3.8'

services:
  futu-options:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./config:/app/config
      - ./data:/app/data
      - ./logs:/app/logs
    environment:
      - HOST=0.0.0.0
      - PORT=5000
    restart: unless-stopped
```

启动服务:
```bash
docker-compose up -d
```

## 监控和维护

### 1. 日志监控

#### 查看实时日志
```bash
tail -f logs/futu_options.log
```

#### 日志轮转
系统自动进行日志轮转，可在配置文件中调整参数。

### 2. 系统监控

#### 健康检查
```bash
curl http://127.0.0.1:5000/health
```

#### 交易状态
```bash
curl http://127.0.0.1:5000/api/trading/status
```

### 3. 数据备份

#### 备份数据库
```bash
cp data/futu_options.db data/futu_options_backup_$(date +%Y%m%d).db
```

#### 备份配置
```bash
tar -czf config_backup_$(date +%Y%m%d).tar.gz config/
```

### 4. 更新系统

#### 停止服务
```bash
# Systemd
sudo systemctl stop futu-options

# Docker
docker-compose down

# 直接运行
# 按Ctrl+C停止
```

#### 更新代码
```bash
git pull origin main
pip install -r requirements.txt
```

#### 重启服务
```bash
# Systemd
sudo systemctl start futu-options

# Docker
docker-compose up -d

# 直接运行
python start.py
```

## 故障排除

### 1. 常见问题

#### 富途OpenD连接失败
- 检查OpenD是否正常运行
- 确认监听地址和端口
- 检查防火墙设置

#### 账户认证失败
- 验证账户ID是否正确
- 检查交易密码MD5值
- 确认账户权限

#### 期权合约选择失败
- 检查标的符号格式
- 确认市场开放时间
- 验证期权链数据

### 2. 调试模式

#### 启用调试日志
在 `.env` 文件中设置:
```bash
LOG_LEVEL=DEBUG
DEBUG=true
```

#### 查看详细错误
```bash
python app.py
```

### 3. 性能优化

#### 调整工作进程数
```python
# gunicorn.conf.py
workers = cpu_count() * 2 + 1
```

#### 优化数据库
```bash
# 定期清理旧数据
python -c "from src.database import db_manager; db_manager.cleanup_old_records(30)"
```

## 安全建议

1. **网络安全**:
   - 使用HTTPS（生产环境）
   - 配置防火墙规则
   - 限制API访问来源

2. **数据安全**:
   - 定期备份数据
   - 加密敏感配置
   - 使用强密码

3. **系统安全**:
   - 定期更新依赖包
   - 监控系统日志
   - 设置告警机制

4. **交易安全**:
   - 先在模拟环境测试
   - 设置合理的风控参数
   - 定期检查交易记录
