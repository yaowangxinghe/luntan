"""
用户服务模块
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from jose import jwt
from passlib.context import CryptContext
import ldap3
from sqlalchemy.orm import Session

from config.settings import settings
from app.models import User, UserRole


# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希"""
    return pwd_context.hash(password)


def authenticate_ldap_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """通过 LDAP 认证用户"""
    try:
        # 连接 LDAP 服务器
        server = ldap3.Server(settings.LDAP_SERVER, get_info=ldap3.ALL)
        conn = ldap3.Connection(
            server,
            user=settings.LDAP_BIND_DN,
            password=settings.LDAP_BIND_PASSWORD,
            authentication=ldap3.SIMPLE
        )
        
        if not conn.bind():
            return None
        
        # 搜索用户
        search_filter = f"(sAMAccountName={username})"
        conn.search(
            settings.LDAP_USER_SEARCH_BASE,
            search_filter,
            attributes=['sAMAccountName', 'mail', 'displayName', 'department']
        )
        
        if len(conn.entries) == 0:
            return None
        
        user_entry = conn.entries[0]
        
        # 尝试用用户凭据绑定
        user_dn = user_entry.entry_dn
        user_conn = ldap3.Connection(
            server,
            user=user_dn,
            password=password,
            authentication=ldap3.SIMPLE
        )
        
        if not user_conn.bind():
            return None
        
        # 认证成功，返回用户信息
        return {
            "username": str(user_entry.sAMAccountName),
            "email": str(user_entry.mail) if hasattr(user_entry, 'mail') else f"{username}@company.com",
            "display_name": str(user_entry.displayName) if hasattr(user_entry, 'displayName') else username,
            "department": str(user_entry.department) if hasattr(user_entry, 'department') else None,
            "is_ldap_user": True
        }
        
    except Exception as e:
        print(f"LDAP 认证失败：{e}")
        return None


def create_or_update_user(db: Session, user_data: Dict[str, Any]) -> User:
    """创建或更新用户"""
    user = db.query(User).filter(User.username == user_data["username"]).first()
    
    if user:
        # 更新用户信息
        user.email = user_data.get("email", user.email)
        user.display_name = user_data.get("display_name", user.display_name)
        user.department = user_data.get("department", user.department)
        user.last_login_at = datetime.utcnow()
    else:
        # 创建新用户
        user = User(
            username=user_data["username"],
            email=user_data.get("email", ""),
            display_name=user_data.get("display_name"),
            department=user_data.get("department"),
            is_ldap_user=user_data.get("is_ldap_user", False),
            last_login_at=datetime.utcnow()
        )
        db.add(user)
    
    db.commit()
    db.refresh(user)
    return user


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """创建 JWT 访问令牌"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """解码 JWT 访问令牌"""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except Exception:
        return None


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """根据 ID 获取用户"""
    return db.query(User).filter(User.user_id == user_id).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """根据用户名获取用户"""
    return db.query(User).filter(User.username == username).first()


def get_user_roles_and_permissions(user: User) -> Dict[str, List[str]]:
    """获取用户角色和权限"""
    roles = ["user"]
    permissions = ["post:create", "post:edit_own", "post:delete_own", "comment:create"]
    
    # 这里可以根据实际业务逻辑添加更多角色和权限
    # 示例：如果是版主
    # if user.is_moderator:
    #     roles.append("moderator")
    #     permissions.extend(["post:delete_any", "post:pin", "post:essence"])
    
    # 如果是管理员
    # if user.is_admin:
    #     roles.append("admin")
    #     permissions.extend(["user:manage", "category:manage", "system:config"])
    
    return {"roles": roles, "permissions": permissions}
