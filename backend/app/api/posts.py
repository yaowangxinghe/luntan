"""
帖子管理 API 路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.post_service import (
    create_post,
    get_post_by_id,
    update_post,
    delete_post,
    get_post_list,
    increment_view_count,
    toggle_like,
    pin_post,
    set_essence,
    get_category_list,
)
from app.api.schemas import (
    PostCreateRequest,
    PostUpdateRequest,
    PostResponse,
    PostListResponse,
    PostListItem,
    CategoryListResponse,
    CategoryResponse,
    SuccessResponse,
)
from app.api.deps import get_current_user
from app.models import User, Post

router = APIRouter(prefix="/posts", tags=["帖子"])


@router.post("", response_model=PostResponse, summary="创建帖子")
async def create_new_post(
    request: PostCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建新帖子"""
    post = create_post(
        db=db,
        user_id=current_user.user_id,
        category_id=request.category_id,
        title=request.title,
        content=request.content,
        content_type=request.content_type
    )
    
    return PostResponse(
        post_id=post.post_id,
        user_id=post.user_id,
        category_id=post.category_id,
        title=post.title,
        content=post.content,
        content_type=post.content_type,
        view_count=post.view_count,
        like_count=post.like_count,
        comment_count=post.comment_count,
        is_pinned=bool(post.is_pinned),
        is_essence=bool(post.is_essence),
        created_at=post.created_at,
        updated_at=post.updated_at
    )


@router.get("", response_model=PostListResponse, summary="获取帖子列表")
async def list_posts(
    category_id: Optional[int] = Query(None, description="分类 ID"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    order_by: str = Query("created_at", description="排序字段"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    db: Session = Depends(get_db)
):
    """获取帖子列表（支持分页、筛选、搜索）"""
    posts, total = get_post_list(
        db=db,
        category_id=category_id,
        page=page,
        page_size=page_size,
        order_by=order_by,
        keyword=keyword
    )
    
    items = []
    for post in posts:
        items.append(PostListItem(
            post_id=post.post_id,
            user_id=post.user_id,
            category_id=post.category_id,
            category_name=post.category.name if post.category else None,
            author_name=post.user.username if post.user else None,
            title=post.title,
            view_count=post.view_count,
            like_count=post.like_count,
            comment_count=post.comment_count,
            is_pinned=bool(post.is_pinned),
            is_essence=bool(post.is_essence),
            created_at=post.created_at
        ))
    
    return PostListResponse(
        code=200,
        message="success",
        data={
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    )


@router.get("/{post_id}", response_model=PostResponse, summary="获取帖子详情")
async def get_post(
    post_id: int,
    db: Session = Depends(get_db)
):
    """获取帖子详情"""
    # 增加浏览次数
    increment_view_count(db, post_id)
    
    post = get_post_by_id(db, post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在"
        )
    
    return PostResponse(
        post_id=post.post_id,
        user_id=post.user_id,
        category_id=post.category_id,
        title=post.title,
        content=post.content,
        content_type=post.content_type,
        view_count=post.view_count,
        like_count=post.like_count,
        comment_count=post.comment_count,
        is_pinned=bool(post.is_pinned),
        is_essence=bool(post.is_essence),
        created_at=post.created_at,
        updated_at=post.updated_at
    )


@router.put("/{post_id}", response_model=PostResponse, summary="更新帖子")
async def update_existing_post(
    post_id: int,
    request: PostUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新帖子（仅作者可更新）"""
    post = update_post(
        db=db,
        post_id=post_id,
        user_id=current_user.user_id,
        title=request.title,
        content=request.content
    )
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在或无权限修改"
        )
    
    return PostResponse(
        post_id=post.post_id,
        user_id=post.user_id,
        category_id=post.category_id,
        title=post.title,
        content=post.content,
        content_type=post.content_type,
        view_count=post.view_count,
        like_count=post.like_count,
        comment_count=post.comment_count,
        is_pinned=bool(post.is_pinned),
        is_essence=bool(post.is_essence),
        created_at=post.created_at,
        updated_at=post.updated_at
    )


@router.delete("/{post_id}", response_model=SuccessResponse, summary="删除帖子")
async def delete_existing_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除帖子（软删除，仅作者、版主或管理员可删除）"""
    # 检查是否为管理员（简化实现）
    is_admin = current_user.username.startswith("admin")
    
    success = delete_post(
        db=db,
        post_id=post_id,
        user_id=current_user.user_id,
        is_admin=is_admin
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在或无权限删除"
        )
    
    return SuccessResponse(
        code=200,
        message="删除成功"
    )


@router.post("/{post_id}/like", response_model=SuccessResponse, summary="点赞帖子")
async def like_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """点赞帖子"""
    success, like_count = toggle_like(db, post_id, current_user.user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在"
        )
    
    return SuccessResponse(
        code=200,
        message="点赞成功",
        data={"like_count": like_count}
    )


@router.put("/{post_id}/pin", response_model=SuccessResponse, summary="置顶/取消置顶帖子")
async def pin_existing_post(
    post_id: int,
    is_pinned: bool = Query(..., description="是否置顶"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """置顶或取消置顶帖子（需要管理员权限）"""
    is_admin = current_user.username.startswith("admin")
    
    post = pin_post(
        db=db,
        post_id=post_id,
        is_pinned=is_pinned,
        operator_id=current_user.user_id,
        is_admin=is_admin
    )
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在或无权限操作"
        )
    
    return SuccessResponse(
        code=200,
        message="操作成功"
    )


@router.put("/{post_id}/essence", response_model=SuccessResponse, summary="设为精华/取消精华")
async def set_post_essence(
    post_id: int,
    is_essence: bool = Query(..., description="是否精华"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """设为精华或取消精华（需要管理员权限）"""
    is_admin = current_user.username.startswith("admin")
    
    post = set_essence(
        db=db,
        post_id=post_id,
        is_essence=is_essence,
        operator_id=current_user.user_id,
        is_admin=is_admin
    )
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在或无权限操作"
        )
    
    return SuccessResponse(
        code=200,
        message="操作成功"
    )


@router.get("/categories/list", response_model=CategoryListResponse, summary="获取分类列表")
async def list_categories(db: Session = Depends(get_db)):
    """获取所有启用的分类"""
    categories = get_category_list(db)
    
    data = [
        CategoryResponse(
            category_id=cat.category_id,
            name=cat.name,
            description=cat.description,
            parent_id=cat.parent_id,
            sort_order=cat.sort_order,
            icon=cat.icon
        )
        for cat in categories
    ]
    
    return CategoryListResponse(
        code=200,
        message="success",
        data=data
    )
