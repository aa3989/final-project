from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.base import UserCreate
from app.schemas.user import (
    UserLogin,
    Token,
    UserResponse,
    ProfileUpdate,
    PasswordChange,
)
from app.auth.dependencies import get_current_active_user

router = APIRouter(prefix="/users", tags=["Users"])

auth_router = APIRouter(tags=["Authentication"])

@auth_router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
):
    try:
        user = User.register(db, payload.model_dump())
        db.commit()
        db.refresh(user)
        return user

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists",
        ) from exc

@auth_router.post(
    "/login",
    response_model=Token,
    status_code=status.HTTP_200_OK,
)

@router.post(
    "/login",
    response_model=Token,
    status_code=status.HTTP_200_OK,
)
def login_user(
    payload: UserLogin,
    db: Session = Depends(get_db),
):
    user_data = User.authenticate(
        db,
        payload.username,
        payload.password,
    )

    if user_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user_data

@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    return current_user

def get_profile_user(
    db: Session,
    current_user: UserResponse,
) -> User:
    """Retrieve the authenticated user's database record."""

    user = db.get(User, current_user.id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    return user

@router.put("/me", response_model=UserResponse)
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Update the authenticated user's username and email."""

    user = get_profile_user(db, current_user)

    # Verify the current password before updating the profile.
    if not user.verify_password(payload.current_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    try:
        # Update username.
        user.username = payload.username

        # Reset email verification if the email has changed.
        if user.email != payload.email:
            user.is_verified = False

        # Update email address.
        user.email = payload.email

        # Save changes to the database.
        db.commit()
        db.refresh(user)

        return user

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists",
        ) from exc

@router.put("/me/password", response_model=UserResponse)
def change_user_password(
    payload: PasswordChange,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Securely change the authenticated user's password."""

    user = get_profile_user(db, current_user)

    try:
        # Reuse password change logic from the User model.
        user.change_password(
            payload.current_password,
            payload.new_password,
        )

        # Save the new password hash.
        db.commit()
        db.refresh(user)

        return user

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

