"""
Stripe payment integration.

When STRIPE_SECRET_KEY is not set, this runs in a documented dev/mock
mode: create_payment_intent() returns a fake reference (prefixed
"mock_pi_") and no client secret, and verify_payment() treats that fake
reference as immediately paid. This lets the rest of the order flow
(confirm -> verify -> farmers see the confirmed order) be exercised
end-to-end without a real Stripe account. Every response carries an
is_mock flag so the frontend can make clear this isn't a real charge.
"""
import uuid
from typing import Optional, Tuple

import stripe

from app.config import get_settings

settings = get_settings()

if settings.stripe_configured:
    stripe.api_key = settings.stripe_secret_key


def create_payment_intent(amount: float, currency: str = "inr", metadata: Optional[dict] = None) -> Tuple[Optional[str], str, bool]:
    """
    Returns (client_secret, payment_reference, is_mock).
    `amount` is in the currency's major unit (e.g. rupees) -- Stripe wants
    the smallest unit (e.g. paise), so we convert.
    """
    if not settings.stripe_configured:
        reference = f"mock_pi_{uuid.uuid4().hex[:24]}"
        return None, reference, True

    intent = stripe.PaymentIntent.create(
        amount=int(round(amount * 100)),
        currency=currency,
        metadata=metadata or {},
    )
    return intent.client_secret, intent.id, False


def verify_payment(payment_reference: str) -> Tuple[bool, bool]:
    """
    Returns (is_paid, is_mock).
    A "mock_pi_..." reference (from create_payment_intent's dev mode) is
    always treated as paid -- it stands in for Stripe's real confirmation
    during local development, when no Stripe account is configured.
    """
    if payment_reference.startswith("mock_pi_"):
        return True, True

    if not settings.stripe_configured:
        return False, True

    intent = stripe.PaymentIntent.retrieve(payment_reference)
    return intent.status == "succeeded", False
