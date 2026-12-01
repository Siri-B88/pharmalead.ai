import jwt

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import User, Organization

from schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse
)

from security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

bearer_scheme = HTTPBearer(auto_error=False)

DUMMY_HASH = hash_password("DummyTestPassword123")


def unauthorized():
    return HTTPException(
        status_code=401,
        detail="Invalid credentials or token",
        headers={"WWW-Authenticate": "Bearer"}
    )


def account_is_active(user, db):

    if not user or not user.is_active:
        return False

    if user.organization_id is not None:
        org = db.get(
            Organization,
            user.organization_id
        )

        return bool(org and org.is_active)

    return user.role == "admin"


# Register an organization and its manager
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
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

    organization = Organization(
        name=data.organization_name.strip()
    )

    try:
        db.add(organization)
        db.flush()

        user = User(
            full_name=data.full_name.strip(),
            email=email,
            password_hash=hash_password(
                data.password
            ),
            role="manager",
            organization_id=organization.id
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Registration conflict"
        )

    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        organization_id=user.organization_id
    )


# Login
@router.post(
    "/login",
    response_model=TokenResponse
)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.email == str(data.email).lower()
    ).first()

    stored_hash = (
        user.password_hash if user else DUMMY_HASH
    )

    valid_password = verify_password(
        data.password,
        stored_hash
    )

    if not valid_password or not account_is_active(
        user, db
    ):
        raise unauthorized()

    return TokenResponse(
        access_token=create_access_token(user.id)
    )


# Verify the authenticated user
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):

    if credentials is None:
        raise unauthorized()

    try:
        payload = decode_access_token(
            credentials.credentials
        )

        user_id = int(payload["sub"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError
    ):
        raise unauthorized()

    user = db.get(User, user_id)

    if not account_is_active(user, db):
        raise unauthorized()

    return user


# Protected user profile
@router.get(
    "/me",
    response_model=UserResponse
)
def get_profile(
    user: User = Depends(get_current_user)
):

    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        organization_id=user.organization_id
    )