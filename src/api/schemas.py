from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrmBase(BaseModel):
    """Base for schemas built from SQLAlchemy objects."""

    model_config = ConfigDict(from_attributes=True)


# --- Accounts ---
class AccountPublic(OrmBase):
    id: int
    balance: Decimal


# --- Users ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)
    full_name: str | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(default=None, max_length=72)
    full_name: str | None = None


class UserPublic(OrmBase):
    id: int
    email: EmailStr
    full_name: str | None


class UserWithAccounts(UserPublic):
    accounts: list[AccountPublic] = Field(default_factory=list)


# --- Payments ---
class PaymentPublic(OrmBase):
    id: int
    transaction_id: str
    amount: Decimal
    account_id: int
    created_at: datetime


# --- Auth ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
