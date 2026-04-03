# 公司内部论坛系统

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## 📋 项目简介

基于 FastAPI + MySQL + Redis 构建的公司内部论坛系统，支持技术讨论和生活分享双场景。

### 核心特性

- 🔐 **LDAP/AD 域认证** - 集成公司现有账号体系
- 🎯 **RBAC 权限控制** - 普通用户、版主、管理员三级权限
- 📝 **Markdown 支持** - 帖子内容支持 Markdown 格式
- 💬 **评论回复系统** - 支持嵌套回复
- 🔔 **实时通知** - WebSocket + Redis Pub/Sub（规划中）
- 🔍 **全文搜索** - Elasticsearch 集成（规划中）
- 📱 **响应式设计** - 支持 Web 和移动端

---

## 🏗️ 技术架构

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Client    │────▶│    Nginx     │────▶│   API Gateway   │
│ (Web/Mobile)│     │ (Load Balancer)│    │  (FastAPI)      │
└─────────────┘     └──────────────┘     └────────┬────────┘
                                                  │
                    ┌─────────────────────────────┼─────────────────────────────┐
                    │                             │                             │
           ┌────────▼────────┐          ┌────────▼────────┐          ┌────────▼────────┐
           │   User Service  │          │   Post Service  │          │  Comment Service│
           └────────┬────────┘          └────────┬────────┘          └────────┬────────┘
                    │                             │                             │
           ┌────────▼─────────────────────────────▼─────────────────────────────▼────────┐
           │                              MySQL Cluster                                   │
           │                         (主从复制 + 读写分离)                                  │
           └─────────────────────────────────────────────────────────────────────────────┘
                    │                             │                             │
           ┌────────▼────────┐          ┌────────▼────────┐          ┌────────▼────────┐
           │     Redis       │          │ Elasticsearch   │          │      OSS        │
           │   (缓存/会话)    │          │   (全文搜索)     │          │   (文件存储)     │
           └─────────────────┘          └─────────────────┘          └─────────────────┘
```

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- Docker & Docker Compose
- MySQL 8.0+
- Redis 7.0+
- Elasticsearch 8.x（可选）

### 方式一：Docker Compose（推荐）

```bash
# 克隆项目
git clone <repo-url>
cd forum-system

# 配置环境变量
cp backend/.env.example backend/.env

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f backend

# 访问服务
# API 文档：http://localhost:8000/docs
# 健康检查：http://localhost:8000/health
```

### 方式二：本地开发

```bash
# 安装依赖
cd backend
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件配置数据库等信息

# 初始化数据库
python -c "from app.db import init_db; init_db()"

# 启动开发服务器
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 📁 项目结构

```
/workspace/
├── README.md                 # 项目说明
├── docker-compose.yml        # Docker 编排配置
├── backend/                  # 后端服务
│   ├── app/
│   │   ├── main.py          # FastAPI 应用入口
│   │   ├── db.py            # 数据库连接
│   │   ├── models/          # SQLAlchemy 数据模型
│   │   ├── services/        # 业务逻辑层
│   │   │   ├── user_service.py       # 用户服务 (LDAP+JWT)
│   │   │   ├── post_service.py       # 帖子服务
│   │   │   ├── comment_service.py    # 评论服务
│   │   │   ├── notification_service.py # 通知服务 (WebSocket)
│   │   │   ├── search_service.py     # 搜索服务 (Elasticsearch)
│   │   │   └── storage_service.py    # 文件存储服务 (OSS/本地)
│   │   └── api/             # API 路由
│   │       ├── auth.py      # 认证接口
│   │       ├── posts.py     # 帖子接口
│   │       ├── comments.py  # 评论接口
│   │       ├── notifications.py # 通知接口
│   │       ├── files.py     # 文件上传接口
│   │       ├── deps.py      # 认证依赖
│   │       └── schemas.py   # Pydantic 模型
│   ├── config/
│   │   └── settings.py      # 应用配置
│   ├── tests/               # 单元测试
│   │   ├── test_api.py      # API 测试
│   │   └── test_files.py    # 文件上传测试
│   └── requirements.txt     # Python 依赖
├── frontend/                 # 前端页面
│   └── index.html           # 首页 (响应式设计)
├── docker/
│   ├── Dockerfile.backend   # 后端 Docker 镜像
│   ├── nginx.conf           # Nginx 配置
│   └── init.sql             # 数据库初始化脚本
└── docs/
    ├── API.md               # API 接口文档
    ├── DEPLOYMENT.md        # 部署手册
    └── TRD-FORUM-001.md     # 技术需求文档
```

