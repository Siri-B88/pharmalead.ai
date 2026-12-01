from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy.orm import Session

from database import get_db

from models import (
    Lead,
    LeadActivity,
    Representative,
    Organization,
    User
)

from permissions import require_roles


router = APIRouter(
    prefix="/crm",
    tags=["CRM and Customer Interactions"]
)


# ==================================================
# 1. ACTIVITY REQUEST SCHEMA
# ==================================================

class ActivityCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    activity_type: Literal[
        "internal_note",
        "call",
        "email",
        "meeting",
        "demo",
        "quotation",
        "negotiation"
    ]

    subject: str = Field(
        min_length=3,
        max_length=200
    )

    description: str = Field(
        min_length=3,
        max_length=2000
    )


# ==================================================
# 2. VALIDATE CUSTOMER ACCESS
# ==================================================

def get_accessible_lead(
    db,
    lead_id,
    user,
    lock=False
):

    query = db.query(Lead).filter(
        Lead.id == lead_id,
        Lead.organization_id == user.organization_id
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

    elif user.role != "manager":

        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    if lock:
        query = query.with_for_update()

    lead = query.first()

    if lead is None:

        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return lead


# ==================================================
# 3. CONVERT ACTIVITY TO RESPONSE
# ==================================================

def activity_response(activity):

    return {
        "id": activity.id,
        "lead_id": activity.lead_id,
        "created_by": activity.created_by,
        "activity_type": activity.activity_type,
        "subject": activity.subject,
        "description": activity.description,
        "created_at": activity.created_at
    }


# ==================================================
# 4. RECORD CUSTOMER ACTIVITY
# ==================================================

@router.post(
    "/leads/{lead_id}/activities",
    status_code=201
)
def create_activity(
    lead_id: int,

    payload: ActivityCreate,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    try:

        # Use the same organization lock as assignment.

        organization = db.query(Organization).filter(
            Organization.id == user.organization_id
        ).with_for_update().first()

        if organization is None or not organization.is_active:
            raise HTTPException(
                status_code=403,
                detail="Organization unavailable"
            )

        lead = get_accessible_lead(
            db,
            lead_id,
            user,
            lock=True
        )

        # Only active assigned leads can receive activities.

        if (
            lead.assigned_representative_id is None
            or lead.status not in (
                "assigned",
                "contacted",
                "opportunity"
            )
        ):

            raise HTTPException(
                status_code=409,
                detail="Lead is not eligible for CRM activity"
            )

        # Require recorded consent for customer-facing activities.

        if (
            payload.activity_type != "internal_note"
            and lead.consent_status != "granted"
        ):

            raise HTTPException(
                status_code=409,
                detail="Customer consent has not been granted"
            )

        activity = LeadActivity(

            organization_id=user.organization_id,

            lead_id=lead.id,

            created_by=user.id,

            activity_type=payload.activity_type,

            subject=payload.subject,

            description=payload.description

        )

        db.add(activity)

        db.commit()

        db.refresh(activity)

        return {
            "message": "Activity recorded successfully",
            "activity": activity_response(activity)
        }

    except Exception:

        db.rollback()
        raise


# ==================================================
# 5. GET CUSTOMER ACTIVITY TIMELINE
# ==================================================

@router.get("/leads/{lead_id}/activities")
def get_lead_activities(
    lead_id: int,

    skip: int = Query(default=0, ge=0),

    limit: int = Query(default=50, ge=1, le=100),

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    lead = get_accessible_lead(
        db,
        lead_id,
        user
    )

    query = db.query(LeadActivity).filter(

        LeadActivity.lead_id == lead.id,

        LeadActivity.organization_id
        == user.organization_id

    )

    total = query.count()

    activities = query.order_by(

        LeadActivity.created_at.desc(),

        LeadActivity.id.desc()

    ).offset(skip).limit(limit).all()

    return {

        "lead_id": lead.id,

        "company_name": lead.company_name,

        "total_activities": total,

        "activities": [
            activity_response(activity)
            for activity in activities
        ]

    }