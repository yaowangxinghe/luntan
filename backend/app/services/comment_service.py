"""
评论服务模块
"""
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import Comment, Post


def create_comment(
    db: Session,
    post_id: int,
    user_id: int,
    content: str,
    parent_id: Optional[int] = None
) -> Comment:
    """创建评论"""
    # 检查帖子是否存在
    post = db.query(Post).filter(Post.post_id == post_id, Post.is_deleted == 0).first()
    if not post:
        raise ValueError("帖子不存在")
    
    comment = Comment(
        post_id=post_id,
        user_id=user_id,
        content=content,
        parent_id=parent_id
    )
    db.add(comment)
    
    # 更新帖子的评论数
    post.comment_count += 1
    
    db.commit()
    db.refresh(comment)
    return comment


def get_comment_by_id(db: Session, comment_id: int) -> Optional[Comment]:
    """根据 ID 获取评论"""
    return db.query(Comment).filter(
        Comment.comment_id == comment_id,
        Comment.is_deleted == 0
    ).first()


def get_comments_by_post_id(
    db: Session,
    post_id: int,
    page: int = 1,
    page_size: int = 20
) -> Tuple[List[Comment], int]:
    """获取帖子的评论列表"""
    query = db.query(Comment).filter(
        Comment.post_id == post_id,
        Comment.is_deleted == 0
    )
    
    # 统计总数
    total = query.count()
    
    # 排序：先按创建时间正序（方便查看对话脉络）
    query = query.order_by(Comment.created_at.asc())
    
    # 分页
    offset = (page - 1) * page_size
    comments = query.offset(offset).limit(page_size).all()
    
    return comments, total


def update_comment(
    db: Session,
    comment_id: int,
    user_id: int,
    content: str
) -> Optional[Comment]:
    """更新评论（仅作者可更新）"""
    comment = db.query(Comment).filter(
        Comment.comment_id == comment_id,
        Comment.user_id == user_id,
        Comment.is_deleted == 0
    ).first()
    
    if not comment:
        return None
    
    comment.content = content
    db.commit()
    db.refresh(comment)
    return comment


def delete_comment(db: Session, comment_id: int, user_id: int, is_admin: bool = False) -> bool:
    """删除评论（软删除）"""
    comment = db.query(Comment).filter(
        Comment.comment_id == comment_id,
        Comment.is_deleted == 0
    ).first()
    
    if not comment:
        return False
    
    # 检查权限：作者、版主或管理员可以删除
    if comment.user_id != user_id and not is_admin:
        return False
    
    comment.is_deleted = 1
    
    # 更新帖子的评论数
    post = db.query(Post).filter(Post.post_id == comment.post_id).first()
    if post and post.comment_count > 0:
        post.comment_count -= 1
        db.commit()
    
    db.commit()
    return True


def toggle_comment_like(db: Session, comment_id: int, user_id: int) -> Tuple[bool, int]:
    """切换评论点赞状态（简化版）"""
    comment = db.query(Comment).filter(
        Comment.comment_id == comment_id,
        Comment.is_deleted == 0
    ).first()
    
    if comment:
        comment.like_count += 1  # 简化实现，实际应该记录用户点赞状态
        db.commit()
        return True, comment.like_count
    return False, 0


def get_comment_replies(db: Session, parent_id: int) -> List[Comment]:
    """获取评论的回复列表"""
    return db.query(Comment).filter(
        Comment.parent_id == parent_id,
        Comment.is_deleted == 0
    ).order_by(Comment.created_at.asc()).all()
