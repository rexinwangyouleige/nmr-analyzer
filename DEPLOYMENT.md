# 核磁共振 T₂ 谱分析工具 - 网络部署指南

## 部署方式概览

本工具支持多种网络部署方式，根据您的需求选择合适的方案：

### 1. Streamlit Cloud（推荐，免费）
### 2. 自建服务器部署
### 3. Docker 容器化部署
### 4. 其他云平台部署

---

## 方案一：Streamlit Cloud 部署（最简单）

### 优点
- 完全免费
- 部署简单，只需几分钟
- 自动 HTTPS 支持
- 无需维护服务器

### 步骤

#### 1. 准备代码
确保项目包含以下文件：
```
T2核磁数据优化工具/
├── nmr_t2_analyzer.py
├── requirements.txt
├── README.md
└── .streamlit/
    └── config.toml
```

#### 2. 创建 GitHub 仓库
```bash
# 初始化 Git 仓库
git init
git add .
git commit -m "Initial commit"

# 推送到 GitHub
git branch -M main
git remote add origin https://github.com/你的用户名/仓库名.git
git push -u origin main
```

#### 3. 配置 Streamlit Cloud
1. 访问 [Streamlit Cloud](https://share.streamlit.io/)
2. 使用 GitHub 账号登录
3. 点击 "New app"
4. 填写配置：
   - Repository: 选择你的 GitHub 仓库
   - Branch: main
   - Main file path: nmr_t2_analyzer.py
5. 点击 "Deploy"

#### 4. 等待部署完成
通常需要 2-5 分钟，部署完成后会获得一个公开 URL。

#### 5. 访问应用
部署成功后，你会得到类似这样的 URL：
```
https://your-app-name.streamlit.app
```

---

## 方案二：自建服务器部署

### 优点
- 完全控制服务器
- 可以配置域名
- 支持更多自定义配置

### 前提条件
- 一台服务器（VPS、云服务器等）
- 服务器已安装 Python 3.9+
- 服务器有公网 IP 或域名

### 步骤

#### 1. 服务器环境准备

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装 Python 和 pip
sudo apt install python3 python3-pip python3-venv -y

# 安装 Nginx（可选，用于反向代理）
sudo apt install nginx -y
```

#### 2. 上传代码到服务器

```bash
# 使用 scp 上传
scp -r T2核磁数据优化工具 user@your-server:/path/to/deploy/

# 或使用 Git 克隆
git clone https://github.com/你的用户名/仓库名.git
```

#### 3. 创建虚拟环境并安装依赖

```bash
cd /path/to/deploy/T2核磁数据优化工具
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### 4. 配置 Streamlit

创建 `.streamlit/config.toml` 文件：

```toml
[server]
port = 8501
headless = true
enableCORS = false
enableXsrfProtection = false

[theme]
base = "light"
```

#### 5. 启动 Streamlit 应用

```bash
# 前台运行（测试用）
streamlit run nmr_t2_analyzer.py --server.port=8501 --server.address=0.0.0.0

# 后台运行（生产环境）
nohup streamlit run nmr_t2_analyzer.py --server.port=8501 --server.address=0.0.0.0 > app.log 2>&1 &

# 或使用 screen/tmux
screen -S streamlit
streamlit run nmr_t2_analyzer.py --server.port=8501 --server.address=0.0.0.0
# 按 Ctrl+A+D 退出 screen
```

#### 6. 配置防火墙

```bash
# Ubuntu/Debian
sudo ufw allow 8501/tcp

# CentOS/RHEL
sudo firewall-cmd --permanent --add-port=8501/tcp
sudo firewall-cmd --reload
```

#### 7. 配置 Nginx 反向代理（可选但推荐）

创建 Nginx 配置文件 `/etc/nginx/sites-available/nmr-tool`：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/nmr-tool /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### 8. 配置 HTTPS（推荐）

使用 Let's Encrypt 免费证书：

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d your-domain.com
```

#### 9. 设置开机自启

创建 systemd 服务文件 `/etc/systemd/system/nmr-tool.service`：

```ini
[Unit]
Description=NMR T2 Analysis Tool
After=network.target

[Service]
User=your-user
WorkingDirectory=/path/to/deploy/T2核磁数据优化工具
Environment="PATH=/path/to/deploy/T2核磁数据优化工具/venv/bin"
ExecStart=/path/to/deploy/T2核磁数据优化工具/venv/bin/streamlit run nmr_t2_analyzer.py --server.port=8501 --server.address=0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
```

启用服务：
```bash
sudo systemctl daemon-reload
sudo systemctl enable nmr-tool
sudo systemctl start nmr-tool
```

---

## 方案三：Docker 容器化部署

### 优点
- 环境一致性
- 易于迁移和扩展
- 版本控制方便

### 步骤

#### 1. 创建 Dockerfile

在项目根目录创建 `Dockerfile`：

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 8501

# 启动命令
CMD ["streamlit", "run", "nmr_t2_analyzer.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

#### 2. 创建 .dockerignore 文件

```
.venv
__pycache__
*.pyc
.git
.gitignore
README.md
```

#### 3. 构建镜像

```bash
docker build -t nmr-t2-tool:latest .
```

#### 4. 运行容器

```bash
# 基本运行
docker run -d -p 8501:8501 --name nmr-tool nmr-t2-tool:latest

# 挂载数据目录（如果需要）
docker run -d -p 8501:8501 -v /path/to/data:/app/data --name nmr-tool nmr-t2-tool:latest

# 查看日志
docker logs -f nmr-tool
```

#### 5. 使用 Docker Compose（推荐）

创建 `docker-compose.yml`：

```yaml
version: '3.8'

services:
  nmr-tool:
    build: .
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data
    restart: unless-stopped
    environment:
      - TZ=Asia/Shanghai
```

启动服务：
```bash
docker-compose up -d
```

---

## 方案四：其他云平台部署

### Heroku

1. 安装 Heroku CLI
2. 登录 Heroku
3. 创建应用
4. 部署代码

```bash
heroku login
heroku create your-app-name
git push heroku main
```

### AWS / Azure / Google Cloud

这些平台提供更多自定义选项，但配置相对复杂。建议使用 Docker 容器化部署到这些平台。

---

## 安全配置

### 1. 添加身份验证

在 `nmr_t2_analyzer.py` 中添加：

```python
import streamlit as st

# 简单密码验证
def check_password():
    def password_entered():
        if st.session_state["password"] == "your_password":
            st.session_state["password_correct"] = True
            del st.session_state["password"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        st.text_input("请输入访问密码", type="password", on_change=password_entered, key="password")
        return False
    elif not st.session_state["password_correct"]:
        st.error("密码错误")
        return False
    else:
        return True

if not check_password():
    st.stop()
```

### 2. 限制访问 IP

在 Nginx 配置中添加：

```nginx
allow 1.2.3.4;  # 允许的 IP
deny all;
```

### 3. 使用 SSL/TLS

确保所有网络传输都经过加密，使用 HTTPS 协议。

---

## 性能优化

### 1. 启用缓存

```python
@st.cache_data
def load_data(file):
    return pd.read_excel(file)
```

### 2. 限制并发用户

在 `.streamlit/config.toml` 中：

```toml
[server]
maxUploadSize = 200
maxMessageSize = 200
```

### 3. 使用 CDN 加速静态资源

---

## 监控和日志

### 查看应用日志

```bash
# Streamlit Cloud
# 在部署页面查看日志

# 自建服务器
tail -f app.log

# Docker
docker logs -f nmr-tool
```

### 监控工具

- Streamlit Cloud 内置监控
- 自建服务器可使用 Prometheus + Grafana
- Docker 可使用 Portainer

---

## 故障排除

### 常见问题

1. **应用无法启动**
   - 检查依赖是否完整安装
   - 查看错误日志
   - 确认端口是否被占用

2. **访问速度慢**
   - 检查服务器性能
   - 优化代码性能
   - 使用 CDN

3. **文件上传失败**
   - 检查文件大小限制
   - 增加上传超时时间

---

## 成本估算

### Streamlit Cloud
- 免费：750 小时/月
- 付费：$20/月起

### 自建服务器
- VPS：$5-50/月
- 带宽：根据使用量

### Docker 部署
- 与自建服务器成本相同
- 需要额外的容器管理成本

---

## 推荐方案

根据不同需求推荐：

1. **个人使用/小团队**：Streamlit Cloud（免费）
2. **企业应用**：自建服务器 + Nginx
3. **需要扩展**：Docker + Kubernetes
4. **快速部署**：Streamlit Cloud 或 Heroku

---

## 联系支持

如遇到部署问题，请检查：
1. 服务器配置是否正确
2. 网络连接是否正常
3. 防火墙规则是否正确
4. 日志中的错误信息