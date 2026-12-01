from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from database import get_db

from models import User

from permissions import require_roles

from ai_engine.context_builder import (
    build_lead_context,
    build_management_context
)

from ai_engine.llm_service import (
    generate_ai_response,
    AIServiceError,
    AIUnavailableError,
    AIBusyError
)


router = APIRouter(

    prefix="/ai",

    tags=["Database-Grounded AI"]

)


# ==================================================
# 1. SHARED AI GENERATION HANDLER
# ==================================================

def generate_grounded_response(task, context):

    try:

        result = generate_ai_response(

            task=task,

            context=context

        )

        return {

            "message": "AI analysis generated",

            "data_source": "postgresql",

            "context": context,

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


# ==================================================
# 2. RETRIEVE CUSTOMER CONTEXT
# ==================================================

@router.get("/context/lead/{lead_id}")
def get_customer_context(

    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )

):

    return build_lead_context(

        db,

        user,

        lead_id

    )


# ==================================================
# 3. RETRIEVE MANAGEMENT CONTEXT
# ==================================================

@router.get("/context/management")
def get_management_context(

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )

):

    return build_management_context(

        db,

        user

    )


# ==================================================
# 4. GENERATE CUSTOMER BUSINESS SUMMARY
# ==================================================

@router.post("/grounded/lead/{lead_id}")
def generate_customer_summary(

    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )

):

    context = build_lead_context(

        db,

        user,

        lead_id

    )

    # Release the read transaction before slow inference.

    db.rollback()

    if context["lead"]["contact_allowed"]:

        task = (
            "Summarize this lead in two sentences. "
            "Recommend two next actions using only "
            "the supplied facts. "
            "Maximum 100 words."
        )

    else:

        task = (
            "Summarize this lead in two sentences. "
            "Customer contact is restricted. "
            "Recommend two internal review actions only. "
            "Maximum 100 words."
        )

    return generate_grounded_response(

        task,

        context

    )


# ==================================================
# 5. GENERATE MANAGEMENT INSIGHTS
# ==================================================

@router.post("/grounded/management")
def generate_management_summary(

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )

):

    context = build_management_context(

        db,

        user

    )

    db.rollback()

    task = (
        "Analyze these business metrics. "
        "Identify two issues requiring attention "
        "and suggest two management actions. "
        "Do not invent numbers or trends. "
        "Maximum 100 words."
    )

    return generate_grounded_response(

        task,

        context

    )