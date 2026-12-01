from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db

from models import (
    User,
    Opportunity,
    LeadActivity
)

from permissions import require_roles

from crm import get_accessible_lead

from ai_engine.context_builder import (
    build_lead_context
)

from ai_engine.opportunity_risk import (
    calculate_opportunity_risk
)

from ai_engine.next_best_action import (
    recommend_next_action
)


router = APIRouter(
    prefix="/ai",
    tags=["Next Best Action Intelligence"]
)


@router.get("/next-best-action/{lead_id}")
def get_next_best_action(

    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    # Verify customer access.

    lead = get_accessible_lead(
        db,
        lead_id,
        user
    )

    context = build_lead_context(
        db,
        user,
        lead_id
    )

    now = datetime.now(timezone.utc)

    business_date = now.astimezone(
        timezone(timedelta(hours=5, minutes=30))
    ).date()

    risk = None

    # Retrieve active opportunity.

    opportunity = db.query(Opportunity).filter(

        Opportunity.organization_id
        == user.organization_id,

        Opportunity.lead_id == lead.id,

        Opportunity.stage.in_([
            "discovery",
            "demo",
            "quotation",
            "negotiation"
        ])

    ).first()


    # Calculate risk for this specific opportunity.

    if opportunity is not None and lead.status == "opportunity":

        last_activity = db.query(

            func.max(LeadActivity.created_at)

        ).filter(

            LeadActivity.organization_id
            == user.organization_id,

            LeadActivity.lead_id == lead.id,

            LeadActivity.activity_type.in_([
                "call",
                "email",
                "meeting",
                "demo",
                "quotation",
                "negotiation"
            ])

        ).scalar()

        risk = calculate_opportunity_risk(

            opportunity=opportunity,

            lead=lead,

            overdue_tasks=context["followups"][
                "overdue_count"
            ],

            last_customer_activity=last_activity,

            now=now,

            business_date=business_date

        )


    # Generate rule-based recommendation.

    result = recommend_next_action(
        context,
        risk
    )

    return {

        "lead_id": lead.id,

        "company_name": lead.company_name,

        "qualification_score":
            context["lead"]["qualification_score"],

        "lead_status": lead.status,

        "consent_status": lead.consent_status,

        "generated_at": now,

        "data_source": "postgresql",

        **result

    }