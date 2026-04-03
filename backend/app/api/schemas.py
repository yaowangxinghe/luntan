"""
Pydantic Schemas for request/response validation
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr


# ============== User Schemas ==============

class UserLoginRequest(BaseModel):
    """用户登录请求"""
    username: str = Field(..., min_length=1, max_length=50, description="用户名")
    password: str = Field(..., min_length=1, max_length=100, description="密码")
    client_type: str = Field(default="web", pattern="^(web|mobile)$", description="客户端类型")


class UserInfo(BaseModel):
    """用户信息"""
    user_id: int
    username: str
    display_name: Optional[str] = None
    email: str
    avatar_url: Optional[str] = None
    department: Optional[str] = None
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserRolesAndPermissions(BaseModel):
    """用户角色和权限"""
    roles: List[str]
    permissions: List[str]


class LoginResponseData(BaseModel):
    """登录响应数据"""
    token: str
    user_info: UserInfo
    roles_and_permissions: UserRolesAndPermissions


class LoginResponse(BaseModel):
    """登录响应"""
    code: int = 200
    message: str = "success"
    data: LoginResponseData


# ============== Post Schemas ==============

class PostCreateRequest(BaseModel):
    """创建帖子请求"""
    category_id: int = Field(..., gt=0, description="分类 ID")
    title: str = Field(..., min_length=1, max_length=255, description="标题")
    content: str = Field(..., min_length=1, description="内容")
    content_type: str = Field(default="markdown", pattern="^(text|markdown|html)$", description="内容类型")


class PostUpdateRequest(BaseModel):
    """更新帖子请求"""
    title: Optional[str] = Field(None, min_length=1, max_length=255, description="标题")
    content: Optional[str] = Field(None, min_length=1, description="内容")


class PostResponse(BaseModel):
    """帖子响应"""
    post_id: int
    user_id: int
    category_id: int
    title: str
    content: str
    content_type: str
    view_count: int
    like_count: int
    comment_count: int
    is_pinned: bool
    is_essence: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class PostListItem(BaseModel):
    """帖子列表项"""
    post_id: int
    user_id: int
    category_id: int
    category_name: Optional[str] = None
    author_name: Optional[str] = None
    title: str
    view_count: int
    like_count: int
    comment_count: int
    is_pinned: bool
    is_essence: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class PostListResponse(BaseModel):
    """帖子列表响应"""
    code: int = 200
    message: str = "success"
    data: Dict[str, Any]


class PostListData(BaseModel):
    """帖子列表数据"""
    items: List[PostListItem]
    total: int
    page: int
    page_size: int


# ============== Comment Schemas ==============

class CommentCreateRequest(BaseModel):
    """创建评论请求"""
    post_id: int = Field(..., gt=0, description="帖子 ID")
    content: str = Field(..., min_length=1, description="内容")
    parent_id: Optional[int] = Field(None, gt=0, description="父评论 ID")


class CommentUpdateRequest(BaseModel):
    """更新评论请求"""
    content: str = Field(..., min_length=1, description="内容")


class CommentResponse(BaseModel):
    """评论响应"""
    comment_id: int
    post_id: int
    user_id: int
    author_name: Optional[str] = None
    parent_id: Optional[int] = None
    content: str
    like_count: int
    reply_count: int = 0
    created_at: datetime
    replies: Optional[List["CommentResponse"]] = None
    
    class Config:
        from_attributes = True


class CommentListResponse(BaseModel):
    """评论列表响应"""
    code: int = 200
    message: str = "success"
    data: Dict[str, Any]


# ============== Category Schemas ==============

class CategoryResponse(BaseModel):
    """分类响应"""
    category_id: int
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None
    sort_order: int
    icon: Optional[str] = None
    
    class Config:
        from_attributes = True


class CategoryListResponse(BaseModel):
    """分类列表响应"""
    code: int = 200
    message: str = "success"
    data: List[CategoryResponse]


# ============== Notification Schemas ==============

class NotificationItem(BaseModel):
    """通知项"""
    notification_id: int
    user_id: int
    type: str
    title: Optional[str] = None
    content: str
    related_id: Optional[int] = None
    is_read: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    """通知列表响应"""
    code: int = 200
    message: str = "success"
    data: Dict[str, Any]


# ============== Common Response Schemas ==============

class ErrorResponse(BaseModel):
    """错误响应"""
    code: int
    message: str
    detail: Optional[str] = None


class SuccessResponse(BaseModel):
    """成功响应"""
    code: int = 200
    message: str = "success"
    data: Optional[Any] = None


# ============== File Upload Schemas ==============

class FileUploadResponse(BaseModel):
    """文件上传响应"""
    url: str
    filename: str
    content_type: str
    size: int
    storage_type: str = "local"


class FileUploadListResponse(BaseModel):
    """文件列表响应"""
    code: int = 200
    message: str = "success"
    data: List[FileUploadResponse]
