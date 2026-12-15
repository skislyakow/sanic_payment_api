import hashlib
import hmac
import json
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.core.config import settings
from src.services.payments import PaymentService, PaymentWebhook


def _signed(payload: dict) -> dict:
    message = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    payload["signature"] = hmac.new(
        settings.SECRET_KEY.encode(), message, hashlib.sha256
    ).hexdigest()
    return payload


def test_valid_signature():
    payload = _signed(
        {
            "transaction_id": "txn-1",
            "user_id": 1,
            "account_id": 1,
            "amount": 100.00,
        }
    )
    assert PaymentService(None).verify_signature(payload)


def test_tampered_payload_is_rejected():
    payload = _signed({"transaction_id": "txn-1", "amount": 100.00})
    payload["amount"] = 999.00
    assert not PaymentService(None).verify_signature(payload)


def test_missing_signature_is_rejected():
    assert not PaymentService(None).verify_signature({"transaction_id": "txn-1"})


def test_webhook_schema_rejects_non_positive_amount():
    with pytest.raises(ValidationError):
        PaymentWebhook(
            transaction_id="txn-1",
            user_id=1,
            account_id=1,
            amount=Decimal(-1),
        )


def test_webhook_schema_accepts_valid_payload():
    payment = PaymentWebhook(
        transaction_id="txn-1", user_id=1, account_id=1, amount=Decimal("100.00")
    )
    assert payment.amount == Decimal("100.00")
