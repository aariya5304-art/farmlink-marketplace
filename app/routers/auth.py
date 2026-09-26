"""
Authentication endpoints: register, login, me.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, UserType, Farmer, Buyer
from app.schemas import UserRegister, UserOut, Token, LoginRequest
from app.utils.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"success": False, "error": {"code": "EMAIL_TAKEN", "message": "An account with this email already exists"}},
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        name=payload.name,
        phone=payload.phone,
        user_type=UserType(payload.user_type),
    )
    db.add(user)
    db.flush()  # assigns user.id before we create the role-specific row

    # Create a bare role profile the user fills in via /farmers/profile or
    # /buyers/profile. Coordinates default to 0 and must be set before a
    # farmer can take part in matching.
    if user.user_type == UserType.farmer:
        db.add(Farmer(user_id=user.id, farm_name=payload.name, latitude=0.0, longitude=0.0))
    elif user.user_type == UserType.buyer:
        db.add(Buyer(user_id=user.id, business_name=payload.name))

    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"success": False, "error": {"code": "INVALID_CREDENTIALS", "message": "Incorrect email or password"}},
        )
    token = create_access_token(subject=str(user.id), extra_claims={"user_type": user.user_type.value})
    return Token(access_token=token)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
