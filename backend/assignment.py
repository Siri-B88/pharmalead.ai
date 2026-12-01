from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db

from models import (
    Lead,
    User,
    Representative,
    Organization,
    AssignmentHistory
)

from schemas import LeadResponse
from permissions import require_roles

from notification_service import notify_assignment

from ai_engine.lead_assignment import (
    rank_representatives,
    check_eligibility,
    calculate_match_score
)

from ai_engine.lead_qualification import qualify_lead


router = APIRouter(
    prefix="/assignment",
    tags=["Intelligent Lead Assignment"]
)


ELIGIBLE_STATUSES = [
    "new",
    "enriched",
    "qualified"
]


# ==================================================
# 1. RETRIEVE ACTUAL REPRESENTATIVE WORKLOADS
# ==================================================

def get_representative_candidates(
    db,
    organization_id,
    lock=False
):

    query = db.query(
        Representative,
        User
    ).join(
        User,
        Representative.user_id == User.id
    ).filter(
        User.organization_id == organization_id,
        User.role == "representative"
    ).order_by(
        Representative.id
    )

    if lock:
        query = query.with_for_update()

    representatives = query.all()

    workload_rows = db.query(
        Lead.assigned_representative_id,
        func.count(Lead.id)
    ).filter(
        Lead.organization_id == organization_id,
        Lead.assigned_representative_id.is_not(None),
        Lead.status.notin_(["converted", "lost"])
    ).group_by(
        Lead.assigned_representative_id
    ).all()

    workloads = dict(workload_rows)

    candidates = []

    for representative, user in representatives:

        candidates.append({
            "id": representative.id,

            "organization_id": user.organization_id,

            "full_name": user.full_name,

            "role": user.role,

            "territory": representative.territory,

            "specialization": representative.specialization,

            "product_expertise":
                representative.product_expertise,

            "customer_segments":
                representative.customer_segments,

            "max_workload":
                representative.max_workload,

            "active_workload": workloads.get(
                representative.id,
                0
            ),

            "is_active": user.is_active,

            "is_available": representative.is_available
        })

    return candidates


# ==================================================
# 2. VALIDATE LEAD ELIGIBILITY
# ==================================================

def validate_assignment_lead(lead):

    if lead is None:

        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    if lead.assigned_representative_id is not None:

        raise HTTPException(
            status_code=409,
            detail="Lead is already assigned"
        )

    if lead.status not in ELIGIBLE_STATUSES:

        raise HTTPException(
            status_code=409,
            detail="Lead is not eligible for assignment"
        )

    if lead.consent_status in ("denied", "revoked"):

        raise HTTPException(
            status_code=409,
            detail="Lead consent restricts assignment"
        )


# ==================================================
# 3. RECOMMEND THE BEST REPRESENTATIVE
# ==================================================

@router.get("/recommend/{lead_id}")
def recommend_representative(
    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )
):

    lead = db.query(Lead).filter(
        Lead.id == lead_id,
        Lead.organization_id == user.organization_id
    ).first()

    validate_assignment_lead(lead)

    candidates = get_representative_candidates(
        db,
        user.organization_id
    )

    result = rank_representatives(
        lead,
        candidates
    )

    return {
        "lead_id": lead.id,
        "company_name": lead.company_name,
        **result
    }


# ==================================================
# 4. AUTOMATICALLY ASSIGN BEST REPRESENTATIVE
# ==================================================

@router.post("/auto/{lead_id}")
def auto_assign_lead(
    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )
):

    try:

        # Lock organization to serialize assignments.

        organization = db.query(Organization).filter(
            Organization.id == user.organization_id
        ).with_for_update().first()

        if organization is None or not organization.is_active:

            raise HTTPException(
                status_code=403,
                detail="Organization unavailable"
            )

        # Lock lead to prevent duplicate assignment.

        lead = db.query(Lead).filter(
            Lead.id == lead_id,
            Lead.organization_id == user.organization_id
        ).with_for_update().first()

        validate_assignment_lead(lead)

        # Recalculate qualification.

        qualification = qualify_lead(lead)

        if qualification["qualification"] != "qualified":

            raise HTTPException(
                status_code=409,
                detail="Lead requires qualification review"
            )

        # Retrieve actual representative workloads.

        candidates = get_representative_candidates(
            db,
            user.organization_id,
            lock=True
        )

        # Rank eligible representatives.

        result = rank_representatives(
            lead,
            candidates
        )

        representative_id = result[
            "recommended_representative_id"
        ]

        if representative_id is None:

            raise HTTPException(
                status_code=409,
                detail=result["reason"]
            )

        best = result["ranked_candidates"][0]

        # Save assignment information.

        lead.assigned_representative_id = representative_id

        lead.assignment_score = best["match_score"]

        lead.assignment_details = result

        lead.assigned_at = datetime.now(timezone.utc)

        lead.status = "assigned"

        # Create automatic notification.

        notify_assignment(
            db,
            lead,
            representative_id
        )

        # Record automatic assignment history.

        db.add(
            AssignmentHistory(
                organization_id=lead.organization_id,
                lead_id=lead.id,
                previous_representative_id=None,
                new_representative_id=representative_id,
                changed_by=user.id,
                assignment_type="automatic",
                reason="Best eligible representative selected",
                match_score=best["match_score"]
            )
        )

        response = {
            "message": "Lead assigned successfully",
            "lead_id": lead.id,
            "company_name": lead.company_name,
            "representative_id": representative_id,
            "representative_name":
                best["representative_name"],
            "assignment_score": best["match_score"],
            "status": lead.status,
            "assigned_at": lead.assigned_at
        }

        # Save assignment, notification and history together.

        db.commit()

        return response

    except Exception:

        db.rollback()
        raise


