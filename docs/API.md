# 公司内部论坛系统 - API 接口文档

## 概述

本文档描述了公司内部论坛系统的 RESTful API 接口。

**Base URL:** `/api/v1`

**认证方式:** JWT Bearer Token

## 认证说明

大多数接口需要认证，请求时需携带 JWT Token：

```
Authorization: Bearer <your_token>
```

## 响应格式

### 成功响应
```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

### 错误响应
```json
{
  "code": 400,
  "message": "错误描述",
  "detail": "详细信息"
}
```

---

## 接口列表

### 1. 用户认证模块

#### 1.1 用户登录
```
POST /api/v1/auth/login
```

**请求体:**
```json
{
  "username": "zhangsan",
  "password": "password123",
  "client_type": "web"
}
```

**响应:**
```json
{
  "code": 200,
  "message": "登录成功",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user_info": {
      "user_id": 1001,
      "username": "zhangsan",
      "display_name": "张三",
      "email": "zhangsan@company.com",
      "department": "技术部",
      "is_active": true,
      "created_at": "2025-11-20T10:00:00Z"
    },
    "roles_and_permissions": {
      "roles": ["user"],
      "permissions": ["post:create", "post:edit_own", "post:delete_own", "comment:create"]
    }
  }
}
```

#### 1.2 获取当前用户信息
```
GET /api/v1/auth/me
```
**需要认证:** 是

#### 1.3 用户登出
```
POST /api/v1/auth/logout
```
**需要认证:** 是

---

### 2. 帖子管理模块

#### 2.1 创建帖子
```
POST /api/v1/posts
```
**需要认证:** 是

**请求体:**
```json
{
  "category_id": 1,
  "title": "如何优化 Python 代码性能？",
  "content": "最近在写一个数据处理程序...",
  "content_type": "markdown"
}
```

#### 2.2 获取帖子列表
```
GET /api/v1/posts
```

**查询参数:**
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| category_id | int | - | 分类 ID（可选） |
| page | int | 1 | 页码 |
| page_size | int | 20 | 每页数量（最大 100） |
| order_by | string | created_at | 排序字段 (created_at/view_count/like_count) |
| keyword | string | - | 搜索关键词（可选） |

**响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "post_id": 5001,
        "user_id": 1001,
        "category_id": 1,
        "category_name": "技术讨论",
        "author_name": "zhangsan",
        "title": "如何优化 Python 代码性能？",
        "view_count": 128,
        "like_count": 15,
        "comment_count": 8,
        "is_pinned": false,
        "is_essence": true,
        "created_at": "2025-11-20T10:00:00Z"
      }
    ],
    "total": 100,
    "page": 1,
    "page_size": 20
  }
}
```

#### 2.3 获取帖子详情
```
GET /api/v1/posts/{post_id}
```

#### 2.4 更新帖子
```
PUT /api/v1/posts/{post_id}
```
**需要认证:** 是（仅作者可更新）

#### 2.5 删除帖子
```
DELETE /api/v1/posts/{post_id}
```
**需要认证:** 是（仅作者、版主或管理员可删除）

#### 2.6 点赞帖子
```
POST /api/v1/posts/{post_id}/like
```
**需要认证:** 是

#### 2.7 置顶/取消置顶
```
PUT /api/v1/posts/{post_id}/pin?is_pinned=true
```
**需要认证:** 是（仅管理员）

#### 2.8 设为精华/取消精华
```
PUT /api/v1/posts/{post_id}/essence?is_essence=true
```
**需要认证:** 是（仅管理员）

#### 2.9 获取分类列表
```
GET /api/v1/posts/categories/list
```

**响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "category_id": 1,
      "name": "技术讨论",
      "description": "技术交流、问题求助、代码分享",
      "parent_id": null,
      "sort_order": 1,
      "icon": "code"
    },
    {
      "category_id": 2,
      "name": "生活分享",
      "description": "日常生活、兴趣爱好、美食旅游",
      "parent_id": null,
      "sort_order": 2,
      "icon": "coffee"
    }
  ]
}
```

---

### 3. 评论管理模块

#### 3.1 创建评论
```
POST /api/v1/comments
```
**需要认证:** 是

**请求体:**
```json
{
  "post_id": 5001,
  "content": "写得很好，学习了！",
  "parent_id": null
}
```

#### 3.2 获取帖子评论列表
```
GET /api/v1/comments/post/{post_id}
```

**查询参数:**
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| page | int | 1 | 页码 |
| page_size | int | 20 | 每页数量 |

#### 3.3 获取评论详情
```
GET /api/v1/comments/{comment_id}
```

#### 3.4 更新评论
```
PUT /api/v1/comments/{comment_id}
```
**需要认证:** 是（仅作者可更新）

#### 3.5 删除评论
```
DELETE /api/v1/comments/{comment_id}
```
**需要认证:** 是（仅作者、版主或管理员可删除）

#### 3.6 点赞评论
```
POST /api/v1/comments/{comment_id}/like
```
**需要认证:** 是

#### 3.7 获取评论回复列表
```
GET /api/v1/comments/{comment_id}/replies
```

---

## 常见状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 401 | 未授权（Token 无效或过期） |
| 403 | 禁止访问（权限不足） |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

---

## 快速测试

使用 Swagger UI 测试接口：
```
http://localhost:8000/docs
```

或使用 ReDoc:
```
http://localhost:8000/redoc
```
