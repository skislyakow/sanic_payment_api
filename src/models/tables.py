from datetime import datetime
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from src.core.database import Base

Money = sa.Numeric(precision=10, scale=2)


class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(sa.String, unique=True, index=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(sa.String)
    hashed_password: Mapped[str] = mapped_column(sa.String, nullable=False)
    is_admin: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)

    accounts: Mapped[list["Account"]] = relationship(back_populates="user")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email!r})>"


class Account(Base):
    __tablename__ = "accounts"

    balance: Mapped[Decimal] = mapped_column(Money, nullable=False, server_default="0.00")
    user_id: Mapped[int] = mapped_column(sa.ForeignKey("users.id"), nullable=False)

    user: Mapped["User"] = relationship(back_populates="accounts")
    payments: Mapped[list["Payment"]] = relationship(back_populates="account")

    def __repr__(self) -> str:
        return f"<Account(id={self.id}, user_id={self.user_id}, balance={self.balance})>"


class Payment(Base):
    __tablename__ = "payments"

    transaction_id: Mapped[str] = mapped_column(
        sa.String, unique=True, index=True, nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    account_id: Mapped[int] = mapped_column(
        sa.ForeignKey("accounts.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.TIMESTAMP, server_default=func.now(), nullable=False
    )

    account: Mapped["Account"] = relationship(back_populates="payments")

    def __repr__(self) -> str:
        return (
            f"<Payment(id={self.id}, transaction_id={self.transaction_id!r}, "
            f"amount={self.amount})>"
        )
