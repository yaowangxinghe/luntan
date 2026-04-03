# 部署手册

## 环境要求

- Docker 20.10+
- Docker Compose 2.0+
- 服务器：Linux (Ubuntu 20.04+/CentOS 7+)
- 内存：≥4GB
- 磁盘：≥50GB

---

## 一、开发环境部署

### 1.1 克隆代码

```bash
git clone <repository-url>
cd forum-system
```

### 1.2 配置环境变量

创建 `.env` 文件在 `backend/` 目录下：

```bash
# 应用配置
APP_NAME="Internal Forum System"
DEBUG=true
API_PREFIX="/api/v1"

# 数据库配置
DB_HOST=localhost
DB_PORT=3306
DB_NAME=forum_db
DB_USER=root
DB_PASSWORD=password

# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379

# JWT 配置
JWT_SECRET_KEY=your-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=10080

# LDAP 配置（可选）
LDAP_SERVER=ldap://company.com
LDAP_BASE_DN=DC=company,DC=com
LDAP_BIND_DN=CN=Admin,CN=Users,DC=company,DC=com
LDAP_BIND_PASSWORD=
LDAP_USER_SEARCH_BASE=OU=Users,DC=company,DC=com

# Elasticsearch 配置
ES_HOST=localhost
ES_PORT=9200
ES_INDEX_PREFIX=forum

# OSS 存储配置（可选）
OSS_ENDPOINT=oss-cn-hangzhou.aliyuncs.com
OSS_ACCESS_KEY_ID=
OSS_ACCESS_KEY_SECRET=
OSS_BUCKET_NAME=forum-assets

# CORS 配置
CORS_ORIGINS=["http://localhost:3000","http://localhost:8080"]
```

### 1.3 启动服务

```bash
# 进入 docker 目录
cd docker

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f backend

# 停止服务
docker-compose down

# 重启服务
docker-compose restart
```

### 1.4 访问服务

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health
- MySQL: localhost:3306
- Redis: localhost:6379
- Elasticsearch: http://localhost:9200

---

## 二、测试环境部署

### 2.1 服务器准备

需要 2 台服务器实现负载均衡：

| 服务器 | IP | 角色 |
|--------|-----|------|
| server1 | 192.168.1.10 | Nginx + Backend |
| server2 | 192.168.1.11 | Nginx + Backend |
| db-server | 192.168.1.20 | MySQL 主从 |

### 2.2 部署步骤

```bash
# 在每台服务器上执行

# 1. 安装 Docker
curl -fsSL https://get.docker.com | sh

# 2. 安装 Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 3. 上传代码
scp -r forum-system user@server:/opt/

# 4. 修改配置
cd /opt/forum-system/backend
vim .env  # 修改为生产配置

# 5. 启动服务
cd /opt/forum-system/docker
docker-compose up -d
```

### 2.3 Nginx 负载均衡配置

```nginx
upstream backend_servers {
    least_conn;
    server 192.168.1.10:8000;
    server 192.168.1.11:8000;
}

server {
    listen 80;
    server_name forum.company.com;

    location /api/ {
        proxy_pass http://backend_servers;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

---

## 三、生产环境部署

### 3.1 架构说明

```
                    ┌─────────────┐
                    │   CDN       │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  Nginx LB   │
                    └──────┬──────┘
           ┌───────────────┼───────────────┐
           │               │               │
    ┌──────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
    │  Backend 1  │ │  Backend 2  │ │  Backend 3  │
    └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
           │               │               │
           └───────────────┼───────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
  ┌──────▼──────┐   ┌──────▼──────┐   ┌──────▼──────┐
  │    MySQL    │   │    Redis    │   │Elasticsearch│
  │   Master    │   │   Cluster   │   │   Cluster   │
  └──────┬──────┘   └─────────────┘   └─────────────┘
         │
  ┌──────▼──────┐
  │    MySQL    │
  │    Slave    │
  └─────────────┘
```

### 3.2 安全配置

#### 3.2.1 SSL 证书配置

```bash
# 使用 Let's Encrypt 获取免费证书
certbot --nginx -d forum.company.com

# 或使用公司证书
cp company.crt /etc/nginx/ssl/server.crt
cp company.key /etc/nginx/ssl/server.key
```

#### 3.2.2 防火墙配置

```bash
# Ubuntu
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# CentOS
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

#### 3.2.3 数据库安全

```sql
-- 创建专用数据库用户
CREATE USER 'forum_app'@'%' IDENTIFIED BY 'strong_password';
GRANT SELECT, INSERT, UPDATE, DELETE ON forum_db.* TO 'forum_app'@'%';
FLUSH PRIVILEGES;
```

### 3.3 监控配置

#### Prometheus + Grafana

```yaml
# docker-compose.monitoring.yml
version: '3.8'
services:
  prometheus:
    image: prom/prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
```

#### ELK 日志收集

```yaml
# docker-compose.elk.yml
version: '3.8'
services:
  elasticsearch:
    image: elasticsearch:8.11.0
    
  logstash:
    image: logstash:8.11.0
    
  kibana:
    image: kibana:8.11.0
    ports:
      - "5601:5601"
```

### 3.4 备份策略

```bash
#!/bin/bash
# backup.sh - 数据库备份脚本

BACKUP_DIR="/backup/mysql"
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="forum_db"
DB_USER="root"
DB_PASS="password"

# 备份数据库
mysqldump -u$DB_USER -p$DB_PASS $DB_NAME > $BACKUP_DIR/forum_$DATE.sql

# 压缩备份
gzip $BACKUP_DIR/forum_$DATE.sql

# 删除 30 天前的备份
find $BACKUP_DIR -name "forum_*.sql.gz" -mtime +30 -delete

echo "Backup completed: forum_$DATE.sql.gz"
```

添加 cron 任务：

```bash
# 每天凌晨 2 点备份
0 2 * * * /opt/forum-system/scripts/backup.sh
```

---

## 四、故障排查

### 4.1 常见问题

#### 问题 1：容器无法启动

```bash
# 查看容器日志
docker-compose logs backend

# 检查配置文件
docker-compose config

# 重新构建镜像
docker-compose build --no-cache
```

#### 问题 2：数据库连接失败

```bash
# 检查 MySQL 是否运行
docker-compose ps mysql

# 测试数据库连接
docker-compose exec backend python -c "from config.settings import settings; print(settings.DATABASE_URL)"
```

#### 问题 3：Redis 连接超时

```bash
# 检查 Redis 状态
docker-compose exec redis redis-cli ping

# 应该返回 PONG
```

### 4.2 性能优化

#### 数据库优化

```sql
-- 添加索引
ALTER TABLE posts ADD INDEX idx_category_created (category_id, created_at);
ALTER TABLE comments ADD INDEX idx_post_created (post_id, created_at);

-- 分析慢查询
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;
```

#### 应用优化

```python
# 启用数据库连接池
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=40

# 启用 Redis 缓存
# 在 services 中添加缓存逻辑
```

---

## 五、升级指南

### 5.1 版本升级流程

```bash
# 1. 备份数据
./scripts/backup.sh

# 2. 拉取新代码
git pull origin main

# 3. 停止服务
docker-compose down

# 4. 更新镜像
docker-compose pull

# 5. 执行数据库迁移
docker-compose run backend alembic upgrade head

# 6. 启动服务
docker-compose up -d

# 7. 验证服务
curl http://localhost:8000/health
```

---

## 六、联系支持

如遇到问题，请联系：

- 技术支持邮箱：tech-support@company.com
- 内部文档：http://wiki.company.com/forum-system
