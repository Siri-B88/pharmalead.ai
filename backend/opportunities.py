from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from pydantic import BaseModel, Field, ConfigDict

from sqlalchemy.orm import Session

from database import get_db

from models import (
    Opportunity,
    Lead,
    LeadActivity,
    Representative,
    User
)

from permissions import require_roles

from crm import get_accessible_lead

from lead_lifecycle import lock_organization


router = APIRouter(
    prefix="/opportunities",
    tags=["Opportunity Management"]
)


# ==================================================
# 1. REQUEST SCHEMAS
# ==================================================

class OpportunityCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    title: str = Field(
        min_length=3,
        max_length=200
    )

    expected_value: Decimal = Field(
        gt=0,
        max_digits=15,
        decimal_places=2
    )

    expected_close_date: date | None = None


class StageUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    stage: Literal[
        "demo",
        "quotation",
        "negotiation",
        "won",
        "lost"
    ]

    reason: str = Field(
        min_length=5,
        max_length=500
    )

    actual_value: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=15,
        decimal_places=2
    )


# ==================================================
# 2. ALLOWED STAGE TRANSITIONS
# ==================================================

ALLOWED_TRANSITIONS = {

    "discovery": ["demo", "lost"],

    "demo": ["quotation", "lost"],

    "quotation": ["negotiation", "lost"],

    "negotiation": ["won", "lost"],

    "won": [],

    "lost": []

}


# ==================================================
# 3. OPPORTUNITY RESPONSE
# ==================================================

def opportunity_response(opportunity, lead):

    return {
        "id": opportunity.id,
        "lead_id": lead.id,
        "company_name": lead.company_name,
        "title": opportunity.title,
        "expected_value": opportunity.expected_value,
        "actual_value": opportunity.actual_value,
        "currency": opportunity.currency,
        "stage": opportunity.stage,
        "lead_status": lead.status,
        "assigned_representative_id":
            lead.assigned_representative_id,
        "expected_close_date":
            opportunity.expected_close_date,
        "close_reason": opportunity.close_reason,
        "closed_at": opportunity.closed_at,
        "created_at": opportunity.created_at,
        "updated_at": opportunity.updated_at
    }


# ==================================================
# 4. ADD CRM TIMELINE ENTRY
# ==================================================

def record_opportunity_activity(
    db,
    lead,
    user,
    subject,
    description
):

    activity = LeadActivity(
        organization_id=lead.organization_id,
        lead_id=lead.id,
        created_by=user.id,
        activity_type="internal_note",
        subject=subject,
        description=description
    )

    db.add(activity)


# ==================================================
# 5. CREATE OPPORTUNITY
# ==================================================

