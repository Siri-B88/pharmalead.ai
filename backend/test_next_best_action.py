from ai_engine.next_best_action import (
    recommend_next_action
)


context = {

    "lead": {
        "status": "assigned",
        "consent_status": "granted",
        "contact_allowed": True,
        "qualification_status": "qualified"
    },

    "followups": {
        "overdue_count": 0
    },

    "opportunity": None
}


# Test 1: Assigned customer

result = recommend_next_action(context)

assert result["action_code"] == "initial_contact"

print("PASS: Initial contact recommendation")


# Test 2: Unknown consent

context["lead"]["consent_status"] = "unknown"
context["lead"]["contact_allowed"] = False

result = recommend_next_action(context)

assert result["action_code"] == "verify_consent"
assert result["customer_facing"] is False

print("PASS: Unknown consent protection")


# Test 3: Revoked consent

context["lead"]["consent_status"] = "revoked"

result = recommend_next_action(context)

assert result["action_code"] == "stop_outreach"

print("PASS: Revoked consent protection")


# Test 4: Overdue follow-ups

context["lead"]["consent_status"] = "granted"
context["lead"]["contact_allowed"] = True

context["followups"]["overdue_count"] = 2

result = recommend_next_action(context)

assert result["action_code"] == "resolve_overdue_tasks"

print("PASS: Overdue task recommendation")


# Test 5: Critical risk

context["lead"]["status"] = "opportunity"

risk = {
    "risk_score": 90,
    "risk_level": "critical"
}

result = recommend_next_action(context, risk)

assert result["action_code"] == "critical_risk_review"

print("PASS: Critical risk prioritization")


# Test 6: Opportunity stage

context["followups"]["overdue_count"] = 0

context["opportunity"] = {
    "stage": "demo"
}

result = recommend_next_action(context)

assert result["action_code"] == "prepare_quotation"

print("PASS: Opportunity stage recommendation")


# Test 7: Closed opportunity

context["lead"]["status"] = "converted"

result = recommend_next_action(context)

assert result["action_code"] == "closed_deal_review"

print("PASS: Closed deal protection")


print("\nAll 7 Next Best Action tests passed.")