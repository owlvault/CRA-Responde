"""Notification routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Optional
from datetime import datetime, timezone
import uuid
import logging

router = APIRouter(prefix="/notifications", tags=["Notifications"])
logger = logging.getLogger(__name__)


class NotificationModel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    type: str  # "assignment", "system", "feedback"
    title: str
    message: str
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: Optional[Dict] = None


async def create_notification(db, user_id: str, type: str, title: str, message: str, data: Dict = None):
    """Helper to create a notification"""
    notification = NotificationModel(
        user_id=user_id,
        type=type,
        title=title,
        message=message,
        data=data
    )
    
    notif_dict = notification.model_dump()
    notif_dict['created_at'] = notif_dict['created_at'].isoformat()
    await db.notifications.insert_one(notif_dict)
    
    return notification


async def send_email_notification(email: str, subject: str, body: str):
    """Send email notification (placeholder - integrate with email service)"""
    # TODO: Integrate with email service (SendGrid, etc.)
    logger.info(f"Email notification to {email}: {subject}")
    pass


def setup_notification_routes(db, get_current_user):
    """Setup notification routes with dependencies"""
    
    @router.get("")
    async def get_notifications(current_user: Dict = Depends(get_current_user)):
        """Get notifications for current user"""
        notifications = await db.notifications.find(
            {"user_id": current_user['id']},
            {"_id": 0}
        ).sort("created_at", -1).limit(50).to_list(50)
        
        unread_count = await db.notifications.count_documents(
            {"user_id": current_user['id'], "read": False}
        )
        
        return {
            "notifications": notifications,
            "unread_count": unread_count
        }

    @router.put("/{notification_id}/read")
    async def mark_notification_read(notification_id: str, current_user: Dict = Depends(get_current_user)):
        """Mark a notification as read"""
        result = await db.notifications.update_one(
            {"id": notification_id, "user_id": current_user['id']},
            {"$set": {"read": True}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Notificación no encontrada")
        
        return {"message": "Notificación marcada como leída"}

    @router.put("/read-all")
    async def mark_all_notifications_read(current_user: Dict = Depends(get_current_user)):
        """Mark all notifications as read"""
        result = await db.notifications.update_many(
            {"user_id": current_user['id'], "read": False},
            {"$set": {"read": True}}
        )
        
        return {"message": f"{result.modified_count} notificaciones marcadas como leídas"}
    
    return router