# ==================================================
# 5. BULK INTELLIGENT ASSIGNMENT
# ==================================================

@router.post("/run")
def bulk_auto_assignment(
    limit: int = Query(
        default=100,
        ge=1,
        le=100
    ),

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )
):

    # Retrieve qualified and unassigned leads.

    lead_ids = db.query(Lead.id).filter(

        Lead.organization_id == user.organization_id,

        Lead.qualification_status == "qualified",

        Lead.assigned_representative_id.is_(None),

        Lead.status.in_(ELIGIBLE_STATUSES),

        Lead.consent_status.notin_(
            ["denied", "revoked"]
        )

    ).order_by(

        Lead.qualification_score.desc().nullslast(),

        Lead.id.asc()

    ).limit(limit).all()

    lead_ids = [row[0] for row in lead_ids]

    assigned = []

    skipped = []

    for lead_id in lead_ids:

        try:

            result = auto_assign_lead(
                lead_id=lead_id,
                db=db,
                user=user
            )

            assigned.append(result)

        except HTTPException as error:

            db.rollback()

            if error.status_code not in (404, 409):
                raise

            skipped.append({
                "lead_id": lead_id,
                "reason": error.detail
            })

    return {
        "message": "Bulk assignment completed",
        "total_processed": len(lead_ids),
        "successfully_assigned": len(assigned),
        "skipped": len(skipped),
        "assigned_leads": assigned,
        "skipped_leads": skipped
    }


# ==================================================
# 6. REPRESENTATIVE ASSIGNED LEADS
# ==================================================

@router.get(
    "/my-leads",
    response_model=list[LeadResponse]
)
def get_my_assigned_leads(
    skip: int = Query(
        default=0,
        ge=0
    ),

    limit: int = Query(
        default=50,
        ge=1,
        le=200
    ),

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("representative")
    )
):

    representative = db.query(Representative).filter(
        Representative.user_id == user.id
    ).first()

    if representative is None:

        raise HTTPException(
            status_code=404,
            detail="Representative profile not found"
        )

    leads = db.query(Lead).filter(

        Lead.organization_id == user.organization_id,

        Lead.assigned_representative_id
        == representative.id,

        Lead.consent_status.notin_(
            ["denied", "revoked"]
        )

    ).order_by(

        Lead.qualification_score.desc().nullslast(),

        Lead.id.desc()

    ).offset(skip).limit(limit).all()

    return leads


# ==================================================
# 7. MANAGER REASSIGNMENT REQUEST SCHEMA
# ==================================================

class ReassignmentRequest(BaseModel):

    representative_id: int = Field(gt=0)

    reason: str = Field(
        min_length=5,
        max_length=500
    )


# ==================================================
# 8. MANAGER REASSIGNMENT AND OVERRIDE
# ==================================================

