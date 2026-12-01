import re


ASSIGNMENT_WEIGHTS = {
    "territory": 30,
    "specialization": 20,
    "product_expertise": 20,
    "customer_segment": 10,
    "workload": 20
}


MINIMUM_MATCH_SCORE = 60


def normalize(value):

    return str(value or "").strip().casefold()


def normalize_list(values):

    return {
        normalize(value)
        for value in (values or [])
        if normalize(value)
    }


# ==================================================
# 1. TERRITORY MATCHING
# ==================================================

def territory_match(lead, representative):

    territories = {
        normalize(value)
        for value in re.split(
            r"[,;]",
            representative.get("territory") or ""
        )
        if normalize(value)
    }

    city = normalize(lead.city)
    state = normalize(lead.state)

    if city and city in territories:
        return 100

    if state and state in territories:
        return 70

    return 0


# ==================================================
# 2. REPRESENTATIVE ELIGIBILITY
# ==================================================

def check_eligibility(lead, representative):

    if representative.get("organization_id") != lead.organization_id:
        return "Different organization"

    if representative.get("role") != "representative":
        return "Invalid representative role"

    if not representative.get("is_active"):
        return "Inactive representative"

    if not representative.get("is_available"):
        return "Representative unavailable"

    capacity = representative.get("max_workload")
    workload = representative.get("active_workload")

    if (
        not isinstance(capacity, int)
        or capacity <= 0
        or not isinstance(workload, int)
        or workload < 0
    ):
        return "Invalid or unknown workload"

    if workload >= capacity:
        return "Maximum workload reached"

    if territory_match(lead, representative) == 0:
        return "Territory does not match"

    return None


# ==================================================
# 3. CALCULATE MATCHING SCORE
# ==================================================

def calculate_match_score(lead, representative):

    # Territory

    territory_rating = territory_match(
        lead,
        representative
    )

    # Therapeutic specialization

    lead_specialty = normalize(lead.specialty)

    rep_specialty = normalize(
        representative.get("specialization")
    )

    specialization_rating = (
        100
        if lead_specialty
        and lead_specialty == rep_specialty
        else 0
    )

    # Product expertise

    lead_products = normalize_list(
        lead.product_interest
    )

    rep_products = normalize_list(
        representative.get("product_expertise")
    )

    matching_products = lead_products & rep_products

    product_rating = (
        len(matching_products) / len(lead_products) * 100
        if lead_products
        else 0
    )

    # Customer segment

    segments = normalize_list(
        representative.get("customer_segments")
    )

    segment_rating = (
        100
        if normalize(lead.customer_type) in segments
        else 0
    )

    # Available workload capacity

    workload = representative["active_workload"]

    capacity = representative["max_workload"]

    workload_rating = (
        (capacity - workload) / capacity
    ) * 100

    ratings = {
        "territory": territory_rating,
        "specialization": specialization_rating,
        "product_expertise": product_rating,
        "customer_segment": segment_rating,
        "workload": workload_rating
    }

    breakdown = {}

    total_score = 0

    for parameter, weight in ASSIGNMENT_WEIGHTS.items():

        rating = ratings[parameter]

        contribution = rating * weight / 100

        total_score += contribution

        breakdown[parameter] = {
            "rating": round(rating, 2),
            "weight": weight,
            "contribution": round(contribution, 2)
        }

    return {
        "representative_id": representative["id"],
        "representative_name": representative["full_name"],
        "match_score": round(total_score, 2),
        "active_workload": workload,
        "available_capacity": capacity - workload,
        "matching_products": sorted(matching_products),
        "breakdown": breakdown
    }


# ==================================================
# 4. RANK ALL ELIGIBLE REPRESENTATIVES
# ==================================================

def rank_representatives(lead, representatives):

    if lead.qualification_status != "qualified":

        return {
            "recommended_representative_id": None,
            "reason": "Lead requires qualification",
            "ranked_candidates": [],
            "excluded_candidates": []
        }

    candidates = []

    excluded = []

    for representative in representatives:

        reason = check_eligibility(
            lead,
            representative
        )

        if reason:

            excluded.append({
                "representative_id": representative["id"],
                "reason": reason
            })

            continue

        result = calculate_match_score(
            lead,
            representative
        )

        candidates.append(result)

    # Highest score first.
    # Break ties using remaining capacity and ID.

    candidates.sort(
        key=lambda item: (
            -item["match_score"],
            -item["available_capacity"],
            item["representative_id"]
        )
    )

    recommendation = None

    reason = "No eligible representative found"

    if candidates:

        best = candidates[0]

        if best["match_score"] >= MINIMUM_MATCH_SCORE:

            recommendation = best["representative_id"]

            reason = "Best eligible representative"

        else:

            reason = "No representative meets minimum match score"

    return {
        "recommended_representative_id": recommendation,
        "reason": reason,
        "ranked_candidates": candidates,
        "excluded_candidates": excluded,
        "assignment_method": "weighted_matching_v1"
    }