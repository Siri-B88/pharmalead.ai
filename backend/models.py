from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    ForeignKey,
    DateTime,
    CheckConstraint,
    UniqueConstraint,
    Numeric,
    JSON,
    func
)

from database import Base
from sqlalchemy import Date

# ==================================================
# 1. ORGANIZATION MODEL
# ==================================================

class Organization(Base):

    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True)

    name = Column(String(200), nullable=False)

    email = Column(String(255), unique=True)

    phone = Column(String(20))

    address = Column(String(500))

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


# ==================================================
# 2. USER MODEL
# ==================================================

class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        index=True
    )

    full_name = Column(
        String(150),
        nullable=False
    )

    email = Column(
        String(255),
        unique=True,
        nullable=False
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    role = Column(
        String(30),
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (

        CheckConstraint(
            "role IN ('admin', 'manager', 'representative')",
            name="valid_user_role"
        ),

        CheckConstraint(
            "(role = 'admin' AND organization_id IS NULL) OR "
            "(role IN ('manager', 'representative') "
            "AND organization_id IS NOT NULL)",
            name="valid_organization_membership"
        ),

    )


# ==================================================
# 3. SALES REPRESENTATIVE MODEL
# ==================================================

class Representative(Base):

    __tablename__ = "representatives"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    territory = Column(
        String(150),
        nullable=False
    )

    specialization = Column(
        String(150),
        nullable=False
    )

    product_expertise = Column(
        JSON,
        default=list,
        nullable=False
    )

    customer_segments = Column(
        JSON,
        default=list,
        nullable=False
    )

    experience_years = Column(
        Integer,
        default=0,
        nullable=False
    )

    max_workload = Column(
        Integer,
        default=25,
        nullable=False
    )

    is_available = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (

        CheckConstraint(
            "experience_years >= 0",
            name="valid_experience_years"
        ),

        CheckConstraint(
            "max_workload > 0",
            name="valid_max_workload"
        ),

    )


# ==================================================
# 4. LEAD MODEL
# ==================================================

class Lead(Base):

    __tablename__ = "leads"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    # ----------------------------------------------
    # Customer information
    # ----------------------------------------------

    company_name = Column(
        String(200),
        nullable=False
    )

    contact_name = Column(String(150))

    email = Column(
        String(255),
        index=True
    )

    phone = Column(String(25))

    customer_type = Column(
        String(50),
        nullable=False
    )

    city = Column(String(100))

    state = Column(String(100))

    specialty = Column(String(150))

    product_interest = Column(
        JSON,
        default=list,
        nullable=False
    )

    # ----------------------------------------------
    # Business potential
    # ----------------------------------------------

    estimated_value = Column(
        Numeric(15, 2),
        nullable=True
    )

    currency = Column(
        String(3),
        default="INR",
        nullable=False
    )

    purchase_intent = Column(
        String(50),
        default="unknown",
        nullable=False
    )

    engagement_level = Column(
        String(20),
        default="unknown",
        nullable=False
    )

    # ----------------------------------------------
    # Lead capture and consent
    # ----------------------------------------------

    source = Column(
        String(50),
        nullable=False
    )

    consent_status = Column(
        String(20),
        default="unknown",
        nullable=False
    )

    notes = Column(String(2000))

    status = Column(
        String(30),
        default="new",
        nullable=False
    )

    # ----------------------------------------------
    # Automatic website capture
    # ----------------------------------------------

    website_event_id = Column(
        String(100),
        nullable=True
    )

    # ----------------------------------------------
    # NLP extraction and enrichment
    # ----------------------------------------------

    extraction_method = Column(
        String(50),
        nullable=True
    )

    extraction_evidence = Column(
        JSON,
        nullable=True
    )

    # ----------------------------------------------
    # PHASE 3: LEAD QUALIFICATION AND SCORING
    # ----------------------------------------------

    qualification_score = Column(
        Numeric(5, 2),
        nullable=True
    )

    priority = Column(
        String(20),
        nullable=True
    )

    qualification_status = Column(
        String(30),
        nullable=True
    )

    scoring_details = Column(
        JSON,
        nullable=True
    )

    scored_at = Column(
        DateTime(timezone=True),
        nullable=True
    )
        # PHASE 4: INTELLIGENT ASSIGNMENT

    assigned_representative_id = Column(
        Integer,
        ForeignKey("representatives.id"),
        nullable=True,
        index=True
    )

    assignment_score = Column(
        Numeric(5, 2),
        nullable=True
    )

    assignment_details = Column(
        JSON,
        nullable=True
    )

    assigned_at = Column(
        DateTime(timezone=True),
        nullable=True
    )
    # ----------------------------------------------
    # Timestamps
    # ----------------------------------------------

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    # ----------------------------------------------
    # Database constraints
    # ----------------------------------------------

    __table_args__ = (

        UniqueConstraint(
            "organization_id",
            "website_event_id",
            name="unique_website_event"
        ),

        CheckConstraint(
            "estimated_value >= 0",
            name="valid_estimated_value"
        ),

        CheckConstraint(
            "engagement_level IN "
            "('unknown', 'low', 'medium', 'high')",
            name="valid_engagement_level"
        ),

        CheckConstraint(
            "consent_status IN "
            "('unknown', 'granted', 'denied', 'revoked')",
            name="valid_consent_status"
        ),

        CheckConstraint(
            "status IN "
            "('new', 'enriched', 'qualified', "
            "'unqualified', 'assigned', 'contacted', "
            "'opportunity', 'converted', 'lost')",
            name="valid_lead_status"
        ),

    )


# ==================================================
# 5. WEBSITE INTEGRATION MODEL
# ==================================================

class WebsiteIntegration(Base):

    __tablename__ = "website_integrations"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        unique=True,
        nullable=False
    )

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    key_hash = Column(
        String(64),
        unique=True,
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
class Notification(Base):

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    recipient_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False
    )

    notification_type = Column(
        String(50),
        nullable=False
    )

    title = Column(
        String(150),
        nullable=False
    )

    message = Column(
        String(500),
        nullable=False
    )

    read_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
class AssignmentHistory(Base):

    __tablename__ = "assignment_history"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False,
        index=True
    )

    previous_representative_id = Column(
        Integer,
        ForeignKey("representatives.id"),
        nullable=True
    )

    new_representative_id = Column(
        Integer,
        ForeignKey("representatives.id"),
        nullable=False
    )

    changed_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    assignment_type = Column(
        String(30),
        nullable=False
    )

    reason = Column(
        String(500),
        nullable=False
    )

    match_score = Column(
        Numeric(5, 2),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
class LeadActivity(Base):

    __tablename__ = "lead_activities"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False,
        index=True
    )

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    activity_type = Column(
        String(30),
        nullable=False
    )

    subject = Column(
        String(200),
        nullable=False
    )

    description = Column(
        String(2000),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "activity_type IN "
            "('internal_note', 'call', 'email', "
            "'meeting', 'demo', 'quotation', "
            "'negotiation')",
            name="valid_lead_activity_type"
        ),
    )
