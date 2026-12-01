from decimal import Decimal


SCORING_WEIGHTS = {
    "purchase_intent": 25,
    "business_potential": 25,
    "engagement": 15,
    "product_interest": 10,
    "organization_type": 10,
    "historical_interactions": 10,
    "geographic_coverage": 5
}


INTENT_SCORES = {
    "ready_to_purchase": 100,
    "quotation_request": 80,
    "demo_request": 65,
    "inquiry": 40
}


ENGAGEMENT_SCORES = {
    "high": 100,
    "medium": 60,
    "low": 25
}


ORGANIZATION_SCORES = {
    "Hospital": 100,
    "Laboratory": 85,
    "Distributor": 85,
    "Research Institution": 75,
    "Clinic": 70,
    "Pharmacy": 60,
    "HCP": 60
}


def business_potential_score(value):

    if value is None:
        return None

    value = Decimal(str(value))

    if value >= 500000:
        return 100

    if value >= 100000:
        return 75

    if value >= 50000:
        return 50

    if value > 0:
        return 25

    return 0


def classify_priority(score):

    if score >= 80:
        return "high"

    if score >= 60:
        return "medium"

    return "low"


def calculate_lead_score(
    lead,
    geographic_score=None,
    historical_score=None
):

    ratings = {
        "purchase_intent": INTENT_SCORES.get(
            lead.purchase_intent
        ),

        "business_potential": business_potential_score(
            lead.estimated_value
        ),

        "engagement": ENGAGEMENT_SCORES.get(
            lead.engagement_level
        ),

        "product_interest": (
            100 if lead.product_interest else None
        ),

        "organization_type": ORGANIZATION_SCORES.get(
            lead.customer_type
        ),

        "historical_interactions": historical_score,

        "geographic_coverage": geographic_score
    }

    total_score = 0
    coverage = 0
    breakdown = {}
    missing_fields = []

    for parameter, weight in SCORING_WEIGHTS.items():

        rating = ratings[parameter]

        if rating is None:

            missing_fields.append(parameter)

            contribution = 0

        else:

            if not 0 <= rating <= 100:
                raise ValueError("Rating must be 0 to 100")

            contribution = rating * weight / 100

            total_score += contribution

            coverage += weight

        breakdown[parameter] = {
            "rating": rating,
            "weight": weight,
            "contribution": round(contribution, 2)
        }

    total_score = round(total_score, 2)

    maximum_possible_score = round(
        total_score + (100 - coverage),
        2
    )

    # Check whether sufficient information exists

    if coverage < 60 or ratings["purchase_intent"] is None:

        qualification = "needs_review"

    elif total_score >= 60:

        qualification = "qualified"

    elif maximum_possible_score < 60:

        qualification = "unqualified"

    else:

        qualification = "needs_review"

    priority = (
        classify_priority(total_score)
        if coverage >= 60
        else "pending"
    )

    return {
        "score": total_score,
        "priority": priority,
        "qualification": qualification,
        "data_coverage": coverage,
        "maximum_possible_score": maximum_possible_score,
        "priority_is_provisional": (
            coverage < 60
            or classify_priority(total_score)
            != classify_priority(maximum_possible_score)
        ),
        "missing_fields": missing_fields,
        "breakdown": breakdown,
        "scoring_method": "weighted_rules_v1"
    }