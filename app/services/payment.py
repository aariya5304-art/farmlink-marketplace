"""
Direct UPI payment helpers.
FarmLink does not process or independently verify bank transactions.
The buyer pays the farmer outside FarmLink and submits the UPI UTR/reference.
The relevant farmer(s) then acknowledge receipt.
"""
from typing import Optional
def create_payment_order(
    amount: float,
    currency: str = "INR",
    receipt: Optional[str] = None,
    notes: Optional[dict] = None,
):
    """
    Compatibility helper retained for callers that may still import this
    function. Direct UPI payments do not create a gateway payment order.
    """
    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")
    return {
        "amount": int(round(amount * 100)),
        "currency": currency,
        "receipt": receipt,
        "notes": notes or {},
        "payment_method": "upi_direct",
        "is_mock": True,
    }
