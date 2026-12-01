import json

from types import SimpleNamespace

from ai_engine.lead_scoring import calculate_lead_score


# Test customer with strong purchase intent

lead = SimpleNamespace(
    company_name="ABC Demo Hospital",
    customer_type="Hospital",
    estimated_value=500000,
    purchase_intent="quotation_request",
    engagement_level="high",
    product_interest=["Diagnostic Equipment"]
)


result = calculate_lead_score(
    lead,
    geographic_score=100,
    historical_score=None
)

print("TEST 1: High-potential lead")

print(json.dumps(result, indent=4))

assert result["score"] == 85
assert result["priority"] == "high"
assert result["qualification"] == "qualified"

print("RESULT: PASSED")


# Test customer with missing information

incomplete_lead = SimpleNamespace(
    company_name="Demo Clinic",
    customer_type="Clinic",
    estimated_value=None,
    purchase_intent="unknown",
    engagement_level="unknown",
    product_interest=[]
)


result = calculate_lead_score(incomplete_lead)

print("\nTEST 2: Incomplete lead")

print(json.dumps(result, indent=4))

assert result["qualification"] == "needs_review"
assert result["priority"] == "pending"

print("RESULT: PASSED")


print("\nFINAL RESULT: 2/2 tests passed")