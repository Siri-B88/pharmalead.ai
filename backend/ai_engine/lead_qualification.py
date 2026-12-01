from datetime import datetime, timezone

from ai_engine.lead_scoring import calculate_lead_score


def qualify_lead(lead):

    result = calculate_lead_score(lead)

    lead.qualification_score = result["score"]

    lead.priority = result["priority"]

    lead.qualification_status = result["qualification"]

    lead.scoring_details = result

    lead.scored_at = datetime.now(timezone.utc)

    return result