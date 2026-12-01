from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, ConfigDict

from sqlalchemy.orm import Session

from database import get_db

from models import User

from permissions import require_roles

from ai_context import generate_grounded_response

from ai_engine.context_builder import (
    build_lead_context
)

from ai_engine.sales_copilot import (
    build_sales_prompt
)


router = APIRouter(
    prefix="/ai/sales",
    tags=["AI Sales Copilot"]
)


# ==================================================
# 1. REQUEST SCHEMA
# ==================================================

class SalesCopilotRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    action: Literal[
        "summary",
        "email_draft",
        "meeting_brief",
        "next_best_action",
        "followup_review",
        "internal_review"
    ]


# ==================================================
# 2. SALES COPILOT GENERATION
# ==================================================

@router.post("/lead/{lead_id}")
def generate_sales_copilot(

    lead_id: int,

    payload: SalesCopilotRequest,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager", "representative")
    )

):

    original_org = user.organization_id

    original_role = user.role

    # Retrieve authorized database context.

    context = build_lead_context(
        db,
        user,
        lead_id
    )

    # Validate requested action.

    prompt = build_sales_prompt(
        payload.action,
        context
    )

    # Release database transaction before AI inference.

    db.rollback()

    result = generate_grounded_response(
        prompt,
        context
    )

    # Recheck authorization after slow AI generation.

    db.refresh(user)

    if (
        not user.is_active
        or user.organization_id != original_org
        or user.role != original_role
    ):

        raise HTTPException(
            status_code=403,
            detail="User access has changed"
        )

    current_context = build_lead_context(
        db,
        user,
        lead_id
    )

    if (
        current_context["lead"]["consent_status"]
        != context["lead"]["consent_status"]

        or current_context["lead"]["contact_allowed"]
        != context["lead"]["contact_allowed"]

        or current_context["lead"]["status"]
        != context["lead"]["status"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Customer status changed. Generate again."
        )

    return {

        "message": "Sales Copilot response generated",

        "lead_id": lead_id,

        "company_name":
            context["lead"]["company"],

        "action": payload.action,

        "data_source": "postgresql",

        "contact_allowed":
            context["lead"]["contact_allowed"],

        "model": result["model"],

        "content": result["content"],

        "response_time_ms":
            result["response_time_ms"],

        "input_tokens":
            result["input_tokens"],

        "output_tokens":
            result["output_tokens"],

        "truncated":
            result["truncated"],

        "human_review_required": True,

        "external_action_executed": False

    }
