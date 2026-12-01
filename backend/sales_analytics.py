from fastapi import APIRouter, Depends

from sqlalchemy import func, case, and_
from sqlalchemy.orm import Session

from database import get_db

from models import (
    Lead,
    User,
    Representative,
    Opportunity,
    AssignmentHistory
)

from permissions import require_roles


router = APIRouter(
    prefix="/analytics",
    tags=["Sales Analytics"]
)


# ==================================================
# 1. COMMON CALCULATIONS
# ==================================================

def count_if(condition):

    return func.count(
        case((condition, Lead.id))
    )


def percentage(numerator, denominator):

    if denominator == 0:
        return 0

    return round(
        numerator / denominator * 100,
        2
    )


def lead_columns():

    return [

        func.count(Lead.id).label("total"),

        count_if(
            Lead.qualification_status == "qualified"
        ).label("qualified"),

        count_if(
            Lead.qualification_status == "unqualified"
        ).label("unqualified"),

        count_if(
            Lead.qualification_status == "needs_review"
        ).label("needs_review"),

        count_if(
            Lead.qualification_score.is_(None)
        ).label("not_scored"),

        count_if(
            Lead.assigned_representative_id.is_not(None)
        ).label("assigned"),

        count_if(
            and_(
                Lead.qualification_status == "qualified",
                Lead.assigned_representative_id.is_(None),
                Lead.status.in_(
                    ["new", "enriched", "qualified"]
                ),
                Lead.consent_status.notin_(
                    ["denied", "revoked"]
                )
            )
        ).label("pending_assignment"),

        count_if(
            Lead.status == "converted"
        ).label("converted"),

        count_if(
            Lead.status == "lost"
        ).label("lost")

    ]


def lead_metrics(row):

    return {
        "total": row.total,
        "qualified": row.qualified,
        "unqualified": row.unqualified,
        "needs_review": row.needs_review,
        "not_scored": row.not_scored,
        "assigned": row.assigned,
        "pending_assignment": row.pending_assignment,
        "converted": row.converted,
        "lost": row.lost,

        "qualification_rate": percentage(
            row.qualified,
            row.total
        ),

        "lead_conversion_rate": percentage(
            row.converted,
            row.total
        )
    }


# ==================================================
# 2. MANAGER SALES ANALYTICS
# ==================================================

