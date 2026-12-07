from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict
from pydantic import Field, field_validator
from app.schemas.base import PasswordMixin


class UserResponse(BaseModel):
    """Schema for user response data"""
    id: UUID
    username: str
    email: EmailStr
    first_name: str
    last_name: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)  # Enable mapping from ORM objects

class UserRead(UserResponse):
    """Schema for returning user data without password hashes."""
    pass


class Token(BaseModel):
    """Schema for authentication token response"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "token_type": "bearer",
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "username": "johndoe",
                    "email": "john.doe@example.com",
                    "first_name": "John",
                    "last_name": "Doe",
                    "is_active": True,
                    "is_verified": False,
                    "created_at": "2025-01-01T00:00:00",
                    "updated_at": "2025-01-08T12:00:00",
                },
            }
        }
    )


class TokenData(BaseModel):
    """Schema for JWT token payload"""
    user_id: Optional[UUID] = None


class UserLogin(BaseModel):
    """Schema for user login"""
    username: str
    password: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "johndoe123",
                "password": "SecurePass123",
            }
        }
    )

class ProfileUpdate(BaseModel):
    """Validate changes to the authenticated user's profile."""

    username: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(max_length=120)
    current_password: str = Field(
        min_length=1,
        max_length=128,
    )

    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
    )

    @field_validator("username", mode="before")
    @classmethod
    def strip_username(cls, value):
        return value.strip() if isinstance(value, str) else value

class PasswordChange(BaseModel):
    """Validate a user's password change request."""

    current_password: str = Field(
        min_length=1,
        max_length=128,
    )

    new_password: str = Field(
        min_length=8,
        max_length=72,
    )

    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
    )
    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, password: str) -> str:
        """Validate password strength and bcrypt byte limit."""

        if len(password.encode("utf-8")) > 72:
            raise ValueError(
                "Password must not exceed 72 UTF-8 bytes"
            )

        return PasswordMixin.validate_password(password)