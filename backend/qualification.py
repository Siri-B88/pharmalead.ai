from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from models import Lead, User
from schemas import LeadResponse
from permissions import require_roles

from ai_engine.lead_qualification import qualify_lead


router = APIRouter(
    prefix="/qualification",
    tags=["AI Lead Qualification"]
)


ELIGIBLE_STATUSES = [
    "new",
    "enriched",
    "qualified",
    "unqualified"
]


# ==================================================
# 1. QUALIFY A SINGLE LEAD
# ==================================================

@router.post(
    "/lead/{lead_id}",
    response_model=LeadResponse
)
def qualify_single_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("manager"))
):

    lead = db.query(Lead).filter(
        Lead.id == lead_id,
        Lead.organization_id == user.organization_id
    ).first()

    if lead is None:

        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    if lead.status not in ELIGIBLE_STATUSES:

        raise HTTPException(
            status_code=409,
            detail="Lead is not eligible for qualification"
        )

    qualify_lead(lead)

    try:

        db.commit()

    except Exception:

        db.rollback()
        raise

    db.refresh(lead)

    return lead


# ==================================================
# 2. QUALIFY ALL EXISTING LEADS
# ==================================================

@router.post("/run")
def qualify_all_leads(
    after_id: int = Query(default=0, ge=0),

    db: Session = Depends(get_db),

    user: User = Depends(require_roles("manager"))
):

    leads = db.query(Lead).filter(

        Lead.organization_id == user.organization_id,

        Lead.id > after_id,

        Lead.status.in_(ELIGIBLE_STATUSES)

    ).order_by(Lead.id.asc()).limit(501).all()

    has_more = len(leads) > 500

    leads = leads[:500]

    summary = {
        "total_processed": 0,
        "qualified": 0,
        "unqualified": 0,
        "needs_review": 0,
        "high_priority": 0,
        "medium_priority": 0,
        "low_priority": 0,
        "pending_priority": 0
    }

    results = []

    for lead in leads:

        result = qualify_lead(lead)

        summary["total_processed"] += 1

        qualification = result["qualification"]

        priority = result["priority"]

        summary[qualification] += 1

        summary[f"{priority}_priority"] += 1

        results.append({

            "lead_id": lead.id,

            "company_name": lead.company_name,

            "score": result["score"],

            "priority": priority,

            "qualification": qualification,

            "data_coverage": result["data_coverage"],

            "missing_fields": result["missing_fields"]

        })

    try:

        db.commit()

    except Exception:

        db.rollback()
        raise

    return {

        "message": "Lead qualification completed",

        "summary": summary,

        "results": results,

        "has_more": has_more,

        "next_after_id": (
            leads[-1].id if has_more else None
        )
    }


# ==================================================
# 3. GET QUALIFICATION EXPLANATION
# ==================================================

@router.get("/explanation/{lead_id}")
def get_qualification_explanation(
    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(require_roles("manager"))
):

    lead = db.query(Lead).filter(
        Lead.id == lead_id,
        Lead.organization_id == user.organization_id
    ).first()

    if lead is None:

        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    if lead.scoring_details is None:

        raise HTTPException(
            status_code=404,
            detail="Lead has not been scored"
        )

    return {

        "lead_id": lead.id,

        "company_name": lead.company_name,

        "scored_at": lead.scored_at,

        "explanation": lead.scoring_details

    }