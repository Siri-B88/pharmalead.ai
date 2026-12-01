from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy.orm import Session
from sqlalchemy import or_
from ai_engine.lead_qualification import qualify_lead
from database import get_db
from models import Lead, User
from permissions import require_roles
from schemas import LeadCreate, LeadResponse


router = APIRouter(
    prefix="/leads",
    tags=["Lead Management"]
)


# 1. Create a new lead
@router.post(
    "/",
    response_model=LeadResponse,
    status_code=201
)
def create_lead(
    data: LeadCreate,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("manager", "representative")
    )
):

    lead = Lead(
        **data.model_dump(),
        organization_id=user.organization_id,
        created_by=user.id,
        consent_status="unknown",
        status="new"
    )

    db.add(lead)
    qualify_lead(lead)
    db.commit()
    db.refresh(lead)

    return lead


# 2. List, search and filter leads
@router.get(
    "/",
    response_model=list[LeadResponse]
)
def list_leads(
    search: str | None = Query(
        default=None, max_length=200
    ),
    customer_type: str | None = None,
    status: str | None = None,
    source: str | None = None,
    city: str | None = None,

    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),

    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("manager")
    )
):

    query = db.query(Lead).filter(
        Lead.organization_id == user.organization_id
    )

    if search:

        keyword = f"%{search}%"

        query = query.filter(
            or_(
                Lead.company_name.ilike(keyword),
                Lead.contact_name.ilike(keyword),
                Lead.email.ilike(keyword),
                Lead.city.ilike(keyword),
                Lead.specialty.ilike(keyword)
            )
        )

    if customer_type:
        query = query.filter(
            Lead.customer_type == customer_type
        )

    if status:
        query = query.filter(
            Lead.status == status
        )

    if source:
        query = query.filter(
            Lead.source == source
        )

    if city:
        query = query.filter(
            Lead.city.ilike(city)
        )

    return (
        query.order_by(Lead.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# 3. View a specific lead
@router.get(
    "/{lead_id}",
    response_model=LeadResponse
)
def get_lead(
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

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return lead


# 4. Update lead information
@router.put(
    "/{lead_id}",
    response_model=LeadResponse
)
def update_lead(
    lead_id: int,
    data: LeadCreate,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("manager")
    )
):

    lead = db.query(Lead).filter(
        Lead.id == lead_id,
        Lead.organization_id == user.organization_id
    ).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    if lead.status != "new":
        raise HTTPException(
            status_code=409,
            detail="Only new leads can currently be edited"
        )

    for field, value in data.model_dump().items():
        setattr(lead, field, value)

    db.commit()
    db.refresh(lead)

    return lead