@router.post("/lead/{lead_id}", status_code=201)
def create_opportunity(
    lead_id: int,

    payload: OpportunityCreate,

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

        existing = db.query(Opportunity).filter(
            Opportunity.lead_id == lead.id,
            Opportunity.organization_id
            == user.organization_id
        ).first()

        if existing is not None:

            raise HTTPException(
                status_code=409,
                detail="Opportunity already exists for this lead"
            )

        if (
            lead.status != "contacted"
            or lead.assigned_representative_id is None
        ):

            raise HTTPException(
                status_code=409,
                detail="Lead must be contacted before creating an opportunity"
            )

        if lead.consent_status != "granted":

            raise HTTPException(
                status_code=409,
                detail="Customer consent has not been granted"
            )

        opportunity = Opportunity(

            organization_id=user.organization_id,

            lead_id=lead.id,

            created_by=user.id,

            title=payload.title,

            expected_value=payload.expected_value,

            currency=lead.currency,

            stage="discovery",

            expected_close_date=
                payload.expected_close_date
        )

        db.add(opportunity)

        lead.status = "opportunity"

        db.flush()

        record_opportunity_activity(
            db,
            lead,
            user,
            "Opportunity created",
            f"Opportunity ID: {opportunity.id}. "
            f"Expected value: {opportunity.expected_value}. "
            "Initial stage: discovery."
        )

        db.refresh(opportunity)

        response = opportunity_response(
            opportunity,
            lead
        )

        db.commit()

        return {
            "message": "Opportunity created successfully",
            "opportunity": response
        }

    except Exception:

        db.rollback()
        raise


# ==================================================
# 6. GET OPPORTUNITIES
# ==================================================

@router.get("/")
def get_opportunities(

    skip: int = Query(default=0, ge=0),

    limit: int = Query(default=50, ge=1, le=200),

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    query = db.query(
        Opportunity,
        Lead
    ).join(
        Lead,
        Opportunity.lead_id == Lead.id
    ).filter(
        Opportunity.organization_id
        == user.organization_id,

        Lead.organization_id
        == user.organization_id
    )

    # Representatives can see only their assigned leads.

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

    records = query.order_by(
        Opportunity.created_at.desc(),
        Opportunity.id.desc()
    ).offset(skip).limit(limit).all()

    return [
        opportunity_response(opportunity, lead)
        for opportunity, lead in records
    ]


# ==================================================
# 7. GET A SINGLE OPPORTUNITY
# ==================================================

@router.get("/lead/{lead_id}")
def get_lead_opportunity(
    lead_id: int,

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

    opportunity = db.query(Opportunity).filter(
        Opportunity.lead_id == lead.id,
        Opportunity.organization_id
        == user.organization_id
    ).first()

    if opportunity is None:

        raise HTTPException(
            status_code=404,
            detail="Opportunity not found"
        )

    return opportunity_response(
        opportunity,
        lead
    )


# ==================================================
# 8. UPDATE OPPORTUNITY STAGE
# ==================================================

@router.patch("/lead/{lead_id}/stage")
def update_opportunity_stage(
    lead_id: int,

    payload: StageUpdate,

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

        opportunity = db.query(Opportunity).filter(

            Opportunity.lead_id == lead.id,

            Opportunity.organization_id
            == user.organization_id

        ).with_for_update().first()

        if opportunity is None:

            raise HTTPException(
                status_code=404,
                detail="Opportunity not found"
            )

        if lead.status != "opportunity":

            raise HTTPException(
                status_code=409,
                detail="Lead does not have an active opportunity"
            )

        previous_stage = opportunity.stage

        new_stage = payload.stage

        if new_stage not in ALLOWED_TRANSITIONS.get(
            previous_stage,
            []
        ):

            raise HTTPException(
                status_code=409,
                detail=(
                    f"Cannot move from "
                    f"{previous_stage} to {new_stage}"
                )
            )

        # Require permission for active sales progression.
        # Managers can still close a restricted deal as lost.

        if (
            new_stage != "lost"
            and lead.consent_status != "granted"
        ):

            raise HTTPException(
                status_code=409,
                detail="Customer consent has not been granted"
            )

        if new_stage == "won":

            if payload.actual_value is None:

                raise HTTPException(
                    status_code=422,
                    detail="Actual sale value is required"
                )

            opportunity.actual_value = payload.actual_value

            lead.status = "converted"

        elif new_stage == "lost":

            opportunity.actual_value = None

            lead.status = "lost"

        if (
            new_stage != "won"
            and payload.actual_value is not None
        ):

            raise HTTPException(
                status_code=422,
                detail="Actual value is allowed only for won opportunities"
            )

        opportunity.stage = new_stage

        if new_stage in ("won", "lost"):

            opportunity.closed_at = datetime.now(
                timezone.utc
            )

            opportunity.close_reason = payload.reason

        record_opportunity_activity(

            db,

            lead,

            user,

            "Opportunity stage updated",

            f"Stage changed from {previous_stage} "
            f"to {new_stage}. Reason: {payload.reason}"

        )

        db.flush()

        db.refresh(opportunity)

        response = opportunity_response(
            opportunity,
            lead
        )

        db.commit()

        return {
            "message": "Opportunity stage updated",
            "previous_stage": previous_stage,
            "opportunity": response
        }

    except Exception:

        db.rollback()
        raise