@router.get("/manager")
def get_manager_analytics(

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )
):

    org_id = user.organization_id

    # ----------------------------------------------
    # A. OVERALL LEAD STATISTICS
    # ----------------------------------------------

    lead_summary = db.query(
        *lead_columns()
    ).filter(
        Lead.organization_id == org_id
    ).one()

    summary = lead_metrics(lead_summary)


    # ----------------------------------------------
    # B. PRIORITY DISTRIBUTION
    # ----------------------------------------------

    priority_rows = db.query(
        Lead.priority,
        func.count(Lead.id)
    ).filter(
        Lead.organization_id == org_id
    ).group_by(
        Lead.priority
    ).all()

    priorities = {
        "high": 0,
        "medium": 0,
        "low": 0,
        "pending": 0
    }

    for priority, count in priority_rows:

        key = priority or "pending"

        priorities[key] = priorities.get(key, 0) + count


    # ----------------------------------------------
    # C. OPPORTUNITY PIPELINE
    # ----------------------------------------------

    stage_rows = db.query(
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

    pipeline.update(dict(stage_rows))

    won = pipeline["won"]
    lost = pipeline["lost"]

    active_opportunities = sum(
        pipeline[stage]
        for stage in [
            "discovery",
            "demo",
            "quotation",
            "negotiation"
        ]
    )

    opportunity_summary = {

        "total_opportunities": sum(
            pipeline.values()
        ),

        "active_opportunities": active_opportunities,

        "won": won,

        "lost": lost,

        "conversion_rate": percentage(
            won,
            won + lost
        ),

        "pipeline": pipeline

    }


    # ----------------------------------------------
    # D. REVENUE ANALYSIS
    # ----------------------------------------------

    revenue_rows = db.query(

        Opportunity.currency,

        func.coalesce(
            func.sum(
                case(
                    (
                        Opportunity.stage.notin_(
                            ["won", "lost"]
                        ),
                        Opportunity.expected_value
                    ),
                    else_=0
                )
            ),
            0
        ).label("pipeline_value"),

        func.coalesce(
            func.sum(
                case(
                    (
                        Opportunity.stage == "won",
                        Opportunity.actual_value
                    ),
                    else_=0
                )
            ),
            0
        ).label("won_revenue")

    ).filter(

        Opportunity.organization_id == org_id

    ).group_by(

        Opportunity.currency

    ).all()

    revenue = [

        {
            "currency": row.currency,

            "pipeline_value": str(
                row.pipeline_value
            ),

            "won_revenue": str(
                row.won_revenue
            )
        }

        for row in revenue_rows

    ]


    # ----------------------------------------------
    # E. LEAD SOURCE EFFECTIVENESS
    # ----------------------------------------------

    source_rows = db.query(

        Lead.source,

        *lead_columns()

    ).filter(

        Lead.organization_id == org_id

    ).group_by(

        Lead.source

    ).order_by(

        func.count(Lead.id).desc()

    ).all()

    source_performance = [

        {
            "source": row.source or "unknown",

            **lead_metrics(row)
        }

        for row in source_rows

    ]


    # ----------------------------------------------
    # F. GEOGRAPHICAL PERFORMANCE
    # ----------------------------------------------

    territory_rows = db.query(

        Lead.city,

        Lead.state,

        *lead_columns()

    ).filter(

        Lead.organization_id == org_id

    ).group_by(

        Lead.city,
        Lead.state

    ).order_by(

        func.count(Lead.id).desc()

    ).all()

    territory_performance = [

        {
            "city": row.city or "Unknown",

            "state": row.state or "Unknown",

            **lead_metrics(row)
        }

        for row in territory_rows

    ]


    # ----------------------------------------------
    # G. REPRESENTATIVE PERFORMANCE
    # ----------------------------------------------

    rep_rows = db.query(

        Representative.id.label("representative_id"),

        User.full_name,

        User.is_active,

        Representative.territory,

        Representative.max_workload,

        Representative.is_available,

        func.count(Lead.id).label("total_assigned"),

        count_if(
            Lead.status.notin_(
                ["converted", "lost"]
            )
        ).label("active_workload"),

        count_if(
            Lead.status == "converted"
        ).label("converted"),

        count_if(
            Lead.status == "lost"
        ).label("lost")

    ).join(

        User,
        Representative.user_id == User.id

    ).outerjoin(

        Lead,

        and_(
            Lead.assigned_representative_id
            == Representative.id,

            Lead.organization_id == org_id
        )

    ).filter(

        User.organization_id == org_id,

        User.role == "representative"

    ).group_by(

        Representative.id,
        User.full_name,
        User.is_active,
        Representative.territory,
        Representative.max_workload,
        Representative.is_available

    ).order_by(

        Representative.id

    ).all()

    representative_performance = []

    for row in rep_rows:

        representative_performance.append({

            "representative_id":
                row.representative_id,

            "name": row.full_name,

            "territory": row.territory,

            "is_active": row.is_active,

            "is_available": row.is_available,

            "total_assigned":
                row.total_assigned,

            "active_workload":
                row.active_workload,

            "max_workload":
                row.max_workload,

            "available_capacity": max(
                row.max_workload - row.active_workload,
                0
            ),

            "workload_percentage": percentage(
                row.active_workload,
                row.max_workload
            ),

            "converted": row.converted,

            "lost": row.lost,

            "conversion_rate": percentage(
                row.converted,
                row.converted + row.lost
            )

        })


    # ----------------------------------------------
    # H. AVERAGE INITIAL ASSIGNMENT TIME
    # ----------------------------------------------

    first_assignment = db.query(

        AssignmentHistory.lead_id.label("lead_id"),

        func.min(
            AssignmentHistory.created_at
        ).label("assigned_at")

    ).filter(

        AssignmentHistory.organization_id == org_id,

        AssignmentHistory.assignment_type == "automatic"

    ).group_by(

        AssignmentHistory.lead_id

    ).subquery()

    assignment_time, assignment_samples = db.query(

        func.avg(
            func.extract(
                "epoch",
                first_assignment.c.assigned_at
                - Lead.created_at
            ) / 3600
        ),

        func.count(Lead.id)

    ).join(

        first_assignment,

        first_assignment.c.lead_id == Lead.id

    ).filter(

        Lead.organization_id == org_id

    ).one()


    # ----------------------------------------------
    # I. AVERAGE OPPORTUNITY CONVERSION TIME
    # ----------------------------------------------

    conversion_time, conversion_samples = db.query(

        func.avg(
            func.extract(
                "epoch",
                Opportunity.closed_at
                - Opportunity.created_at
            ) / 86400
        ),

        func.count(Opportunity.id)

    ).filter(

        Opportunity.organization_id == org_id,

        Opportunity.stage == "won",

        Opportunity.closed_at.is_not(None)

    ).one()


    # ----------------------------------------------
    # J. FINAL DASHBOARD RESPONSE
    # ----------------------------------------------

    return {

        "lead_summary": summary,

        "priority_distribution": priorities,

        "opportunity_summary": opportunity_summary,

        "revenue": revenue,

        "source_performance": source_performance,

        "territory_performance": territory_performance,

        "representative_performance":
            representative_performance,

        "timing": {

            "average_assignment_hours": (
                round(float(assignment_time), 2)
                if assignment_time is not None
                else None
            ),

            "assignment_samples": assignment_samples,

            "average_conversion_days": (
                round(float(conversion_time), 2)
                if conversion_time is not None
                else None
            ),

            "conversion_samples": conversion_samples

        }

    }