---

## 🔑 API 接口

### 认证模块

| 方法 | 路径 | 说明 | 需要认证 |
|------|------|------|----------|
| POST | `/api/v1/auth/login` | 用户登录 | ❌ |
| GET | `/api/v1/auth/me` | 获取当前用户信息 | ✅ |
| POST | `/api/v1/auth/logout` | 用户登出 | ✅ |

### 帖子模块

| 方法 | 路径 | 说明 | 需要认证 |
|------|------|------|----------|
| POST | `/api/v1/posts` | 创建帖子 | ✅ |
| GET | `/api/v1/posts` | 获取帖子列表 | ❌ |
| GET | `/api/v1/posts/{id}` | 获取帖子详情 | ❌ |
| PUT | `/api/v1/posts/{id}` | 更新帖子 | ✅ |
| DELETE | `/api/v1/posts/{id}` | 删除帖子 | ✅ |
| POST | `/api/v1/posts/{id}/like` | 点赞帖子 | ✅ |
| GET | `/api/v1/posts/categories/list` | 获取分类列表 | ❌ |

### 文件上传模块（新增）

| 方法 | 路径 | 说明 | 需要认证 |
|------|------|------|----------|
| POST | `/api/v1/files/upload` | 上传单个文件 | ✅ |
| POST | `/api/v1/files/upload/multiple` | 批量上传文件 | ✅ |
| DELETE | `/api/v1/files/delete` | 删除文件 | ✅ |
| GET | `/api/v1/files/list` | 获取文件列表 | ✅ |

### 评论模块

| 方法 | 路径 | 说明 | 需要认证 |
|------|------|------|----------|
| POST | `/api/v1/comments` | 创建评论 | ✅ |
| GET | `/api/v1/comments/post/{id}` | 获取评论列表 | ❌ |
| PUT | `/api/v1/comments/{id}` | 更新评论 | ✅ |
| DELETE | `/api/v1/comments/{id}` | 删除评论 | ✅ |

详细 API 文档请查看：[docs/API.md](docs/API.md)

在线 Swagger UI: `http://localhost:8000/docs`

---

## 🧪 测试

```bash
# 运行所有测试
cd backend
pytest tests/ -v

# 运行特定测试
pytest tests/test_api.py::TestHealthCheck -v

# 生成覆盖率报告
pytest --cov=app --cov-report=html
```

---

## 📊 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 首页加载时间 | ≤1.5s | JMeter 1000 并发 |
| 帖子发布响应 | ≤300ms | 压力测试 |
| 搜索响应时间 | ≤800ms | 10 万数据量 |
| 系统可用性 | 99.9% | 7×24 监控 |

---

## 🔒 安全特性

- ✅ LDAP/AD 域集成认证
- ✅ JWT Token 无状态认证
- ✅ RBAC 权限控制
- ✅ SQL 注入防护（SQLAlchemy ORM）
- ✅ XSS 防护（输入验证）
- ✅ CSRF 防护
- ✅ 敏感数据加密存储（AES-256）
- ✅ 全站 HTTPS + HSTS
- ✅ 审计日志记录

---

## 📅 开发里程碑

### 阶段 1：核心功能（已完成 ✅）
- [x] 环境搭建
- [x] 用户认证模块
- [x] 数据库设计
- [x] 帖子管理
- [x] 评论系统
- [x] 基础 API 实现

### 阶段 2：增强功能（已完成 ✅）
- [x] 搜索功能（Elasticsearch 集成）
- [x] 通知系统（WebSocket + Redis Pub/Sub）
- [x] 权限管理完善
- [x] 文件上传（OSS/本地存储）
- [x] 前端页面（响应式设计）

### 阶段 3：优化上线（计划中 📋）
- [ ] 性能优化
- [ ] 安全测试
- [ ] 用户培训
- [ ] 正式上线

---

## 📖 相关文档

- [技术需求文档](docs/TRD-FORUM-001.md)
- [API 接口文档](docs/API.md)
- [部署手册](docs/DEPLOYMENT.md)

---

## 👥 团队

- 产品负责人：[你的姓名]
- 技术负责人：[技术负责人姓名]

---

## 📄 许可证

MIT License

---

## 🙏 致谢

感谢以下开源项目：
- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [Pydantic](https://docs.pydantic.dev/)
- [Uvicorn](https://www.uvicorn.org/)