@router.post("/reassign/{lead_id}")
def reassign_lead(
    lead_id: int,

    payload: ReassignmentRequest,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )
):

    reason = payload.reason.strip()

    if len(reason) < 5:

        raise HTTPException(
            status_code=422,
            detail="Provide a valid reassignment reason"
        )

    try:

        # Lock organization.

        organization = db.query(Organization).filter(
            Organization.id == user.organization_id
        ).with_for_update().first()

        if organization is None or not organization.is_active:

            raise HTTPException(
                status_code=403,
                detail="Organization unavailable"
            )

        # Retrieve and lock lead.

        lead = db.query(Lead).filter(
            Lead.id == lead_id,
            Lead.organization_id == user.organization_id
        ).with_for_update().first()

        if lead is None:

            raise HTTPException(
                status_code=404,
                detail="Lead not found"
            )

        # Validate reassignment eligibility.

        if (
            lead.status != "assigned"
            or lead.assigned_representative_id is None
        ):

            raise HTTPException(
                status_code=409,
                detail="Lead is not eligible for reassignment"
            )

        if lead.consent_status in ("denied", "revoked"):

            raise HTTPException(
                status_code=409,
                detail="Consent restricts reassignment"
            )

        previous_id = lead.assigned_representative_id

        if previous_id == payload.representative_id:

            raise HTTPException(
                status_code=409,
                detail="Lead is already assigned to this representative"
            )

        # Retrieve actual representative workloads.

        candidates = get_representative_candidates(
            db,
            user.organization_id,
            lock=True
        )

        selected = next(
            (
                candidate
                for candidate in candidates
                if candidate["id"] == payload.representative_id
            ),
            None
        )

        if selected is None:

            raise HTTPException(
                status_code=404,
                detail="Representative not found"
            )

        # Validate representative eligibility.

        eligibility_error = check_eligibility(
            lead,
            selected
        )

        if eligibility_error:

            raise HTTPException(
                status_code=409,
                detail=eligibility_error
            )

        # Calculate matching score.

        match = calculate_match_score(
            lead,
            selected
        )

        # Update lead assignment.

        lead.assigned_representative_id = selected["id"]

        lead.assignment_score = match["match_score"]

        lead.assignment_details = {
            "assignment_method": "manager_override",
            "previous_representative_id": previous_id,
            "reason": reason,
            "match": match
        }

        lead.assigned_at = datetime.now(timezone.utc)

        # Record reassignment history.

        db.add(
            AssignmentHistory(
                organization_id=lead.organization_id,
                lead_id=lead.id,
                previous_representative_id=previous_id,
                new_representative_id=selected["id"],
                changed_by=user.id,
                assignment_type="manager_override",
                reason=reason,
                match_score=match["match_score"]
            )
        )

        # Notify the new representative.

        notify_assignment(
            db,
            lead,
            selected["id"]
        )

        response = {
            "message": "Lead reassigned successfully",
            "lead_id": lead.id,
            "company_name": lead.company_name,
            "previous_representative_id": previous_id,
            "new_representative_id": selected["id"],
            "representative_name": selected["full_name"],
            "assignment_score": match["match_score"],
            "reason": reason
        }

        db.commit()

        return response

    except Exception:

        db.rollback()
        raise


# ==================================================
# 9. ASSIGNMENT HISTORY
# ==================================================

@router.get("/history/{lead_id}")
def get_assignment_history(
    lead_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(
        require_roles("manager")
    )
):

    lead = db.query(Lead).filter(
        Lead.id == lead_id,
        Lead.organization_id == user.organization_id
    ).first()

    if lead is None:

        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    records = db.query(AssignmentHistory).filter(

        AssignmentHistory.lead_id == lead_id,

        AssignmentHistory.organization_id
        == user.organization_id

    ).order_by(

        AssignmentHistory.created_at.desc(),

        AssignmentHistory.id.desc()

    ).all()

    return {
        "lead_id": lead.id,

        "company_name": lead.company_name,

        "current_representative_id":
            lead.assigned_representative_id,

        "history": [
            {
                "id": record.id,

                "previous_representative_id":
                    record.previous_representative_id,

                "new_representative_id":
                    record.new_representative_id,

                "changed_by":
                    record.changed_by,

                "assignment_type":
                    record.assignment_type,

                "reason":
                    record.reason,

                "match_score":
                    record.match_score,

                "created_at":
                    record.created_at
            }

            for record in records
        ]
    }
@router.get("/reassign-options/{lead_id}")
def get_reassignment_options(
    lead_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("manager"))
):

    lead = db.query(Lead).filter(
        Lead.id == lead_id,
        Lead.organization_id == user.organization_id
    ).first()

    if lead is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    if (
        lead.status != "assigned"
        or lead.assigned_representative_id is None
    ):
        raise HTTPException(
            status_code=409,
            detail="Lead is not eligible for reassignment"
        )

    if lead.consent_status in ("denied", "revoked"):
        raise HTTPException(
            status_code=409,
            detail="Consent restricts reassignment"
        )

    candidates = get_representative_candidates(
        db,
        user.organization_id
    )

    options = []

    for candidate in candidates:

        if candidate["id"] == lead.assigned_representative_id:
            continue

        if check_eligibility(lead, candidate):
            continue

        match = calculate_match_score(lead, candidate)

        options.append({
            "id": candidate["id"],
            "full_name": candidate["full_name"],
            "territory": candidate["territory"],
            "match_score": match["match_score"],
            "available_capacity": match["available_capacity"]
        })

    options.sort(
        key=lambda item: (-item["match_score"], item["id"])
    )

    return options