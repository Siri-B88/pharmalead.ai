from ai_engine.nlp_extractor import extract_lead_information


def enrich_lead(lead):

    if lead.status not in ("new", "enriched"):
        return lead

    result = extract_lead_information(
        lead.company_name,
        lead.notes or ""
    )

    if lead.customer_type in (None, "Other"):
        lead.customer_type = result["customer_type"]

    if not lead.specialty:
        lead.specialty = result["specialty"]

    if not lead.product_interest:
        lead.product_interest = result["product_interest"]

    if lead.purchase_intent in (None, "unknown"):
        lead.purchase_intent = result["purchase_intent"]

    lead.extraction_method = result["extraction_method"]
    lead.extraction_evidence = result["evidence"]

    if any(result["evidence"].values()):
        lead.status = "enriched"

    return lead