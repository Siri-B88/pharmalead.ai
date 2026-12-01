from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from sqlalchemy import func, and_
from sqlalchemy.orm import Session

from database import get_db

from models import (
    Opportunity,
    Lead,
    LeadActivity,
    FollowUpTask,
    Representative,
    User
)

from permissions import require_roles

from ai_engine.opportunity_risk import (
    calculate_opportunity_risk
)


router = APIRouter(
    prefix="/risks",
    tags=["Opportunity Risk Intelligence"]
)


ACTIVE_STAGES = [
    "discovery",
    "demo",
    "quotation",
    "negotiation"
]


@router.get("/opportunities")
def get_opportunity_risks(

    skip: int = Query(default=0, ge=0),

    limit: int = Query(default=50, ge=1, le=200),

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    org_id = user.organization_id

    now = datetime.now(timezone.utc)

    # Indian business calendar for closing dates.

    business_date = now.astimezone(
        timezone(timedelta(hours=5, minutes=30))
    ).date()


    # ----------------------------------------------
    # 1. Retrieve overdue task counts
    # ----------------------------------------------

    overdue_query = db.query(

        FollowUpTask.lead_id.label("lead_id"),

        func.count(
            FollowUpTask.id
        ).label("overdue_count")

    ).filter(

        FollowUpTask.organization_id == org_id,

        FollowUpTask.status == "pending",

        FollowUpTask.due_at <= now

    ).group_by(

        FollowUpTask.lead_id

    ).subquery()


    # ----------------------------------------------
    # 2. Retrieve latest customer-facing activity
    # ----------------------------------------------

    activity_query = db.query(

        LeadActivity.lead_id.label("lead_id"),

        func.max(
            LeadActivity.created_at
        ).label("last_activity")

    ).filter(

        LeadActivity.organization_id == org_id,

        LeadActivity.activity_type.in_([
            "call",
            "email",
            "meeting",
            "demo",
            "quotation",
            "negotiation"
        ])

    ).group_by(

        LeadActivity.lead_id

    ).subquery()


    # ----------------------------------------------
    # 3. Retrieve active opportunities
    # ----------------------------------------------

    query = db.query(

        Opportunity,

        Lead,

        func.coalesce(
            overdue_query.c.overdue_count,
            0
        ).label("overdue_tasks"),

        activity_query.c.last_activity

    ).join(

        Lead,

        and_(
            Opportunity.lead_id == Lead.id,
            Lead.organization_id == org_id
        )

    ).outerjoin(

        overdue_query,

        overdue_query.c.lead_id == Lead.id

    ).outerjoin(

        activity_query,

        activity_query.c.lead_id == Lead.id

    ).filter(

        Opportunity.organization_id == org_id,

        Opportunity.stage.in_(ACTIVE_STAGES),

        Lead.status == "opportunity"

    )


    # ----------------------------------------------
    # 4. Representative access restriction
    # ----------------------------------------------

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


    # ----------------------------------------------
    # 5. Calculate opportunity risks
    # ----------------------------------------------

    results = []

    summary = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0
    }

    for opportunity, lead, overdue_tasks, last_activity in query.all():

        risk = calculate_opportunity_risk(

            opportunity=opportunity,

            lead=lead,

            overdue_tasks=overdue_tasks,

            last_customer_activity=last_activity,

            now=now,

            business_date=business_date

        )

        summary[risk["risk_level"]] += 1

        results.append({

            "opportunity_id": opportunity.id,

            "lead_id": lead.id,

            "company_name": lead.company_name,

            "title": opportunity.title,

            "stage": opportunity.stage,

            "expected_value": str(
                opportunity.expected_value
            ),

            "currency": opportunity.currency,

            "expected_close_date":
                opportunity.expected_close_date,

            "representative_id":
                lead.assigned_representative_id,

            "consent_status":
                lead.consent_status,

            **risk

        })


    # Highest-risk opportunities appear first.

    results.sort(
        key=lambda item: (
            -item["risk_score"],
            item["opportunity_id"]
        )
    )


    return {

        "total_opportunities": len(results),

        "attention_required": (
            summary["critical"]
            + summary["high"]
        ),

        "summary": summary,

        "calculated_at": now,

        "opportunities":
            results[skip:skip + limit]

    }