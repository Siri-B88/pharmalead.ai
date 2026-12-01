from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy.orm import Session

from database import get_db
from models import Notification, User
from permissions import require_roles


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"]
)


# Retrieve representative notifications

@router.get("/")
def get_notifications(

    skip: int = Query(default=0, ge=0),

    limit: int = Query(default=50, ge=1, le=100),

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("representative")
    )

):

    query = db.query(Notification).filter(

        Notification.organization_id == user.organization_id,

        Notification.recipient_user_id == user.id

    )

    unread_count = query.filter(
        Notification.read_at.is_(None)
    ).count()

    notifications = query.order_by(

        Notification.created_at.desc(),

        Notification.id.desc()

    ).offset(skip).limit(limit).all()

    return {

        "unread_count": unread_count,

        "notifications": [

            {
                "id": item.id,
                "lead_id": item.lead_id,
                "type": item.notification_type,
                "title": item.title,
                "message": item.message,
                "is_read": item.read_at is not None,
                "created_at": item.created_at
            }

            for item in notifications

        ]

    }


# Mark a single notification as read

@router.patch("/{notification_id}/read")
def mark_notification_read(

    notification_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("representative")
    )

):

    notification = db.query(Notification).filter(

        Notification.id == notification_id,

        Notification.organization_id == user.organization_id,

        Notification.recipient_user_id == user.id

    ).with_for_update().first()

    if notification is None:

        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    if notification.read_at is None:

        notification.read_at = datetime.now(timezone.utc)

        db.commit()

    return {
        "message": "Notification marked as read",
        "notification_id": notification_id
    }


# Mark all current notifications as read

@router.post("/read-all")
def mark_all_notifications_read(

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("representative")
    )

):

    updated = db.query(Notification).filter(

        Notification.organization_id == user.organization_id,

        Notification.recipient_user_id == user.id,

        Notification.read_at.is_(None)

    ).update(

        {
            Notification.read_at: datetime.now(timezone.utc)
        },

        synchronize_session=False

    )

    db.commit()

    return {
        "message": "All notifications marked as read",
        "updated": updated
    }