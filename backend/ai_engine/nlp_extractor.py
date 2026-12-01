import re
import unicodedata


# Customer organization categories

CUSTOMER_TYPES = {
    "Hospital": [
        "hospital",
        "multispeciality hospital",
        "medical college hospital"
    ],

    "Clinic": [
        "clinic",
        "polyclinic"
    ],

    "Laboratory": [
        "laboratory",
        "diagnostic centre",
        "diagnostic center",
        "pathology lab"
    ],

    "Pharmacy": [
        "pharmacy",
        "medical store"
    ],

    "Distributor": [
        "distributor",
        "wholesaler",
        "channel partner"
    ],

    "Research Institution": [
        "research institute",
        "research institution",
        "research center",
        "research centre"
    ],

    "HCP": [
        "physician",
        "doctor",
        "healthcare professional"
    ]
}


# Therapeutic specialties

SPECIALTIES = {
    "Oncology": [
        "oncology",
        "cancer"
    ],

    "Cardiology": [
        "cardiology",
        "cardiac",
        "cardiovascular"
    ],

    "Neurology": [
        "neurology",
        "neurological"
    ],

    "Diabetology": [
        "diabetes",
        "diabetology",
        "diabetic"
    ],

    "Dermatology": [
        "dermatology",
        "dermatological"
    ],

    "Orthopedics": [
        "orthopedics",
        "orthopaedics",
        "orthopedic"
    ],

    "Pediatrics": [
        "pediatrics",
        "paediatrics",
        "pediatric"
    ],

    "Diagnostics": [
        "diagnostics",
        "diagnostic",
        "pathology"
    ]
}


# Product dictionary

PRODUCTS = {
    "Diagnostic Equipment": [
        "diagnostic equipment",
        "diagnostic machine",
        "diagnostic testing solution"
    ],

    "Oncology Diagnostics": [
        "oncology diagnostics",
        "cancer screening kit"
    ],

    "Laboratory Kits": [
        "laboratory kits",
        "test kits",
        "lab kits"
    ],

    "Vaccines": [
        "vaccine",
        "vaccines"
    ],

    "Cardiac Equipment": [
        "cardiac equipment",
        "ecg machine"
    ],

    "Glucose Monitoring Devices": [
        "glucometer",
        "glucose monitoring",
        "blood sugar monitor"
    ],

    "Medical Devices": [
        "medical device",
        "medical devices"
    ],

    "Surgical Equipment": [
        "surgical equipment",
        "surgical instruments"
    ]
}


# Purchase intent categories

PURCHASE_INTENTS = {

    "ready_to_purchase": [
        "ready to purchase",
        "ready to buy",
        "place an order",
        "purchase order"
    ],

    "quotation_request": [
        "quotation",
        "price quote",
        "request for quotation",
        "rfq"
    ],

    "demo_request": [
        "product demonstration",
        "product demo",
        "request a demo",
        "demonstration"
    ],

    "inquiry": [
        "interested",
        "inquiry",
        "enquiry",
        "more information",
        "product details"
    ]
}


def normalize_text(text):

    text = unicodedata.normalize("NFKC", text)

    text = text.casefold()

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def find_matches(text, dictionary):

    matches = {}

    for category, keywords in dictionary.items():

        for keyword in keywords:

            pattern = (
                r"\b"
                + re.escape(normalize_text(keyword))
                + r"\b"
            )

            if re.search(pattern, text):

                matches.setdefault(
                    category, []
                ).append(keyword)

    return matches


def extract_lead_information(
    company_name,
    inquiry_text
):

    company = normalize_text(
        company_name or ""
    )

    inquiry = normalize_text(
        inquiry_text or ""
    )

    combined_text = company + " " + inquiry

    # Prefer customer type from organization name

    customer_matches = find_matches(
        company,
        CUSTOMER_TYPES
    )

    if not customer_matches:

        customer_matches = find_matches(
            inquiry,
            CUSTOMER_TYPES
        )

    # Identify specialty

    specialty_matches = find_matches(
        combined_text,
        SPECIALTIES
    )

    # Identify products

    product_matches = find_matches(
        inquiry,
        PRODUCTS
    )

    # Identify purchase intent

    intent_matches = find_matches(
        inquiry,
        PURCHASE_INTENTS
    )

    # Build structured result

    result = {

        "customer_type": next(
            iter(customer_matches),
            "Other"
        ),

        "specialty": next(
            iter(specialty_matches),
            None
        ),

        "product_interest": list(
            product_matches.keys()
        ),

        "purchase_intent": next(
            iter(intent_matches),
            "unknown"
        ),

        "extraction_method": "rule_based_nlp_v1",

        "evidence": {
            "customer_type": customer_matches,
            "specialty": specialty_matches,
            "product_interest": product_matches,
            "purchase_intent": intent_matches
        }
    }

    return result