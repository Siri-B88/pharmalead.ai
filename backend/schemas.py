from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import ConfigDict
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):

    organization_name: str = Field(
        min_length=2,
        max_length=200
    )

    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    email: EmailStr

    password: str = Field(
        min_length=12,
        max_length=128
    )


class LoginRequest(BaseModel):

    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=128
    )


class TokenResponse(BaseModel):

    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):

    id: int
    full_name: str
    email: EmailStr
    role: str
    organization_id: int | None
class RepresentativeDetails(BaseModel):

    territory: str = Field(
        min_length=2,
        max_length=150
    )

    specialization: str = Field(
        min_length=2,
        max_length=150
    )

    product_expertise: list[str] = Field(
        default_factory=list,
        max_length=30
    )

    customer_segments: list[str] = Field(
        default_factory=list,
        max_length=20
    )

    experience_years: int = Field(
        default=0,
        ge=0,
        le=60
    )

    max_workload: int = Field(
        default=25,
        ge=1,
        le=500
    )


class RepresentativeCreate(RepresentativeDetails):

    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    email: EmailStr

    password: str = Field(
        min_length=12,
        max_length=128
    )


class RepresentativeResponse(RepresentativeDetails):

    id: int
    user_id: int
    full_name: str
    email: EmailStr
    organization_id: int
    is_available: bool


class AvailabilityUpdate(BaseModel):

    is_available: bool
class LeadCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    company_name: str = Field(
        min_length=2,
        max_length=200
    )

    contact_name: str | None = Field(
        default=None, max_length=150
    )

    email: EmailStr | None = None

    phone: str | None = Field(
        default=None, max_length=25
    )

    customer_type: Literal[
        "Hospital",
        "Clinic",
        "Laboratory",
        "Pharmacy",
        "Distributor",
        "HCP",
        "Research Institution",
        "Other"
    ]

    city: str | None = Field(
        default=None, max_length=100
    )

    state: str | None = Field(
        default=None, max_length=100
    )

    specialty: str | None = Field(
        default=None, max_length=150
    )

    product_interest: list[str] = Field(
        default_factory=list,
        max_length=30
    )

    estimated_value: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=15,
        decimal_places=2
    )

    currency: Literal["INR"] = "INR"

    purchase_intent: Literal[
        "unknown",
        "inquiry",
        "demo_request",
        "quotation_request",
        "ready_to_purchase"
    ] = "unknown"

    engagement_level: Literal[
        "unknown",
        "low",
        "medium",
        "high"
    ] = "unknown"

    source: Literal[
        "manual",
        "website",
        "conference",
        "campaign",
        "field_sales",
        "distributor",
        "webinar",
        "crm",
        "csv",
        "business_card",
        "document"
    ] = "manual"

    notes: str | None = Field(
        default=None,
        max_length=2000
    )


class LeadResponse(LeadCreate):
    assigned_representative_id: int | None = None

    assignment_score: Decimal | None = None

    assigned_at: datetime | None = None
    model_config = ConfigDict(
        from_attributes=True
    )
    extraction_method: str | None = None
    extraction_evidence: dict | None = None

    id: int
    organization_id: int
    created_by: int
    consent_status: str
    status: str

    created_at: datetime | None
    updated_at: datetime | None
    qualification_score: Decimal | None = None

    priority: str | None = None

    qualification_status: str | None = None

    scoring_details: dict | None = None

    scored_at: datetime | None = None

class WebsiteInquiry(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    event_id: str = Field(
        min_length=1,
        max_length=100
    )

    company_name: str = Field(
        min_length=2,
        max_length=200
    )

    contact_name: str | None = Field(
        default=None,
        max_length=150
    )

    email: EmailStr | None = None

    phone: str | None = Field(
        default=None,
        max_length=25
    )

    city: str | None = Field(
        default=None,
        max_length=100
    )

    state: str | None = Field(
        default=None,
        max_length=100
    )

    inquiry_text: str = Field(
        min_length=5,
        max_length=2000
    )