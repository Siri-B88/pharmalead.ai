def recommend_next_action(context, risk=None):

    lead = context["lead"]
    opportunity = context.get("opportunity")
    followups = context["followups"]

    status = lead["status"]
    consent = lead["consent_status"]

    overdue = followups["overdue_count"]

    risk_score = risk["risk_score"] if risk else None
    risk_level = risk["risk_level"] if risk else None

    def recommendation(
        code,
        title,
        urgency,
        reason,
        customer_facing=False
    ):

        return {
            "action_code": code,
            "recommended_action": title,
            "urgency": urgency,
            "reason": reason,
            "customer_facing": customer_facing,
            "contact_allowed": lead["contact_allowed"],
            "risk_score": risk_score,
            "risk_level": risk_level,
            "overdue_tasks": overdue,
            "method": "next_best_action_rules_v1",
            "human_review_required": True,
            "external_action_executed": False
        }


    # 1. Closed customer lifecycle

    if status in ("converted", "lost"):

        return recommendation(
            "closed_deal_review",
            "Review closed deal internally",
            "low",
            f"Customer lifecycle is already {status}."
        )


    # 2. Consent protection

    if consent in ("denied", "revoked"):

        return recommendation(
            "stop_outreach",
            "Stop customer outreach",
            "critical",
            "Customer contact permission is restricted."
        )


    # 3. Qualification review

    if lead["qualification_status"] != "qualified":

        return recommendation(
            "review_qualification",
            "Review customer qualification",
            "high",
            "Lead is not currently qualified. "
            "Review its supporting business information."
        )


    # 4. Representative assignment

    if status in ("new", "enriched", "qualified"):

        return recommendation(
            "assign_representative",
            "Review representative assignment",
            "high",
            "Qualified customer requires an eligible "
            "sales representative."
        )


    # 5. Verify permission before outreach

    if not lead["contact_allowed"]:

        return recommendation(
            "verify_consent",
            "Verify documented contact permission",
            "high",
            "Customer-facing activities are restricted."
        )


    # 6. High-risk opportunities

    if risk_level == "critical":

        return recommendation(
            "critical_risk_review",
            "Escalate critical opportunity for review",
            "critical",
            f"Opportunity risk score is {risk_score}/100. "
            f"Overdue tasks: {overdue}."
        )


    # 7. Overdue tasks

    if overdue > 0:

        return recommendation(
            "resolve_overdue_tasks",
            "Review overdue follow-ups",
            "high",
            f"{overdue} pending task(s) have passed "
            "their deadlines."
        )


    # 8. High-risk deal

    if risk_level == "high":

        return recommendation(
            "high_risk_review",
            "Review opportunity risks",
            "high",
            f"Opportunity risk score is {risk_score}/100."
        )


    # 9. Assigned customer

    if status == "assigned":

        return recommendation(
            "initial_contact",
            "Plan initial customer contact",
            "medium",
            "Customer is assigned and contact permission "
            "has been recorded.",
            customer_facing=True
        )


    # 10. Contacted customer

    if status == "contacted":

        return recommendation(
            "create_opportunity",
            "Assess opportunity creation",
            "medium",
            "Customer contact has been recorded. "
            "Review commercial requirements before "
            "creating an opportunity."
        )


    # 11. Opportunity-specific recommendations

    if opportunity:

        stage = opportunity["stage"]

        stage_actions = {

            "discovery": (
                "clarify_requirements",
                "Clarify customer requirements",
                "Confirm product needs, budget and "
                "procurement requirements."
            ),

            "demo": (
                "prepare_quotation",
                "Prepare quotation",
                "Review demonstration results before "
                "preparing commercial terms."
            ),

            "quotation": (
                "review_negotiation",
                "Review negotiation readiness",
                "Confirm quotation feedback and "
                "outstanding customer questions."
            ),

            "negotiation": (
                "review_closure",
                "Review deal closure requirements",
                "Verify approvals, commercial terms "
                "and outstanding requirements."
            )

        }

        if stage in stage_actions:

            code, title, reason = stage_actions[stage]

            return recommendation(
                code,
                title,
                "medium",
                reason
            )


    # 12. Default recommendation

    return recommendation(
        "monitor_customer",
        "Continue monitoring customer",
        "low",
        "No higher-priority action was identified."
    )