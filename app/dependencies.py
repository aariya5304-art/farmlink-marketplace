"""
Reusable FastAPI dependencies: current user resolution and role guards.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserType
from app.utils.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"success": False, "error": {"code": "INVALID_CREDENTIALS", "message": "Could not validate credentials"}},
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_error
    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_error
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise credentials_error
    return user


def require_role(*roles: UserType):
    def _checker(user: User = Depends(get_current_user)) -> User:
        if user.user_type not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"success": False, "error": {"code": "FORBIDDEN", "message": "You do not have access to this resource"}},
            )
        return user
    return _checker


require_farmer = require_role(UserType.farmer)
require_buyer = require_role(UserType.buyer)
require_admin = require_role(UserType.admin)
