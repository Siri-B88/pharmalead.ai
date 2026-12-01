from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    AwareDatetime
)

from sqlalchemy import or_
from sqlalchemy.orm import Session

from database import get_db

from models import (
    FollowUpTask,
    Lead,
    LeadActivity,
    Representative,
    User
)

from permissions import require_roles

from crm import get_accessible_lead

from lead_lifecycle import lock_organization


router = APIRouter(
    prefix="/follow-ups",
    tags=["Follow-up Tasks and Reminders"]
)


ACTIVE_LEAD_STATUSES = [
    "assigned",
    "contacted",
    "opportunity"
]


# ==================================================
# 1. REQUEST SCHEMAS
# ==================================================

class FollowUpCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    title: str = Field(
        min_length=3,
        max_length=200
    )

    description: str | None = Field(
        default=None,
        max_length=2000
    )

    task_type: Literal[
        "internal_review",
        "call",
        "email",
        "meeting",
        "demo",
        "quotation"
    ]

    due_at: AwareDatetime


class TaskResolution(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    status: Literal[
        "completed",
        "cancelled"
    ]

    reason: str = Field(
        min_length=3,
        max_length=500
    )


# ==================================================
# 2. CHECK TASK ELIGIBILITY
# ==================================================

def get_blocked_reason(lead, task_type):

    if lead.assigned_representative_id is None:
        return "Lead is not assigned"

    if lead.status not in ACTIVE_LEAD_STATUSES:
        return "Lead is not active"

    if (
        task_type != "internal_review"
        and lead.consent_status != "granted"
    ):
        return "Customer consent has not been granted"

    return None


# ==================================================
# 3. TASK TIMING CLASSIFICATION
# ==================================================

def calculate_timing(task, now):

    if task.status != "pending":
        return task.status

    if task.due_at <= now:
        return "overdue"

    if task.due_at <= now + timedelta(hours=24):
        return "due_soon"

    return "upcoming"


# ==================================================
# 4. BUILD TASK RESPONSE
# ==================================================

def task_response(task, lead, now):

    return {
        "id": task.id,
        "lead_id": lead.id,
        "company_name": lead.company_name,
        "representative_id":
            lead.assigned_representative_id,

        "title": task.title,
        "description": task.description,
        "task_type": task.task_type,

        "due_at": task.due_at,
        "status": task.status,

        "timing": calculate_timing(task, now),

        "priority": lead.priority,

        "blocked_reason": (
            get_blocked_reason(lead, task.task_type)
            if task.status == "pending"
            else None
        ),

        "created_at": task.created_at,
        "resolved_at": task.resolved_at,
        "resolution_note": task.resolution_note
    }


# ==================================================
# 5. ACCESS-CONTROLLED TASK QUERY
# ==================================================

def accessible_task_query(db, user):

    query = db.query(
        FollowUpTask,
        Lead
    ).join(
        Lead,
        FollowUpTask.lead_id == Lead.id
    ).filter(
        FollowUpTask.organization_id
        == user.organization_id,

        Lead.organization_id
        == user.organization_id
    )

    if user.role == "representative":

        representative = db.query(
            Representative
        ).filter(
            Representative.user_id == user.id
        ).first()

        if representative is None:
            raise HTTPException(
                status_code=404,
                detail="Representative profile not found"
            )

        query = query.filter(
            Lead.assigned_representative_id
            == representative.id,

            Lead.consent_status.notin_(
                ["denied", "revoked"]
            )
        )

    return query


# ==================================================
# 6. CREATE FOLLOW-UP TASK
# ==================================================

@router.post("/lead/{lead_id}", status_code=201)
def create_follow_up(
    lead_id: int,

    payload: FollowUpCreate,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    try:

        lock_organization(db, user)

        lead = get_accessible_lead(
            db,
            lead_id,
            user,
            lock=True
        )

        blocked = get_blocked_reason(
            lead,
            payload.task_type
        )

        if blocked:
            raise HTTPException(
                status_code=409,
                detail=blocked
            )

        task = FollowUpTask(
            organization_id=user.organization_id,
            lead_id=lead.id,
            created_by=user.id,

            title=payload.title,
            description=payload.description,
            task_type=payload.task_type,

            due_at=payload.due_at.astimezone(
                timezone.utc
            ),

            status="pending"
        )

        db.add(task)
        db.flush()
        db.refresh(task)

        response = task_response(
            task,
            lead,
            datetime.now(timezone.utc)
        )

        db.commit()

        return {
            "message": "Follow-up task created",
            "task": response
        }

    except Exception:
        db.rollback()
        raise


# ==================================================
# 7. RETRIEVE FOLLOW-UP TASKS
# ==================================================

@router.get("/")
def get_follow_ups(

    lead_id: int | None = Query(default=None, gt=0),

    status: Literal[
        "pending",
        "completed",
        "cancelled"
    ] | None = None,

    skip: int = Query(default=0, ge=0),

    limit: int = Query(default=50, ge=1, le=200),

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    query = accessible_task_query(db, user)

    if lead_id is not None:

        query = query.filter(
            FollowUpTask.lead_id == lead_id
        )

    if status is not None:

        query = query.filter(
            FollowUpTask.status == status
        )

    total = query.count()

    records = query.order_by(
        FollowUpTask.due_at.asc(),
        FollowUpTask.id.asc()
    ).offset(skip).limit(limit).all()

    now = datetime.now(timezone.utc)

    return {
        "total": total,

        "tasks": [
            task_response(task, lead, now)
            for task, lead in records
        ]
    }


# ==================================================
# 8. UPCOMING AND OVERDUE REMINDERS
# ==================================================

@router.get("/reminders")
def get_reminders(

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    now = datetime.now(timezone.utc)

    deadline = now + timedelta(hours=24)

    query = accessible_task_query(
        db,
        user
    ).filter(

        FollowUpTask.status == "pending",

        FollowUpTask.due_at <= deadline,

        Lead.status.in_(ACTIVE_LEAD_STATUSES),

        Lead.assigned_representative_id.is_not(None),

        or_(
            FollowUpTask.task_type == "internal_review",
            Lead.consent_status == "granted"
        )
    )

    overdue_count = query.filter(
        FollowUpTask.due_at <= now
    ).count()

    due_soon_count = query.filter(
        FollowUpTask.due_at > now
    ).count()

    records = query.order_by(
        FollowUpTask.due_at.asc(),
        FollowUpTask.id.asc()
    ).limit(100).all()

    return {
        "overdue_count": overdue_count,
        "due_soon_count": due_soon_count,
        "total_reminders":
            overdue_count + due_soon_count,

        "reminders": [
            task_response(task, lead, now)
            for task, lead in records
        ]
    }


# ==================================================
# 9. COMPLETE OR CANCEL FOLLOW-UP
# ==================================================

@router.patch("/{task_id}/resolve")
def resolve_follow_up(
    task_id: int,

    payload: TaskResolution,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    try:

        lock_organization(db, user)

        record = accessible_task_query(
            db,
            user
        ).filter(
            FollowUpTask.id == task_id
        ).first()

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Task not found"
            )

        task, lead = record

        lead = get_accessible_lead(
            db,
            lead.id,
            user,
            lock=True
        )

        if task.status != "pending":
            raise HTTPException(
                status_code=409,
                detail="Task is already resolved"
            )

        if payload.status == "completed":

            blocked = get_blocked_reason(
                lead,
                task.task_type
            )

            if blocked:
                raise HTTPException(
                    status_code=409,
                    detail=blocked
                )

        task.status = payload.status

        task.resolved_at = datetime.now(timezone.utc)

        task.resolved_by = user.id

        task.resolution_note = payload.reason

        # Record task resolution in CRM history.

        db.add(
            LeadActivity(
                organization_id=user.organization_id,
                lead_id=lead.id,
                created_by=user.id,

                activity_type="internal_note",

                subject="Follow-up task resolved",

                description=(
                    f"Task ID: {task.id}. "
                    f"Status: {task.status}. "
                    f"Reason: {payload.reason}"
                )
            )
        )

        response = task_response(
            task,
            lead,
            datetime.now(timezone.utc)
        )

        db.commit()

        return {
            "message": "Follow-up task updated",
            "task": response
        }

    except Exception:
        db.rollback()
        raise