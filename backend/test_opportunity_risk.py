from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

from ai_engine.opportunity_risk import (
    calculate_opportunity_risk
)


now = datetime.now(timezone.utc)

today = now.date()


opportunity = SimpleNamespace(
    expected_value=Decimal("750000"),
    currency="INR",
    expected_close_date=today - timedelta(days=5),
    created_at=now - timedelta(days=30),
    updated_at=now - timedelta(days=20)
)


lead = SimpleNamespace(
    consent_status="granted"
)


# TEST 1: Critical-risk opportunity

result = calculate_opportunity_risk(
    opportunity,
    lead,
    2,
    now - timedelta(days=10),
    now,
    today
)

assert result["risk_score"] == 100
assert result["risk_level"] == "critical"

print("PASS: Critical risk detection")


# TEST 2: Healthy opportunity

opportunity.expected_close_date = (
    today + timedelta(days=20)
)

opportunity.updated_at = now

result = calculate_opportunity_risk(
    opportunity,
    lead,
    0,
    now,
    now,
    today
)

assert result["risk_score"] == 0
assert result["risk_level"] == "low"

print("PASS: Healthy opportunity detection")


# TEST 3: Consent restrictions

lead.consent_status = "revoked"

result = calculate_opportunity_risk(
    opportunity,
    lead,
    0,
    now,
    now,
    today
)

assert result["risk_score"] == 40
assert result["contact_allowed"] is False

print("PASS: Consent protection")


# TEST 4: Overdue follow-up

lead.consent_status = "granted"

result = calculate_opportunity_risk(
    opportunity,
    lead,
    1,
    now,
    now,
    today
)

assert result["risk_score"] == 35
assert result["risk_level"] == "medium"

print("PASS: Overdue follow-up detection")


print("\nAll 4 risk engine tests passed.")