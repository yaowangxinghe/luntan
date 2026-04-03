"""
评论 API 路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.comment_service import (
    create_comment,
    get_comment_by_id,
    update_comment,
    delete_comment,
    get_comments_by_post_id,
    toggle_comment_like,
    get_comment_replies,
)
from app.api.schemas import (
    CommentCreateRequest,
    CommentUpdateRequest,
    CommentResponse,
    CommentListResponse,
    SuccessResponse,
)
from app.api.deps import get_current_user
from app.models import User, Comment

router = APIRouter(prefix="/comments", tags=["评论"])


@router.post("", response_model=CommentResponse, summary="创建评论")
async def create_new_comment(
    request: CommentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建新评论"""
    try:
        comment = create_comment(
            db=db,
            post_id=request.post_id,
            user_id=current_user.user_id,
            content=request.content,
            parent_id=request.parent_id
        )
        
        return CommentResponse(
            comment_id=comment.comment_id,
            post_id=comment.post_id,
            user_id=comment.user_id,
            author_name=current_user.username,
            parent_id=comment.parent_id,
            content=comment.content,
            like_count=comment.like_count,
            created_at=comment.created_at
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/post/{post_id}", response_model=CommentListResponse, summary="获取帖子评论列表")
async def list_comments_by_post(
    post_id: int,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db)
):
    """获取指定帖子的评论列表（支持分页）"""
    comments, total = get_comments_by_post_id(
        db=db,
        post_id=post_id,
        page=page,
        page_size=page_size
    )
    
    items = []
    for comment in comments:
        # 获取回复数量
        reply_count = db.query(Comment).filter(
            Comment.parent_id == comment.comment_id,
            Comment.is_deleted == 0
        ).count()
        
        items.append({
            "comment_id": comment.comment_id,
            "post_id": comment.post_id,
            "user_id": comment.user_id,
            "author_name": comment.user.username if comment.user else None,
            "parent_id": comment.parent_id,
            "content": comment.content,
            "like_count": comment.like_count,
            "reply_count": reply_count,
            "created_at": comment.created_at
        })
    
    return CommentListResponse(
        code=200,
        message="success",
        data={
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    )


@router.get("/{comment_id}", response_model=CommentResponse, summary="获取评论详情")
async def get_comment(
    comment_id: int,
    db: Session = Depends(get_db)
):
    """获取评论详情（包含回复）"""
    comment = get_comment_by_id(db, comment_id)
    
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在"
        )
    
    # 获取回复列表
    replies = get_comment_replies(db, comment_id)
    reply_list = []
    for reply in replies:
        reply_list.append({
            "comment_id": reply.comment_id,
            "post_id": reply.post_id,
            "user_id": reply.user_id,
            "author_name": reply.user.username if reply.user else None,
            "parent_id": reply.parent_id,
            "content": reply.content,
            "like_count": reply.like_count,
            "created_at": reply.created_at
        })
    
    return CommentResponse(
        comment_id=comment.comment_id,
        post_id=comment.post_id,
        user_id=comment.user_id,
        author_name=comment.user.username if comment.user else None,
        parent_id=comment.parent_id,
        content=comment.content,
        like_count=comment.like_count,
        created_at=comment.created_at,
        replies=reply_list if reply_list else None
    )


@router.put("/{comment_id}", response_model=CommentResponse, summary="更新评论")
async def update_existing_comment(
    comment_id: int,
    request: CommentUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新评论（仅作者可更新）"""
    comment = update_comment(
        db=db,
        comment_id=comment_id,
        user_id=current_user.user_id,
        content=request.content
    )
    
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在或无权限修改"
        )
    
    return CommentResponse(
        comment_id=comment.comment_id,
        post_id=comment.post_id,
        user_id=comment.user_id,
        author_name=current_user.username,
        parent_id=comment.parent_id,
        content=comment.content,
        like_count=comment.like_count,
        created_at=comment.created_at
    )


@router.delete("/{comment_id}", response_model=SuccessResponse, summary="删除评论")
async def delete_existing_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除评论（软删除，仅作者、版主或管理员可删除）"""
    is_admin = current_user.username.startswith("admin")
    
    success = delete_comment(
        db=db,
        comment_id=comment_id,
        user_id=current_user.user_id,
        is_admin=is_admin
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在或无权限删除"
        )
    
    return SuccessResponse(
        code=200,
        message="删除成功"
    )


@router.post("/{comment_id}/like", response_model=SuccessResponse, summary="点赞评论")
async def like_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """点赞评论"""
    success, like_count = toggle_comment_like(db, comment_id, current_user.user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在"
        )
    
    return SuccessResponse(
        code=200,
        message="点赞成功",
        data={"like_count": like_count}
    )


@router.get("/{comment_id}/replies", response_model=CommentListResponse, summary="获取评论回复列表")
async def list_comment_replies(
    comment_id: int,
    db: Session = Depends(get_db)
):
    """获取指定评论的所有回复"""
    # 检查父评论是否存在
    parent_comment = get_comment_by_id(db, comment_id)
    if not parent_comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在"
        )
    
    replies = get_comment_replies(db, comment_id)
    
    items = []
    for reply in replies:
        items.append({
            "comment_id": reply.comment_id,
            "post_id": reply.post_id,
            "user_id": reply.user_id,
            "author_name": reply.user.username if reply.user else None,
            "parent_id": reply.parent_id,
            "content": reply.content,
            "like_count": reply.like_count,
            "created_at": reply.created_at
        })
    
    return CommentListResponse(
        code=200,
        message="success",
        data={
            "items": items,
            "total": len(items)
        }
    )
