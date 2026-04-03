"""
用户认证 API 路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from app.db import get_db
from app.services.user_service import (
    authenticate_ldap_user,
    create_or_update_user,
    create_access_token,
    get_user_roles_and_permissions,
)
from app.api.schemas import (
    UserLoginRequest,
    LoginResponse,
    LoginResponseData,
    UserInfo,
    UserRolesAndPermissions,
    SuccessResponse,
)
from app.api.deps import get_current_user
from app.models import User

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=LoginResponse, summary="用户登录")
async def login(request: UserLoginRequest, db: Session = Depends(get_db)):
    """
    用户登录接口
    
    - 支持 LDAP/AD 域认证
    - 返回 JWT Token 和用户信息
    """
    # LDAP 认证
    user_data = authenticate_ldap_user(request.username, request.password)
    
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    # 创建或更新用户
    user = create_or_update_user(db, user_data)
    
    # 生成 JWT Token
    access_token = create_access_token(
        data={"sub": user.user_id, "username": user.username}
    )
    
    # 获取用户角色和权限
    roles_and_permissions = get_user_roles_and_permissions(user)
    
    return LoginResponse(
        code=200,
        message="登录成功",
        data=LoginResponseData(
            token=access_token,
            user_info=UserInfo(
                user_id=user.user_id,
                username=user.username,
                display_name=user.display_name,
                email=user.email,
                avatar_url=user.avatar_url,
                department=user.department,
                is_active=user.is_active,
                created_at=user.created_at
            ),
            roles_and_permissions=UserRolesAndPermissions(
                roles=roles_and_permissions["roles"],
                permissions=roles_and_permissions["permissions"]
            )
        )
    )


@router.get("/me", response_model=SuccessResponse, summary="获取当前用户信息")
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户的信息"""
    roles_and_permissions = get_user_roles_and_permissions(current_user)
    
    return SuccessResponse(
        code=200,
        message="success",
        data={
            "user": {
                "user_id": current_user.user_id,
                "username": current_user.username,
                "display_name": current_user.display_name,
                "email": current_user.email,
                "avatar_url": current_user.avatar_url,
                "department": current_user.department,
                "is_active": current_user.is_active,
                "created_at": current_user.created_at,
                "last_login_at": current_user.last_login_at
            },
            "roles_and_permissions": roles_and_permissions
        }
    )


@router.post("/logout", response_model=SuccessResponse, summary="用户登出")
async def logout(current_user: User = Depends(get_current_user)):
    """
    用户登出
    
    注意：由于 JWT 是无状态的，这里只是客户端删除 token
    如需实现真正的登出，需要将 token 加入黑名单（可使用 Redis）
    """
    # TODO: 将 token 加入 Redis 黑名单
    return SuccessResponse(
        code=200,
        message="登出成功"
    )
