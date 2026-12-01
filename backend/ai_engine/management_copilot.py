from fastapi import HTTPException

from ai_engine.context_builder import (
    build_management_context
)

from sales_analytics import get_manager_analytics

from opportunity_risks import get_opportunity_risks


MANAGEMENT_TASKS = {

    "overview": (
        "Analyze overall sales performance. "
        "Identify important business issues "
        "and recommend management actions."
    ),

    "pipeline": (
        "Analyze opportunity stages and closed-deal "
        "performance. Identify possible bottlenecks. "
        "Do not infer delays from stage counts alone."
    ),

    "workload": (
        "Analyze representative workload and capacity. "
        "Identify overloaded or underutilized representatives. "
        "Recommend workload reviews subject to assignment rules."
    ),

    "revenue": (
        "Analyze open pipeline value and won revenue. "
        "Keep different currencies separate. "
        "Do not treat expected revenue as guaranteed income."
    ),

    "risk": (
        "Analyze opportunity risks and overdue follow-ups. "
        "Recommend prioritized internal management actions."
    ),

    "sources": (
        "Compare lead source effectiveness using qualification "
        "and conversion counts. Consider sample sizes."
    )

}


# ==================================================
# 1. BUILD TASK-SPECIFIC MANAGEMENT CONTEXT
# ==================================================

def build_copilot_context(db, user, action):

    if user.role != "manager":

        raise HTTPException(
            status_code=403,
            detail="Manager access required"
        )

    if action not in MANAGEMENT_TASKS:

        raise HTTPException(
            status_code=422,
            detail="Unsupported management action"
        )

    if action == "overview":

        return build_management_context(db, user)

    if action == "risk":

        risks = get_opportunity_risks(
            skip=0,
            limit=3,
            db=db,
            user=user
        )

        return {
            "total_opportunities":
                risks["total_opportunities"],

            "risk_distribution":
                risks["summary"],

            "attention_required":
                risks["attention_required"],

            "highest_risk_opportunities": [

                {
                    "lead_id": item["lead_id"],

                    "risk_score": item["risk_score"],

                    "risk_level": item["risk_level"],

                    "overdue_tasks": item["overdue_tasks"],

                    "contact_allowed":
                        item["contact_allowed"],

                    "risk_factors": [
                        factor["code"]
                        for factor in item["risk_factors"]
                    ]
                }

                for item in risks["opportunities"]
            ]
        }

    # Reuse existing organization-scoped analytics.

    analytics = get_manager_analytics(
        db=db,
        user=user
    )

    if action == "pipeline":

        pipeline = analytics["opportunity_summary"]

        return {
            "total_opportunities":
                pipeline["total_opportunities"],

            "active_opportunities":
                pipeline["active_opportunities"],

            "stage_distribution":
                pipeline["pipeline"],

            "won": pipeline["won"],

            "lost": pipeline["lost"],

            "closed_opportunity_win_rate": (

                pipeline["conversion_rate"]

                if pipeline["won"] + pipeline["lost"] > 0

                else None
            ),

            "timing": analytics["timing"]
        }

    if action == "workload":

        representatives = analytics[
            "representative_performance"
        ]

        representatives = sorted(
            representatives,
            key=lambda item:
                item["workload_percentage"],
            reverse=True
        )

        selected = representatives[:3]

        if len(representatives) > 3:
            selected.append(representatives[-1])

        return {

            "total_representatives":
                len(representatives),

            "representatives_shown":
                len(selected),

            "representatives": [

                {
                    "id": rep["representative_id"],

                    "active_workload":
                        rep["active_workload"],

                    "max_workload":
                        rep["max_workload"],

                    "available_capacity":
                        rep["available_capacity"],

                    "utilization":
                        rep["workload_percentage"],

                    "active": rep["is_active"],

                    "available": rep["is_available"]
                }

                for rep in selected
            ]
        }

    if action == "revenue":

        return {

            "revenue_by_currency":
                analytics["revenue"][:4],

            "currency_groups_total":
                len(analytics["revenue"]),

            "active_opportunities":
                analytics["opportunity_summary"][
                    "active_opportunities"
                ],

            "won_opportunities":
                analytics["opportunity_summary"]["won"]
        }

    if action == "sources":

        sources = analytics["source_performance"]

        return {

            "total_sources": len(sources),

            "sources_shown": min(len(sources), 4),

            "sources": [

                {
                    "source": str(item["source"])[:40],

                    "total": item["total"],

                    "qualified": item["qualified"],

                    "converted": item["converted"],

                    "qualification_rate":
                        item["qualification_rate"],

                    "conversion_rate":
                        item["lead_conversion_rate"]
                }

                for item in sources[:4]
            ]
        }


# ==================================================
# 2. BUILD CONTROLLED AI PROMPT
# ==================================================

def build_management_prompt(action):

    return MANAGEMENT_TASKS[action] + (

        " Use only the supplied database metrics."

        " Do not invent facts, trends or financial forecasts."

        " If information is insufficient, say so."

        " Recommend two or three actionable internal steps."

        " Respect consent and assignment restrictions."

        " Do not claim any action has been executed."

        " Maximum 100 words."
    )