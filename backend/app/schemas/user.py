from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

# Names: spaces around are removed, then 1-100 characters must remain
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

PASSWORD_MIN = 8
PASSWORD_MAX_BYTES = 72  # bcrypt only uses the first 72 bytes


def normalize_email(value):
    """' Bob@Example.COM ' -> 'bob@example.com' so one address is one account."""
    return value.strip().lower() if isinstance(value, str) else value


# Schema for incoming registration requests
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN)
    first_name: Name
    last_name: Name

    _normalize_email = field_validator("email", mode="before")(normalize_email)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > PASSWORD_MAX_BYTES:
            raise ValueError(f"Password must be at most {PASSWORD_MAX_BYTES} bytes")
        return value


# Schema for outgoing responses (no password included!)
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    first_name: str
    last_name: str
    created_at: datetime

    # Lets Pydantic read data from a SQLAlchemy User object
    model_config = ConfigDict(from_attributes=True)


# Schema for incoming login requests.
# No length rule on the password here, so accounts created before the rule can still log in.
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

    _normalize_email = field_validator("email", mode="before")(normalize_email)


# Schema for the token we send back after login
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Schema for profile updates: every field is optional
class UserUpdate(BaseModel):
    first_name: Name | None = None
    last_name: Name | None = None
