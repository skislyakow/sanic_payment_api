import hashlib
import hmac
import json
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.models.tables import Account, Payment, User


class PaymentWebhook(BaseModel):
    """Validated payload of an incoming webhook (signature excluded)."""

    transaction_id: str = Field(min_length=1, max_length=255)
    user_id: int = Field(gt=0)
    account_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, le=Decimal("99999999.99"))


class PaymentError(Exception):
    """Raised when a webhook cannot be accepted."""


class PaymentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    def verify_signature(self, payload: dict[str, Any]) -> bool:
        """Verify the HMAC-SHA256 signature over the canonical JSON body."""
        signature = payload.get("signature")
        if not isinstance(signature, str):
            return False

        message = json.dumps(
            {k: v for k, v in payload.items() if k != "signature"},
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        ).encode("utf-8")
        expected = hmac.new(
            settings.SECRET_KEY.encode("utf-8"), message, hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(signature, expected)

    async def process_webhook(self, data: PaymentWebhook) -> None:
        """Credit an account exactly once for the given transaction."""
        user = await self.session.get(User, data.user_id)
        if user is None:
            raise PaymentError("Unknown user_id")

        account = await self.session.scalar(
            select(Account).where(
                Account.id == data.account_id, Account.user_id == data.user_id
            )
        )
        created_account = False
        if account is None:
            if await self.session.scalar(
                select(Account.id).where(Account.id == data.account_id)
            ):
                raise PaymentError("Account does not belong to this user")
            account = Account(
                id=data.account_id,
                user_id=data.user_id,
                balance=Decimal("0.00"),
            )
            self.session.add(account)
            try:
                await self.session.flush()
            except IntegrityError:
                # Another webhook created the account concurrently.
                await self.session.rollback()
                account = await self.session.scalar(
                    select(Account).where(
                        Account.id == data.account_id,
                        Account.user_id == data.user_id,
                    )
                )
                if account is None:
                    raise
            else:
                created_account = True
                # Explicit ids do not advance the SERIAL sequence.
                await self.session.execute(
                    text(
                        "SELECT setval(pg_get_serial_sequence('accounts', 'id'), "
                        "GREATEST((SELECT COALESCE(MAX(id), 1) FROM accounts), 1))"
                    )
                )

        # Claim the transaction atomically: a second webhook with the same id
        # gets no row back and is treated as an already processed duplicate.
        claim = await self.session.execute(
            pg_insert(Payment)
            .values(
                transaction_id=data.transaction_id,
                amount=data.amount,
                account_id=account.id,
            )
            .on_conflict_do_nothing(index_elements=["transaction_id"])
            .returning(Payment.id)
        )
        if claim.scalar_one_or_none() is None:
            if created_account:
                await self.session.rollback()
            return

        # SQL-level increment avoids lost updates from concurrent webhooks.
        await self.session.execute(
            update(Account)
            .where(Account.id == account.id)
            .values(balance=Account.balance + data.amount)
        )
        await self.session.commit()
