"""
Authentication endpoints: register, login, me, account closure.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, UserType, Farmer, Buyer, OrderItem
from app.schemas import UserRegister, UserOut, Token
from app.utils.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": {
                    "code": "EMAIL_TAKEN",
                    "message": "An account with this email already exists",
                },
            },
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        name=payload.name,
        phone=payload.phone,
        user_type=UserType(payload.user_type),
    )

    db.add(user)
    db.flush()

    if user.user_type == UserType.farmer:
        db.add(
            Farmer(
                user_id=user.id,
                farm_name=payload.name,
                latitude=0.0,
                longitude=0.0,
            )
        )

    elif user.user_type == UserType.buyer:
        db.add(
            Buyer(
                user_id=user.id,
                business_name=payload.name,
            )
        )

    db.commit()
    db.refresh(user)

    return user


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .filter(User.email == form_data.username)
        .first()
    )

    if not user or not verify_password(
        form_data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": "Incorrect email or password",
                },
            },
        )

    if user.user_type == UserType.farmer:
        farmer = (
            db.query(Farmer)
            .filter(Farmer.user_id == user.id)
            .first()
        )

        if farmer and not farmer.active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "success": False,
                    "error": {
                        "code": "FARMER_ACCOUNT_DEACTIVATED",
                        "message": (
                            "This farmer account has been closed. "
                            "Historical orders and transaction records "
                            "have been preserved."
                        ),
                    },
                },
            )

    token = create_access_token(
        subject=str(user.id),
        extra_claims={
            "user_type": user.user_type.value,
        },
    )

    return Token(
        access_token=token,
        token_type="bearer",
    )


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.delete("/account")
def delete_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.user_type == UserType.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "success": False,
                "error": {
                    "code": "ADMIN_ACCOUNT_PROTECTED",
                    "message": (
                        "Admin accounts cannot be deleted from "
                        "the application."
                    ),
                },
            },
        )

    if current_user.user_type == UserType.farmer:
        farmer = (
            db.query(Farmer)
            .filter(Farmer.user_id == current_user.id)
            .first()
        )

        if not farmer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": {
                        "code": "FARMER_NOT_FOUND",
                        "message": "Farmer profile not found.",
                    },
                },
            )

        order_history_exists = (
            db.query(OrderItem.id)
            .filter(OrderItem.farmer_id == farmer.id)
            .first()
            is not None
        )

        if order_history_exists:
            farmer.active = False

            for product in farmer.products:
                product.available = False

            email = current_user.email

            db.commit()

            return {
                "success": True,
                "status": "deactivated",
                "message": (
                    "Farmer account closed successfully. "
                    "Historical orders and transaction records "
                    "have been preserved."
                ),
                "email": email,
            }

    email = current_user.email

    try:
        db.delete(current_user)
        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "ACCOUNT_DELETE_FAILED",
                    "message": "The account could not be deleted.",
                },
            },
        )

    return {
        "success": True,
        "status": "deleted",
        "message": "Account deleted successfully.",
        "email": email,
    }