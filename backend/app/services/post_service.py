"""
帖子服务模块
"""
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_

from app.models import Post, Category, User


def create_post(
    db: Session,
    user_id: int,
    category_id: int,
    title: str,
    content: str,
    content_type: str = "markdown"
) -> Post:
    """创建帖子"""
    post = Post(
        user_id=user_id,
        category_id=category_id,
        title=title,
        content=content,
        content_type=content_type
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def get_post_by_id(db: Session, post_id: int) -> Optional[Post]:
    """根据 ID 获取帖子"""
    return db.query(Post).filter(Post.post_id == post_id, Post.is_deleted == 0).first()


def update_post(
    db: Session,
    post_id: int,
    user_id: int,
    title: Optional[str] = None,
    content: Optional[str] = None
) -> Optional[Post]:
    """更新帖子（仅作者可更新）"""
    post = db.query(Post).filter(
        Post.post_id == post_id,
        Post.user_id == user_id,
        Post.is_deleted == 0
    ).first()
    
    if not post:
        return None
    
    if title:
        post.title = title
    if content:
        post.content = content
    
    db.commit()
    db.refresh(post)
    return post


def delete_post(db: Session, post_id: int, user_id: int, is_admin: bool = False) -> bool:
    """删除帖子（软删除）"""
    post = db.query(Post).filter(Post.post_id == post_id, Post.is_deleted == 0).first()
    
    if not post:
        return False
    
    # 检查权限：作者、版主或管理员可以删除
    if post.user_id != user_id and not is_admin:
        return False
    
    post.is_deleted = 1
    db.commit()
    return True


def get_post_list(
    db: Session,
    category_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    order_by: str = "created_at",
    keyword: Optional[str] = None
) -> Tuple[List[Post], int]:
    """获取帖子列表"""
    query = db.query(Post).filter(Post.is_deleted == 0)
    
    if category_id:
        query = query.filter(Post.category_id == category_id)
    
    if keyword:
        query = query.filter(
            or_(
                Post.title.contains(keyword),
                Post.content.contains(keyword)
            )
        )
    
    # 统计总数
    total = query.count()
    
    # 排序
    if order_by == "view_count":
        query = query.order_by(desc(Post.view_count))
    elif order_by == "like_count":
        query = query.order_by(desc(Post.like_count))
    else:
        # 置顶优先，然后按时间倒序
        query = query.order_by(desc(Post.is_pinned), desc(Post.created_at))
    
    # 分页
    offset = (page - 1) * page_size
    posts = query.offset(offset).limit(page_size).all()
    
    return posts, total


def increment_view_count(db: Session, post_id: int) -> bool:
    """增加浏览次数"""
    post = db.query(Post).filter(Post.post_id == post_id, Post.is_deleted == 0).first()
    if post:
        post.view_count += 1
        db.commit()
        return True
    return False


def toggle_like(db: Session, post_id: int, user_id: int) -> Tuple[bool, int]:
    """切换点赞状态（简化版，实际需要单独的点赞表）"""
    post = db.query(Post).filter(Post.post_id == post_id, Post.is_deleted == 0).first()
    if post:
        post.like_count += 1  # 简化实现，实际应该记录用户点赞状态
        db.commit()
        return True, post.like_count
    return False, 0


def pin_post(db: Session, post_id: int, is_pinned: bool, operator_id: int, is_admin: bool) -> Optional[Post]:
    """置顶/取消置顶帖子"""
    post = db.query(Post).filter(Post.post_id == post_id, Post.is_deleted == 0).first()
    
    if not post:
        return None
    
    # 只有管理员或版主可以置顶
    if not is_admin:
        return None
    
    post.is_pinned = 1 if is_pinned else 0
    db.commit()
    db.refresh(post)
    return post


def set_essence(db: Session, post_id: int, is_essence: bool, operator_id: int, is_admin: bool) -> Optional[Post]:
    """设为精华/取消精华"""
    post = db.query(Post).filter(Post.post_id == post_id, Post.is_deleted == 0).first()
    
    if not post:
        return None
    
    # 只有管理员或版主可以设精华
    if not is_admin:
        return None
    
    post.is_essence = 1 if is_essence else 0
    db.commit()
    db.refresh(post)
    return post


def get_category_list(db: Session) -> List[Category]:
    """获取分类列表"""
    return db.query(Category).filter(Category.is_active == True).order_by(Category.sort_order).all()


def get_category_by_id(db: Session, category_id: int) -> Optional[Category]:
    """根据 ID 获取分类"""
    return db.query(Category).filter(Category.category_id == category_id).first()
