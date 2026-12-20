import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import Role


def _norm_email(v: str) -> str:
    return v.strip().lower()


class _Password(BaseModel):
    password: str = Field(min_length=10, max_length=128)


class RegisterRequest(_Password):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    organization_name: str = Field(min_length=1, max_length=200)

    _email = field_validator("email", mode="after")(_norm_email)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    _email = field_validator("email", mode="after")(_norm_email)


class CreateUserRequest(_Password):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    role: Role = Role.ENGINEER

    _email = field_validator("email", mode="after")(_norm_email)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    email: str
    role: Role
    organization_id: uuid.UUID
    created_at: datetime


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str


class MeResponse(UserOut):
    organization: OrganizationOut


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
