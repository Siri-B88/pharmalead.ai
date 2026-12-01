from fastapi import APIRouter, Depends, HTTPException

from models import User

from permissions import require_roles

from ai_engine.llm_service import (
    check_ai_health,
    generate_ai_response,
    AIServiceError,
    AIUnavailableError,
    AIBusyError
)


router = APIRouter(
    prefix="/ai",
    tags=["Generative AI Services"]
)


# ==================================================
# 1. AI HEALTH STATUS
# ==================================================

@router.get("/health")
def get_ai_health(

    user: User = Depends(
        require_roles("manager", "representative")
    )

):

    return check_ai_health()


# ==================================================
# 2. TEST AI GENERATION
# ==================================================

@router.post("/test")
def test_ai_connection(

    user: User = Depends(
        require_roles("manager")
    )

):

    # Fictional customer for testing.

    context = {

        "company_name": "Demo Hospital",

        "customer_type": "Hospital",

        "qualification_score": 85,

        "priority": "high",

        "product_interest": [
            "Diagnostic Equipment"
        ],

        "status": "assigned",

        "consent_status": "unknown",

        "data_type": "synthetic_demo"
    }

    try:

        result = generate_ai_response(

            task=(
                "Summarize this fictional customer "
                "in three sentences and recommend "
                "two appropriate internal next actions."
            ),

            context=context
        )

        return {

            "message": "AI connection test completed",

            "data_source": "synthetic_demo",

            **result
        }

    except AIBusyError as error:

        raise HTTPException(
            status_code=429,
            detail=str(error)
        ) from error

    except AIUnavailableError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        ) from error

    except AIServiceError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error)
        ) from error