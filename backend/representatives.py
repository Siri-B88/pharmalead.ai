from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import User, Representative
from permissions import require_roles
from security import hash_password

from schemas import (
    RepresentativeCreate,
    RepresentativeResponse,
    AvailabilityUpdate
)


router = APIRouter(
    prefix="/representatives",
    tags=["Representatives"]
)


def build_response(rep, user):

    return RepresentativeResponse(
        id=rep.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        organization_id=user.organization_id,
        territory=rep.territory,
        specialization=rep.specialization,
        product_expertise=rep.product_expertise,
        customer_segments=rep.customer_segments,
        experience_years=rep.experience_years,
        max_workload=rep.max_workload,
        is_available=rep.is_available
    )


# Create a representative
@router.post(
    "/",
    response_model=RepresentativeResponse,
    status_code=201
)
def create_representative(
    data: RepresentativeCreate,
    db: Session = Depends(get_db),
    manager: User = Depends(
        require_roles("manager")
    )
):

    email = str(data.email).lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    user = User(
        full_name=data.full_name,
        email=email,
        password_hash=hash_password(data.password),
        role="representative",
        organization_id=manager.organization_id
    )

    try:
        db.add(user)
        db.flush()

        representative = Representative(
            user_id=user.id,
            territory=data.territory,
            specialization=data.specialization,
            product_expertise=data.product_expertise,
            customer_segments=data.customer_segments,
            experience_years=data.experience_years,
            max_workload=data.max_workload,
            is_available=True
        )

        db.add(representative)
        db.commit()

        db.refresh(user)
        db.refresh(representative)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Representative creation conflict"
        )

    return build_response(representative, user)


# List representatives in the manager's organization
@router.get(
    "/",
    response_model=list[RepresentativeResponse]
)
def list_representatives(
    db: Session = Depends(get_db),
    manager: User = Depends(
        require_roles("manager")
    )
):

    results = (
        db.query(Representative, User)
        .join(User, Representative.user_id == User.id)
        .filter(
            User.organization_id == manager.organization_id,
            User.role == "representative"
        )
        .order_by(Representative.id)
        .all()
    )

    return [
        build_response(rep, user)
        for rep, user in results
    ]


# Update representative availability
@router.patch(
    "/{representative_id}/availability",
    response_model=RepresentativeResponse
)
def update_availability(
    representative_id: int,
    data: AvailabilityUpdate,
    db: Session = Depends(get_db),
    manager: User = Depends(
        require_roles("manager")
    )
):

    result = (
        db.query(Representative, User)
        .join(User, Representative.user_id == User.id)
        .filter(
            Representative.id == representative_id,
            User.organization_id == manager.organization_id,
            User.role == "representative"
        )
        .first()
    )

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Representative not found"
        )

    rep, user = result

    rep.is_available = data.is_available

    db.commit()
    db.refresh(rep)

    return build_response(rep, user)