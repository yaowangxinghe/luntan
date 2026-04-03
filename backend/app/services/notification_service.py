"""
通知服务模块 - WebSocket + Redis Pub/Sub
"""
import json
import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import redis.asyncio as redis
from sqlalchemy.orm import Session

from app.models import Notification, User


class NotificationService:
    """通知服务类"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        self.redis_url = redis_url
        self.redis_client: Optional[redis.Redis] = None
        self.pubsub = None
        
    async def connect(self):
        """连接 Redis"""
        self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
        
    async def disconnect(self):
        """断开 Redis 连接"""
        if self.redis_client:
            await self.redis_client.close()
            
    async def publish_notification(self, user_id: int, notification_data: dict):
        """发布通知到 Redis Pub/Sub"""
        if not self.redis_client:
            await self.connect()
            
        channel = f"user:{user_id}:notifications"
        message = json.dumps({
            **notification_data,
            "timestamp": datetime.utcnow().isoformat()
        })
        await self.redis_client.publish(channel, message)
        
    async def subscribe_notifications(self, user_id: int):
        """订阅用户通知频道"""
        if not self.redis_client:
            await self.connect()
            
        channel = f"user:{user_id}:notifications"
        self.pubsub = self.redis_client.pubsub()
        await self.pubsub.subscribe(channel)
        return self.pubsub
        
    async def unsubscribe_notifications(self, user_id: int):
        """取消订阅用户通知频道"""
        if self.pubsub:
            channel = f"user:{user_id}:notifications"
            await self.pubsub.unsubscribe(channel)
            await self.pubsub.close()
            self.pubsub = None


def create_notification(
    db: Session,
    user_id: int,
    notification_type: str,
    title: str,
    content: str,
    related_id: Optional[int] = None
) -> Notification:
    """创建通知记录"""
    notification = Notification(
        user_id=user_id,
        type=notification_type,
        title=title,
        content=content,
        related_id=related_id
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


def get_user_notifications(
    db: Session,
    user_id: int,
    page: int = 1,
    page_size: int = 20,
    is_read: Optional[bool] = None
) -> tuple:
    """获取用户通知列表"""
    from sqlalchemy import desc
    
    query = db.query(Notification).filter(Notification.user_id == user_id)
    
    if is_read is not None:
        query = query.filter(Notification.is_read == is_read)
    
    total = query.count()
    notifications = query.order_by(desc(Notification.created_at))\
        .offset((page - 1) * page_size)\
        .limit(page_size)\
        .all()
    
    return notifications, total


def mark_notification_as_read(db: Session, notification_id: int, user_id: int) -> bool:
    """标记通知为已读"""
    notification = db.query(Notification).filter(
        Notification.notification_id == notification_id,
        Notification.user_id == user_id
    ).first()
    
    if notification:
        notification.is_read = True
        db.commit()
        return True
    return False


def mark_all_notifications_as_read(db: Session, user_id: int) -> int:
    """标记所有通知为已读"""
    result = db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.is_read == False
    ).update({"is_read": True})
    db.commit()
    return result


def get_unread_count(db: Session, user_id: int) -> int:
    """获取未读通知数量"""
    return db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.is_read == False
    ).count()


async def send_webhook_notification(webhook_url: str, message: dict):
    """发送 Webhook 通知（企业微信/钉钉）"""
    import aiohttp
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=message) as response:
                if response.status == 200:
                    return True
                return False
    except Exception as e:
        print(f"Webhook 通知发送失败：{e}")
        return False
