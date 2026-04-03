"""
数据库模型模块
"""
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Enum, Index, BigInteger, ForeignKey, SmallInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class ContentType(str, PyEnum):
    """内容类型枚举"""
    TEXT = "text"
    MARKDOWN = "markdown"
    HTML = "html"


class UserRole(str, PyEnum):
    """用户角色枚举"""
    USER = "user"
    MODERATOR_TECHNICAL = "moderator_technical"
    MODERATOR_LIFE = "moderator_life"
    ADMIN = "admin"


class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    user_id = Column(Integer, primary_key=True, autoincrement=True, comment="用户 ID")
    username = Column(String(50), unique=True, nullable=False, index=True, comment="用户名")
    email = Column(String(100), unique=True, nullable=False, index=True, comment="邮箱")
    password_hash = Column(String(255), nullable=True, comment="密码哈希 (LDAP 认证可为空)")
    display_name = Column(String(100), nullable=True, comment="显示名称")
    avatar_url = Column(String(255), nullable=True, comment="头像 URL")
    department = Column(String(100), nullable=True, comment="部门")
    is_active = Column(Boolean, default=True, comment="是否激活")
    is_ldap_user = Column(Boolean, default=False, comment="是否 LDAP 用户")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    last_login_at = Column(DateTime, nullable=True, comment="最后登录时间")
    
    # 关系
    posts = relationship("Post", back_populates="user", lazy="dynamic")
    comments = relationship("Comment", back_populates="user", lazy="dynamic")
    
    __table_args__ = (
        Index("idx_username", "username"),
        Index("idx_email", "email"),
    )


class Category(Base):
    """分类表"""
    __tablename__ = "categories"
    
    category_id = Column(Integer, primary_key=True, autoincrement=True, comment="分类 ID")
    name = Column(String(50), nullable=False, unique=True, comment="分类名称")
    description = Column(String(255), nullable=True, comment="分类描述")
    parent_id = Column(Integer, ForeignKey("categories.category_id"), nullable=True, comment="父分类 ID")
    sort_order = Column(Integer, default=0, comment="排序顺序")
    icon = Column(String(50), nullable=True, comment="图标")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 关系
    posts = relationship("Post", back_populates="category", lazy="dynamic")
    
    __table_args__ = (
        Index("idx_name", "name"),
    )


class Post(Base):
    """帖子表"""
    __tablename__ = "posts"
    
    post_id = Column(BigInteger, primary_key=True, autoincrement=True, comment="帖子 ID")
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False, index=True, comment="用户 ID")
    category_id = Column(Integer, ForeignKey("categories.category_id"), nullable=False, index=True, comment="分类 ID")
    title = Column(String(255), nullable=False, comment="标题")
    content = Column(Text, nullable=False, comment="内容")
    content_type = Column(Enum(ContentType), default=ContentType.MARKDOWN, comment="内容类型")
    view_count = Column(Integer, default=0, comment="浏览次数")
    like_count = Column(Integer, default=0, comment="点赞数")
    comment_count = Column(Integer, default=0, comment="评论数")
    is_pinned = Column(SmallInteger, default=0, comment="是否置顶 0:否 1:是")
    is_essence = Column(SmallInteger, default=0, comment="是否精华 0:否 1:是")
    is_deleted = Column(SmallInteger, default=0, comment="是否删除 0:否 1:是")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    user = relationship("User", back_populates="posts")
    category = relationship("Category", back_populates="posts")
    comments = relationship("Comment", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_user_category", "user_id", "category_id"),
        Index("idx_category_time", "category_id", "created_at"),
        Index("idx_created_at", "created_at"),
    )


class Comment(Base):
    """评论表"""
    __tablename__ = "comments"
    
    comment_id = Column(BigInteger, primary_key=True, autoincrement=True, comment="评论 ID")
    post_id = Column(BigInteger, ForeignKey("posts.post_id"), nullable=False, index=True, comment="帖子 ID")
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False, index=True, comment="用户 ID")
    parent_id = Column(BigInteger, ForeignKey("comments.comment_id"), nullable=True, comment="父评论 ID")
    content = Column(Text, nullable=False, comment="内容")
    like_count = Column(Integer, default=0, comment="点赞数")
    is_deleted = Column(SmallInteger, default=0, comment="是否删除 0:否 1:是")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    post = relationship("Post", back_populates="comments")
    user = relationship("User", back_populates="comments")
    replies = relationship("Comment", backref="parent_comment", remote_side=[comment_id])
    
    __table_args__ = (
        Index("idx_post_time", "post_id", "created_at"),
        Index("idx_user_time", "user_id", "created_at"),
    )


class Notification(Base):
    """通知表"""
    __tablename__ = "notifications"
    
    notification_id = Column(BigInteger, primary_key=True, autoincrement=True, comment="通知 ID")
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False, index=True, comment="用户 ID")
    type = Column(String(20), nullable=False, comment="通知类型：reply|like|mention|system")
    title = Column(String(255), nullable=True, comment="通知标题")
    content = Column(Text, nullable=False, comment="通知内容")
    related_id = Column(BigInteger, nullable=True, comment="关联 ID(帖子/评论 ID)")
    is_read = Column(Boolean, default=False, comment="是否已读")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    __table_args__ = (
        Index("idx_user_read", "user_id", "is_read"),
        Index("idx_created_at", "created_at"),
    )


class AuditLog(Base):
    """审计日志表"""
    __tablename__ = "audit_logs"
    
    log_id = Column(BigInteger, primary_key=True, autoincrement=True, comment="日志 ID")
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=True, index=True, comment="操作用户 ID")
    action = Column(String(50), nullable=False, comment="操作类型")
    resource_type = Column(String(50), nullable=False, comment="资源类型")
    resource_id = Column(BigInteger, nullable=True, comment="资源 ID")
    ip_address = Column(String(45), nullable=True, comment="IP 地址")
    user_agent = Column(String(255), nullable=True, comment="User-Agent")
    request_data = Column(Text, nullable=True, comment="请求数据")
    response_code = Column(Integer, nullable=True, comment="响应码")
    created_at = Column(DateTime, default=datetime.utcnow, index=True, comment="创建时间")
    
    __table_args__ = (
        Index("idx_action_time", "action", "created_at"),
        Index("idx_user_time", "user_id", "created_at"),
    )
