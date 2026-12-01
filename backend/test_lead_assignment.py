import json

from types import SimpleNamespace

from ai_engine.lead_assignment import rank_representatives


# Fictional qualified hospital lead

lead = SimpleNamespace(
    id=1,
    organization_id=1,
    company_name="ABC Demo Hospital",
    city="Bengaluru",
    state="Karnataka",
    specialty="Oncology",
    customer_type="Hospital",
    product_interest=["Diagnostic Equipment"],
    qualification_status="qualified"
)


# Fictional representative profiles

rep1 = {
    "id": 1,
    "organization_id": 1,
    "full_name": "Representative A",
    "role": "representative",
    "territory": "Bengaluru",
    "specialization": "Oncology",
    "product_expertise": ["Diagnostic Equipment"],
    "customer_segments": ["Hospital"],
    "max_workload": 25,
    "active_workload": 5,
    "is_active": True,
    "is_available": True
}


rep2 = {
    **rep1,
    "id": 2,
    "full_name": "Representative B",
    "specialization": "Cardiology",
    "product_expertise": ["Cardiac Equipment"],
    "customer_segments": ["Clinic"]
}


rep3 = {
    **rep1,
    "id": 3,
    "full_name": "Representative C",
    "territory": "Mysuru"
}


rep4 = {
    **rep1,
    "id": 4,
    "full_name": "Representative D",
    "active_workload": 25
}


rep5 = {
    **rep1,
    "id": 5,
    "full_name": "Representative E",
    "is_available": False
}


rep6 = {
    **rep1,
    "id": 6,
    "full_name": "Representative F",
    "organization_id": 2
}


# TEST 1: Best representative selection

result = rank_representatives(
    lead,
    [rep1, rep2, rep3, rep4, rep5, rep6]
)

print("TEST 1: Intelligent representative matching")

print(json.dumps(result, indent=4))

assert result["recommended_representative_id"] == 1

assert result["ranked_candidates"][0]["match_score"] == 96

assert result["ranked_candidates"][1]["match_score"] == 46

print("RESULT: PASSED")


# TEST 2: Eligibility filtering

excluded_ids = {
    item["representative_id"]
    for item in result["excluded_candidates"]
}

assert excluded_ids == {3, 4, 5, 6}

print("\nTEST 2: Eligibility filtering - PASSED")


# TEST 3: No eligible representatives

result = rank_representatives(
    lead,
    [rep3, rep4, rep5, rep6]
)

assert result["recommended_representative_id"] is None

print("TEST 3: No eligible representatives - PASSED")


# TEST 4: Insufficient matching score

result = rank_representatives(lead, [rep2])

assert result["recommended_representative_id"] is None

print("TEST 4: Minimum matching score - PASSED")


# TEST 5: Lead needs qualification

lead.qualification_status = "needs_review"

result = rank_representatives(lead, [rep1])

assert result["recommended_representative_id"] is None

print("TEST 5: Qualification requirement - PASSED")


print("\nFINAL RESULT: 5/5 tests passed")