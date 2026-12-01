from typing import Literal

from fastapi import APIRouter, Depends, HTTPException

from pydantic import BaseModel, ConfigDict

from sqlalchemy.orm import Session

from database import get_db

from models import User, Organization

from permissions import require_roles

from ai_context import generate_grounded_response

from ai_engine.management_copilot import (
    build_copilot_context,
    build_management_prompt
)


router = APIRouter(
    prefix="/ai/management",
    tags=["AI Management Copilot"]
)


# ==================================================
# 1. REQUEST SCHEMA
# ==================================================

class ManagementCopilotRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    action: Literal[
        "overview",
        "pipeline",
        "workload",
        "revenue",
        "risk",
        "sources"
    ]


# ==================================================
# 2. GENERATE MANAGEMENT INTELLIGENCE
# ==================================================

@router.post("/analyze")
def analyze_business(

    payload: ManagementCopilotRequest,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )
):

    user_id = user.id

    organization_id = user.organization_id

    # Retrieve authorized business metrics.

    context = build_copilot_context(
        db,
        user,
        payload.action
    )

    prompt = build_management_prompt(
        payload.action
    )

    # Release database transaction before slow inference.

    db.rollback()

    result = generate_grounded_response(
        prompt,
        context
    )

    # Revalidate authorization after inference.

    current_user = db.query(User).filter(
        User.id == user_id,
        User.organization_id == organization_id,
        User.role == "manager",
        User.is_active.is_(True)
    ).first()

    organization = db.query(Organization).filter(
        Organization.id == organization_id,
        Organization.is_active.is_(True)
    ).first()

    if current_user is None or organization is None:

        raise HTTPException(
            status_code=403,
            detail="Management access has changed"
        )

    return {

        "message": "Management analysis generated",

        "action": payload.action,

        "data_source": "postgresql",

        "context": context,

        "model": result["model"],

        "content": result["content"],

        "response_time_ms":
            result["response_time_ms"],

        "input_tokens": result["input_tokens"],

        "output_tokens": result["output_tokens"],

        "truncated": result["truncated"],

        "human_review_required": True,

        "external_action_executed": False

    }