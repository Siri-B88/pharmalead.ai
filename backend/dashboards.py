from models import Representative
from sqlalchemy.orm import Session
from database import get_db
from models import Organization
from fastapi import APIRouter, Depends
from fastapi import HTTPException
from models import User
from permissions import require_roles


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboards"]
)


# Software Admin Dashboard
@router.get("/admin")
def admin_dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("admin")
    )
):

    total_organizations = db.query(
        Organization
    ).count()

    active_organizations = db.query(
        Organization
    ).filter(
        Organization.is_active.is_(True)
    ).count()

    total_users = db.query(User).count()

    total_managers = db.query(User).filter(
        User.role == "manager"
    ).count()

    total_representatives = db.query(User).filter(
        User.role == "representative"
    ).count()

    recent_organizations = (
        db.query(Organization)
        .order_by(Organization.id.desc())
        .limit(10)
        .all()
    )

    return {
        "dashboard": "Software Admin Dashboard",
        "welcome": user.full_name,
        "role": user.role,

        "overview": {
            "total_organizations": total_organizations,
            "active_organizations": active_organizations,
            "total_users": total_users,
            "total_managers": total_managers,
            "total_representatives": total_representatives,

            "recent_organizations": [
                {
                    "id": org.id,
                    "name": org.name,
                    "is_active": org.is_active
                }
                for org in recent_organizations
            ]
        }
    }


# Sales Management Dashboard
@router.get("/manager")
def manager_dashboard(
    user: User = Depends(
        require_roles("manager")
    )
):

    return {
        "dashboard": "Sales Management Dashboard",
        "welcome": user.full_name,
        "role": user.role,
        "organization_id": user.organization_id
    }


# Sales Representative Dashboard
@router.get("/representative")
def representative_dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("representative")
    )
):

    rep = db.query(Representative).filter(
        Representative.user_id == user.id
    ).first()

    if not rep:
        raise HTTPException(
            status_code=404,
            detail="Representative profile not found"
        )

    return {
        "dashboard": "Sales Representative Dashboard",
        "welcome": user.full_name,
        "role": user.role,
        "organization_id": user.organization_id,

        "representative_profile": {
            "id": rep.id,
            "full_name": user.full_name,
            "email": user.email,
            "territory": rep.territory,
            "specialization": rep.specialization,
            "product_expertise": rep.product_expertise,
            "customer_segments": rep.customer_segments,
            "experience_years": rep.experience_years,
            "max_workload": rep.max_workload,
            "is_available": rep.is_available
        }
    }