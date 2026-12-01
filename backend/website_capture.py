from ai_engine.lead_qualification import qualify_lead
from ai_engine.lead_enrichment import enrich_lead
import hashlib
import secrets
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response
)

from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db

from models import (
    WebsiteIntegration,
    Organization,
    User,
    Lead
)

from permissions import require_roles
from schemas import WebsiteInquiry


router = APIRouter(
    prefix="/integrations/website",
    tags=["Website Lead Capture"]
)

website_key = APIKeyHeader(
    name="X-Website-Key",
    auto_error=False
)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


# Generate or rotate an organization's integration key

@router.post("/key")
def generate_integration_key(
    response: Response,
    db: Session = Depends(get_db),
    manager: User = Depends(
        require_roles("manager")
    )
):

    raw_key = secrets.token_urlsafe(32)

    integration = db.query(
        WebsiteIntegration
    ).filter(
        WebsiteIntegration.organization_id
        == manager.organization_id
    ).first()

    if integration:

        integration.key_hash = hash_key(raw_key)
        integration.is_active = True
        integration.created_by = manager.id

    else:

        integration = WebsiteIntegration(
            organization_id=manager.organization_id,
            created_by=manager.id,
            key_hash=hash_key(raw_key),
            is_active=True
        )

        db.add(integration)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Integration setup conflict"
        )

    response.headers["Cache-Control"] = "no-store"

    return {
        "message": "Website integration key generated",
        "api_key": raw_key,
        "header": "X-Website-Key"
    }


# Receive an automatic website inquiry

@router.post("/inquiries", status_code=201)
def capture_website_inquiry(
    data: WebsiteInquiry,
    response: Response,
    api_key: str | None = Depends(website_key),
    db: Session = Depends(get_db)
):

    if not api_key:

        raise HTTPException(
            status_code=401,
            detail="Integration key required"
        )

    integration = db.query(
        WebsiteIntegration
    ).filter(
        WebsiteIntegration.key_hash == hash_key(api_key),
        WebsiteIntegration.is_active.is_(True)
    ).first()

    if not integration:

        raise HTTPException(
            status_code=401,
            detail="Invalid integration key"
        )

    organization_id = integration.organization_id

    organization = db.get(
        Organization,
        organization_id
    )

    owner = db.get(
        User,
        integration.created_by
    )

    if (
        not organization
        or not organization.is_active
        or not owner
        or not owner.is_active
        or owner.role != "manager"
        or owner.organization_id != organization_id
    ):

        raise HTTPException(
            status_code=403,
            detail="Integration is not authorized"
        )

    # Prevent duplicate webhook deliveries

    # Prevent duplicate webhook deliveries

    existing = db.query(Lead).filter(
        Lead.organization_id == organization_id,
        Lead.website_event_id == data.event_id
    ).first()

    if existing:
        response.status_code = 200

        return {
            "message": "Inquiry already captured",
            "lead_id": existing.id,
            "duplicate_delivery": True
        }

    # Create the lead object

    lead = Lead(
        organization_id=organization_id,
        created_by=integration.created_by,
        website_event_id=data.event_id,
        company_name=data.company_name,
        contact_name=data.contact_name,
        email=data.email,
        phone=data.phone,
        city=data.city,
        state=data.state,
        customer_type="Other",
        product_interest=[],
        purchase_intent="unknown",
        engagement_level="unknown",
        source="website",
        consent_status="unknown",
        status="new",
        notes=data.inquiry_text
    )

    # Automatically enrich the lead

    enrich_lead(lead)
    qualify_lead(lead)

    # Save enriched lead to PostgreSQL

    try:
        db.add(lead)
        db.commit()
        db.refresh(lead)

    except IntegrityError:

        db.rollback()

        existing = db.query(Lead).filter(
            Lead.organization_id == organization_id,
            Lead.website_event_id == data.event_id
        ).first()

        if existing:

            response.status_code = 200

            return {
                "message": "Inquiry already captured",
                "lead_id": existing.id,
                "duplicate_delivery": True
            }

        raise

    return {
        "message": "Website lead captured successfully",
        "lead_id": lead.id,
        "source": "website",
        "status": lead.status,
        "duplicate_delivery": False
    }