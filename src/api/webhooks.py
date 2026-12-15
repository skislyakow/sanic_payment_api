import logging

from pydantic import ValidationError
from sanic import Blueprint, Request, json
from sanic.exceptions import InvalidUsage, ServerError

from src.services.payments import PaymentError, PaymentService, PaymentWebhook

logger = logging.getLogger(__name__)

webhook_bp = Blueprint("webhooks", url_prefix="/webhooks")


@webhook_bp.post("/payment")
async def handle_payment_webhook(request: Request):
    payload = request.json
    if not isinstance(payload, dict) or not payload:
        raise InvalidUsage("Empty payload")

    payment_service = PaymentService(request.ctx.session)

    if not payment_service.verify_signature(payload):
        raise InvalidUsage("Invalid signature")

    try:
        payment = PaymentWebhook.model_validate(
            {k: v for k, v in payload.items() if k != "signature"}
        )
    except ValidationError as exc:
        raise InvalidUsage(f"Invalid payload: {exc.errors()}") from exc

    try:
        await payment_service.process_webhook(payment)
    except PaymentError as exc:
        raise InvalidUsage(str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to process payment webhook")
        raise ServerError("Failed to process payment") from exc

    return json({"status": "ok"})