class ConsentHistory(Base):

    __tablename__ = "consent_history"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False,
        index=True
    )

    changed_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    previous_status = Column(
        String(20),
        nullable=False
    )

    new_status = Column(
        String(20),
        nullable=False
    )

    evidence_reference = Column(
        String(500),
        nullable=False
    )

    reason = Column(
        String(500),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
class Opportunity(Base):

    __tablename__ = "opportunities"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        unique=True,
        nullable=False
    )

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    title = Column(String(200), nullable=False)

    expected_value = Column(
        Numeric(15, 2),
        nullable=False
    )

    actual_value = Column(
        Numeric(15, 2),
        nullable=True
    )

    currency = Column(
        String(3),
        default="INR",
        nullable=False
    )

    stage = Column(
        String(30),
        default="discovery",
        nullable=False
    )

    expected_close_date = Column(
        Date,
        nullable=True
    )

    close_reason = Column(
        String(500),
        nullable=True
    )

    closed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        CheckConstraint(
            "stage IN ('discovery', 'demo', "
            "'quotation', 'negotiation', 'won', 'lost')",
            name="valid_opportunity_stage"
        ),

        CheckConstraint(
            "expected_value > 0",
            name="valid_opportunity_expected_value"
        ),

        CheckConstraint(
            "actual_value >= 0",
            name="valid_opportunity_actual_value"
        ),

    )
class FollowUpTask(Base):

    __tablename__ = "follow_up_tasks"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False,
        index=True
    )

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    title = Column(String(200), nullable=False)

    description = Column(String(2000))

    task_type = Column(String(30), nullable=False)

    due_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    status = Column(
        String(20),
        default="pending",
        nullable=False
    )

    resolved_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    resolved_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    resolution_note = Column(String(500))

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'cancelled')",
            name="valid_follow_up_status"
        ),

        CheckConstraint(
            "task_type IN ('internal_review', 'call', "
            "'email', 'meeting', 'demo', 'quotation')",
            name="valid_follow_up_type"
        ),
    )