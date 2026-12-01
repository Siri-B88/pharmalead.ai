from datetime import datetime, timezone

from sqlalchemy import func

from models import (
    Lead,
    LeadActivity,
    Opportunity,
    FollowUpTask
)

from crm import get_accessible_lead


# ==================================================
# 1. KEEP TEXT VALUES COMPACT
# ==================================================

def short_text(value, limit=80):

    if value is None:
        return None

    return str(value).strip()[:limit]


# ==================================================
# 2. CUSTOMER-SPECIFIC BUSINESS CONTEXT
# ==================================================

def build_lead_context(db, user, lead_id):

    # Enforce organization and representative access.

    lead = get_accessible_lead(
        db,
        lead_id,
        user
    )

    now = datetime.now(timezone.utc)

    org_id = user.organization_id


    # ----------------------------------------------
    # Retrieve recent customer activities
    # ----------------------------------------------

    activities = db.query(LeadActivity).filter(

        LeadActivity.organization_id == org_id,

        LeadActivity.lead_id == lead.id

    ).order_by(

        LeadActivity.created_at.desc(),

        LeadActivity.id.desc()

    ).limit(3).all()


    # ----------------------------------------------
    # Retrieve customer opportunity
    # ----------------------------------------------

    opportunity = db.query(Opportunity).filter(

        Opportunity.organization_id == org_id,

        Opportunity.lead_id == lead.id

    ).first()


    # ----------------------------------------------
    # Retrieve follow-up tasks
    # ----------------------------------------------

    pending_query = db.query(FollowUpTask).filter(

        FollowUpTask.organization_id == org_id,

        FollowUpTask.lead_id == lead.id,

        FollowUpTask.status == "pending"

    )

    pending_count = pending_query.count()

    overdue_count = pending_query.filter(

        FollowUpTask.due_at <= now

    ).count()

    tasks = pending_query.order_by(

        FollowUpTask.due_at.asc(),

        FollowUpTask.id.asc()

    ).limit(3).all()


    # ----------------------------------------------
    # Build compact business context
    # ----------------------------------------------

    context = {

        "data_source": "postgresql",

        "lead": {

            "id": lead.id,

            "company": short_text(
                lead.company_name
            ),

            "customer_type": lead.customer_type,

            "city": short_text(lead.city, 40),

            "specialty": short_text(
                lead.specialty, 40
            ),

            "products": [
                short_text(product, 40)
                for product in
                (lead.product_interest or [])[:3]
            ],

            "purchase_intent":
                lead.purchase_intent,

            "engagement":
                lead.engagement_level,

            "qualification_score": (
                float(lead.qualification_score)
                if lead.qualification_score is not None
                else None
            ),

            "qualification_status":
                lead.qualification_status,

            "priority": lead.priority,

            "status": lead.status,

            "consent_status":
                lead.consent_status,

            "contact_allowed": (
                lead.consent_status == "granted"
                and lead.assigned_representative_id
                is not None
                and lead.status in (
                    "assigned",
                    "contacted",
                    "opportunity"
                )
            )

        },

        "recent_activities": [

            {
                "type": activity.activity_type,

                "date": activity.created_at.isoformat()
            }

            for activity in activities

        ],

        "followups": {

            "pending_count": pending_count,

            "overdue_count": overdue_count,

            "next_tasks": [

                {
                    "type": task.task_type,

                    "due_at": task.due_at.isoformat()
                }

                for task in tasks

            ]

        },

        "opportunity": None

    }


    if opportunity is not None:

        context["opportunity"] = {

            "stage": opportunity.stage,

            "expected_value": str(
                opportunity.expected_value
            ),

            "currency": opportunity.currency,

            "expected_close_date": (
                opportunity.expected_close_date.isoformat()
                if opportunity.expected_close_date
                else None
            )

        }

    return context


# ==================================================
# 3. MANAGER BUSINESS CONTEXT
# ==================================================

def build_management_context(db, user):

    org_id = user.organization_id

    now = datetime.now(timezone.utc)


    # Qualification distribution.

    qualification_rows = db.query(

        Lead.qualification_status,

        func.count(Lead.id)

    ).filter(

        Lead.organization_id == org_id

    ).group_by(

        Lead.qualification_status

    ).all()

    qualification = {
        "qualified": 0,
        "unqualified": 0,
        "needs_review": 0,
        "not_scored": 0
    }

    for status, count in qualification_rows:

        key = status or "not_scored"

        qualification[key] = count


    # Lead lifecycle distribution.

    lifecycle_rows = db.query(

        Lead.status,

        func.count(Lead.id)

    ).filter(

        Lead.organization_id == org_id

    ).group_by(

        Lead.status

    ).all()

    lifecycle = dict(lifecycle_rows)


    # Opportunity pipeline.

    pipeline_rows = db.query(

        Opportunity.stage,

        func.count(Opportunity.id)

    ).filter(

        Opportunity.organization_id == org_id

    ).group_by(

        Opportunity.stage

    ).all()

    pipeline = {

        "discovery": 0,
        "demo": 0,
        "quotation": 0,
        "negotiation": 0,
        "won": 0,
        "lost": 0

    }

    pipeline.update(dict(pipeline_rows))


    # Qualified leads awaiting assignment.

    pending_assignment = db.query(Lead).filter(

        Lead.organization_id == org_id,

        Lead.qualification_status == "qualified",

        Lead.assigned_representative_id.is_(None),

        Lead.status.in_(
            ["new", "enriched", "qualified"]
        ),

        Lead.consent_status.notin_(
            ["denied", "revoked"]
        )

    ).count()


    # Active overdue follow-up tasks.

    overdue_tasks = db.query(FollowUpTask).join(

        Lead,

        FollowUpTask.lead_id == Lead.id

    ).filter(

        FollowUpTask.organization_id == org_id,

        Lead.organization_id == org_id,

        Lead.status.in_(
            ["assigned", "contacted", "opportunity"]
        ),

        FollowUpTask.status == "pending",

        FollowUpTask.due_at <= now

    ).count()


    won = pipeline["won"]

    lost = pipeline["lost"]


    return {

        "data_source": "postgresql",

        "total_leads": sum(lifecycle.values()),

        "qualification_distribution":
            qualification,

        "lead_lifecycle": lifecycle,

        "opportunity_pipeline": pipeline,

        "pending_assignment":
            pending_assignment,

        "overdue_followups":
            overdue_tasks,

        "closed_opportunity_win_rate": (

            round(won / (won + lost) * 100, 2)

            if won + lost > 0

            else None

        )

    }