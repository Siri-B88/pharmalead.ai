from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy.orm import Session

from database import get_db

from models import (
    Lead,
    LeadActivity,
    ConsentHistory,
    Organization,
    User
)

from permissions import require_roles

from crm import get_accessible_lead


router = APIRouter(
    prefix="/lifecycle",
    tags=["Consent and Lead Lifecycle"]
)


# ==================================================
# 1. CONSENT REQUEST SCHEMA
# ==================================================

class ConsentUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    consent_status: Literal[
        "granted",
        "denied",
        "revoked"
    ]

    evidence_reference: str = Field(
        min_length=5,
        max_length=500
    )

    reason: str = Field(
        min_length=5,
        max_length=500
    )


# ==================================================
# 2. ORGANIZATION LOCK
# ==================================================

def lock_organization(db, user):

    organization = db.query(Organization).filter(
        Organization.id == user.organization_id
    ).with_for_update().first()

    if organization is None or not organization.is_active:

        raise HTTPException(
            status_code=403,
            detail="Organization unavailable"
        )


# ==================================================
# 3. UPDATE CUSTOMER CONSENT
# ==================================================

@router.patch("/leads/{lead_id}/consent")
def update_consent(
    lead_id: int,

    payload: ConsentUpdate,

    db: Session = Depends(get_db),

    user: User = Depends(require_roles("manager"))
):

    try:

        lock_organization(db, user)

        lead = get_accessible_lead(
            db,
            lead_id,
            user,
            lock=True
        )

        previous_status = lead.consent_status

        new_status = payload.consent_status

        if previous_status == new_status:

            raise HTTPException(
                status_code=409,
                detail="Consent already has this status"
            )

        if (
            new_status == "revoked"
            and previous_status != "granted"
        ):

            raise HTTPException(
                status_code=409,
                detail="Only granted consent can be revoked"
            )

        if (
            previous_status == "granted"
            and new_status == "denied"
        ):

            raise HTTPException(
                status_code=409,
                detail="Use revoked for withdrawal of consent"
            )

        lead.consent_status = new_status

        history = ConsentHistory(

            organization_id=user.organization_id,

            lead_id=lead.id,

            changed_by=user.id,

            previous_status=previous_status,

            new_status=new_status,

            evidence_reference=payload.evidence_reference,

            reason=payload.reason

        )

        db.add(history)

        response = {
            "message": "Customer consent updated",
            "lead_id": lead.id,
            "company_name": lead.company_name,
            "previous_status": previous_status,
            "consent_status": new_status
        }

        db.commit()

        return response

    except Exception:

        db.rollback()
        raise


# ==================================================
# 4. RETRIEVE CONSENT HISTORY
# ==================================================

@router.get("/leads/{lead_id}/consent-history")
def get_consent_history(
    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(require_roles("manager"))
):

    lead = get_accessible_lead(
        db,
        lead_id,
        user
    )

    records = db.query(ConsentHistory).filter(

        ConsentHistory.organization_id
        == user.organization_id,

        ConsentHistory.lead_id == lead.id

    ).order_by(

        ConsentHistory.created_at.desc(),

        ConsentHistory.id.desc()

    ).all()

    return {

        "lead_id": lead.id,

        "company_name": lead.company_name,

        "current_consent": lead.consent_status,

        "history": [

            {
                "id": record.id,

                "previous_status":
                    record.previous_status,

                "new_status":
                    record.new_status,

                "changed_by":
                    record.changed_by,

                "evidence_reference":
                    record.evidence_reference,

                "reason":
                    record.reason,

                "created_at":
                    record.created_at
            }

            for record in records

        ]
    }


# ==================================================
# 5. MOVE ASSIGNED LEAD TO CONTACTED
# ==================================================

@router.post("/leads/{lead_id}/mark-contacted")
def mark_lead_contacted(
    lead_id: int,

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

        if (
            lead.status != "assigned"
            or lead.assigned_representative_id is None
        ):

            raise HTTPException(
                status_code=409,
                detail="Lead must be in the assigned stage"
            )

        if lead.consent_status != "granted":

            raise HTTPException(
                status_code=409,
                detail="Customer consent has not been granted"
            )

        # Check that a contact activity has been recorded.

        activity = db.query(LeadActivity).filter(

            LeadActivity.organization_id
            == user.organization_id,

            LeadActivity.lead_id == lead.id,

            LeadActivity.activity_type.in_(
                ["call", "email", "meeting"]
            )

        ).order_by(

            LeadActivity.created_at.desc()

        ).first()

        if activity is None:

            raise HTTPException(
                status_code=409,
                detail="Record a customer contact activity first"
            )

        lead.status = "contacted"

        # Record lifecycle change in the CRM timeline.

        db.add(
            LeadActivity(

                organization_id=user.organization_id,

                lead_id=lead.id,

                created_by=user.id,

                activity_type="internal_note",

                subject="Lead lifecycle updated",

                description=(
                    "Lead moved from assigned to contacted. "
                    f"Supporting activity ID: {activity.id}"
                )
            )
        )

        response = {
            "message": "Lead marked as contacted",
            "lead_id": lead.id,
            "company_name": lead.company_name,
            "previous_status": "assigned",
            "status": "contacted"
        }

        db.commit()

        return response

    except Exception:

        db.rollback()
        raise