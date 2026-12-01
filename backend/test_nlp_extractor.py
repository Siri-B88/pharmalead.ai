import json

from ai_engine.nlp_extractor import (
    extract_lead_information
)


test_cases = [

    {
        "company": "Apollo Demo Hospital",
        "inquiry": (
            "We are interested in oncology "
            "diagnostic equipment and would like "
            "a quotation for our hospital."
        ),
        "expected": {
            "customer_type": "Hospital",
            "specialty": "Oncology",
            "product_interest": [
                "Diagnostic Equipment"
            ],
            "purchase_intent": "quotation_request"
        }
    },

    {
        "company": "Zenith Diagnostic Centre",
        "inquiry": (
            "We require laboratory kits "
            "and would like a product demonstration."
        ),
        "expected": {
            "customer_type": "Laboratory",
            "specialty": "Diagnostics",
            "product_interest": [
                "Laboratory Kits"
            ],
            "purchase_intent": "demo_request"
        }
    },

    {
        "company": "Nova Cardiology Clinic",
        "inquiry": (
            "We are ready to purchase "
            "cardiac equipment."
        ),
        "expected": {
            "customer_type": "Clinic",
            "specialty": "Cardiology",
            "product_interest": [
                "Cardiac Equipment"
            ],
            "purchase_intent": "ready_to_purchase"
        }
    },

    {
        "company": "Unknown Business",
        "inquiry": "Hello, please contact us.",
        "expected": {
            "customer_type": "Other",
            "specialty": None,
            "product_interest": [],
            "purchase_intent": "unknown"
        }
    }
]


passed = 0

for index, case in enumerate(test_cases, start=1):

    print("\n" + "=" * 50)
    print("TEST", index)
    print(case["company"])
    print("=" * 50)

    result = extract_lead_information(
        case["company"],
        case["inquiry"]
    )

    print(json.dumps(result, indent=4))

    success = all(
        result[key] == value
        for key, value in case["expected"].items()
    )

    if success:
        passed += 1
        print("RESULT: PASSED")
    else:
        print("RESULT: FAILED")


print("\nFINAL RESULT:")
print(f"{passed}/{len(test_cases)} tests passed")

assert passed == len(test_cases)