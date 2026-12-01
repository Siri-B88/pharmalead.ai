from decimal import Decimal


RISK_WEIGHTS = {
    "missed_close_date": 30,
    "overdue_followups": 25,
    "stalled_stage": 20,
    "customer_inactivity": 15,
    "high_value_delay": 10,
    "consent_restricted": 40
}

STALL_DAYS = 14

INACTIVITY_DAYS = 7

HIGH_VALUE_INR = Decimal("500000")


def calculate_opportunity_risk(
    opportunity,
    lead,
    overdue_tasks,
    last_customer_activity,
    now,
    business_date
):

    risks = []

    recommendations = []

    score = 0

    def add_risk(code, description):

        nonlocal score

        points = RISK_WEIGHTS[code]

        score += points

        risks.append({
            "code": code,
            "description": description,
            "points": points
        })


    # 1. Missed closing date

    if (
        opportunity.expected_close_date is not None
        and opportunity.expected_close_date < business_date
    ):

        add_risk(
            "missed_close_date",
            "Expected closing date has passed"
        )

        recommendations.append(
            "Review the closing date and current deal status."
        )


    # 2. Overdue follow-ups

    if overdue_tasks > 0:

        add_risk(
            "overdue_followups",
            f"{overdue_tasks} overdue follow-up task(s)"
        )

        recommendations.append(
            "Review and resolve overdue follow-up tasks."
        )


    # 3. Stalled opportunity

    stage_days = max(
        0,
        (now - opportunity.updated_at).days
    )

    if stage_days >= STALL_DAYS:

        add_risk(
            "stalled_stage",
            f"Opportunity unchanged for {stage_days} days"
        )

        recommendations.append(
            "Review the reasons for delayed sales progression."
        )


    # 4. Customer inactivity

    reference_time = (
        last_customer_activity
        or opportunity.created_at
    )

    inactivity_days = max(
        0,
        (now - reference_time).days
    )

    if inactivity_days >= INACTIVITY_DAYS:

        add_risk(
            "customer_inactivity",
            f"No recorded customer-facing activity "
            f"for {inactivity_days} days"
        )

        recommendations.append(
            "Review customer engagement and contact permission."
        )


    # 5. High-value deal requiring attention

    if (
        opportunity.currency == "INR"
        and opportunity.expected_value >= HIGH_VALUE_INR
        and score > 0
    ):

        add_risk(
            "high_value_delay",
            "High-value opportunity has existing delays"
        )

        recommendations.append(
            "Prioritize this opportunity for manager review."
        )


    # 6. Consent restrictions

    if lead.consent_status != "granted":

        add_risk(
            "consent_restricted",
            "Customer contact consent is not granted"
        )

        recommendations = [
            "Do not initiate customer contact. "
            "Review documented consent with the manager.",
            "Perform internal business reviews only."
        ]


    # 7. Final risk classification

    score = min(score, 100)

    if score >= 75:
        level = "critical"

    elif score >= 50:
        level = "high"

    elif score >= 25:
        level = "medium"

    else:
        level = "low"


    if not recommendations:

        recommendations.append(
            "Continue monitoring the opportunity."
        )


    return {

        "risk_score": score,

        "risk_level": level,

        "risk_factors": risks,

        "recommendations": recommendations,

        "days_since_opportunity_update": stage_days,

        "customer_inactivity_days": inactivity_days,

        "overdue_tasks": overdue_tasks,

        "contact_allowed":
            lead.consent_status == "granted",

        "calculation_method":
            "weighted_risk_rules_v1"

    }