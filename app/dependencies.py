"""
FastAPI authentication and ownership dependencies.
"""

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Buyer, Farmer, UserType
from app.utils.security import get_current_user


def get_current_user_dependency(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Return the authenticated user from the database.
    """

    user = (
        db.query(User)
        .filter(User.id == current_user.id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": "Authenticated user was not found",
                },
            },
        )

    return user


def require_buyer(
    user: User = Depends(get_current_user_dependency),
) -> User:
    """
    Require the authenticated user to have the buyer role.
    """

    if user.user_type != UserType.buyer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "success": False,
                "error": {
                    "code": "BUYER_REQUIRED",
                    "message": "Buyer account required",
                },
            },
        )

    return user


def require_farmer(
    user: User = Depends(get_current_user_dependency),
) -> User:
    """
    Require the authenticated user to have the farmer role.
    """

    if user.user_type != UserType.farmer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "success": False,
                "error": {
                    "code": "FARMER_REQUIRED",
                    "message": "Farmer account required",
                },
            },
        )

    return user


def require_admin(
    user: User = Depends(get_current_user_dependency),
) -> User:
    """
    Require the authenticated user to have the admin role.
    """

    if user.user_type != UserType.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "success": False,
                "error": {
                    "code": "ADMIN_REQUIRED",
                    "message": "Admin account required",
                },
            },
        )

    return user


def get_owned_buyer(
    db: Session = Depends(get_db),
    user: User = Depends(require_buyer),
) -> Buyer:
    """
    Return the Buyer profile belonging to the authenticated user.
    """

    buyer = (
        db.query(Buyer)
        .filter(Buyer.user_id == user.id)
        .first()
    )

    if not buyer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "success": False,
                "error": {
                    "code": "BUYER_NOT_FOUND",
                    "message": "Buyer profile not found",
                },
            },
        )

    return buyer


def get_owned_farmer(
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
) -> Farmer:
    """
    Return the Farmer profile belonging to the authenticated user.
    """

    farmer = (
        db.query(Farmer)
        .filter(Farmer.user_id == user.id)
        .first()
    )

    if not farmer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "success": False,
                "error": {
                    "code": "FARMER_NOT_FOUND",
                    "message": "Farmer profile not found",
                },
            },
        )

    return farmer