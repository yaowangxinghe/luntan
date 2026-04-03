"""
WebSocket 通知 API 路由
"""
import json
from typing import Optional
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.api.deps import get_current_user
from app.models import User
from app.services.notification_service import (
    NotificationService,
    get_user_notifications,
    mark_notification_as_read,
    mark_all_notifications_as_read,
    get_unread_count,
)
from config.settings import settings

router = APIRouter(prefix="/ws", tags=["WebSocket"])


class ConnectionManager:
    """WebSocket 连接管理器"""
    
    def __init__(self):
        # {user_id: [WebSocket connections]}
        self.active_connections: dict[int, list[WebSocket]] = {}
        
    async def connect(self, websocket: WebSocket, user_id: int):
        """接受 WebSocket 连接"""
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        
    def disconnect(self, websocket: WebSocket, user_id: int):
        """断开 WebSocket 连接"""
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                
    async def send_personal_message(self, message: dict, user_id: int):
        """向指定用户发送消息"""
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    print(f"发送消息失败：{e}")
                    
    async def broadcast(self, message: dict):
        """广播消息给所有连接"""
        for connections in self.active_connections.values():
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    print(f"广播消息失败：{e}")


# 全局连接管理器
manager = ConnectionManager()


@router.websocket("/notifications")
async def websocket_notifications(
    websocket: WebSocket,
    token: str = Query(..., description="JWT Token"),
    db: Session = Depends(get_db)
):
    """
    WebSocket 通知连接
    
    客户端连接示例:
    ws://localhost:8000/api/v1/ws/notifications?token=<your_jwt_token>
    """
    # 验证用户（简化实现，实际应该验证 JWT token）
    # 这里为了演示，假设 token 中包含 user_id
    # 实际应该使用 decode_access_token 解析 token
    from app.services.user_service import decode_access_token
    
    payload = decode_access_token(token)
    if not payload:
        await websocket.close(code=4001, reason="Invalid token")
        return
        
    user_id = payload.get("sub")
    if not user_id:
        await websocket.close(code=4002, reason="Missing user_id")
        return
        
    # 验证用户是否存在
    user = db.query(User).filter(User.user_id == user_id, User.is_active == True).first()
    if not user:
        await websocket.close(code=4003, reason="User not found or inactive")
        return
        
    # 建立连接
    await manager.connect(websocket, user_id)
    
    # 发送欢迎消息
    await manager.send_personal_message({
        "type": "system",
        "content": "连接成功",
        "unread_count": get_unread_count(db, user_id)
    }, user_id)
    
    try:
        while True:
            # 接收客户端消息（心跳等）
            data = await websocket.receive_text()
            
            # 处理客户端消息
            try:
                message = json.loads(data)
                msg_type = message.get("type")
                
                if msg_type == "ping":
                    await websocket.send_json({"type": "pong"})
                    
                elif msg_type == "mark_read":
                    notification_id = message.get("notification_id")
                    if notification_id:
                        mark_notification_as_read(db, notification_id, user_id)
                        
                elif msg_type == "mark_all_read":
                    mark_all_notifications_as_read(db, user_id)
                    await manager.send_personal_message({
                        "type": "system",
                        "content": "所有通知已标记为已读"
                    }, user_id)
                    
            except json.JSONDecodeError:
                pass
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
        print(f"用户 {user_id} 断开 WebSocket 连接")
        

@router.get("/notifications", summary="获取通知列表")
async def get_notifications(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    is_read: Optional[bool] = Query(None, description="是否已读"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户通知列表"""
    notifications, total = get_user_notifications(
        db=db,
        user_id=current_user.user_id,
        page=page,
        page_size=page_size,
        is_read=is_read
    )
    
    items = [
        {
            "notification_id": n.notification_id,
            "user_id": n.user_id,
            "type": n.type,
            "title": n.title,
            "content": n.content,
            "related_id": n.related_id,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat()
        }
        for n in notifications
    ]
    
    return {
        "code": 200,
        "message": "success",
        "data": {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "unread_count": get_unread_count(db, current_user.user_id)
        }
    }


@router.post("/notifications/mark-read", summary="标记通知为已读")
async def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """标记指定通知为已读"""
    success = mark_notification_as_read(db, notification_id, current_user.user_id)
    
    if not success:
        return {
            "code": 404,
            "message": "通知不存在"
        }
        
    return {
        "code": 200,
        "message": "操作成功",
        "data": {
            "unread_count": get_unread_count(db, current_user.user_id)
        }
    }


@router.post("/notifications/mark-all-read", summary="标记所有通知为已读")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """标记所有通知为已读"""
    count = mark_all_notifications_as_read(db, current_user.user_id)
    
    return {
        "code": 200,
        "message": "操作成功",
        "data": {
            "marked_count": count,
            "unread_count": 0
        }
    }


@router.get("/notifications/unread-count", summary="获取未读通知数量")
async def get_unread_notification_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取未读通知数量"""
    count = get_unread_count(db, current_user.user_id)
    
    return {
        "code": 200,
        "message": "success",
        "data": {
            "unread_count": count
        }
    }
