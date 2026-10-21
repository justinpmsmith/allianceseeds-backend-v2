from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class PendingSaleCreate(BaseModel):
    """Sent by the client when initiating a PayFast payment."""
    paymentId: str
    prodCodes: list[str]
    name: str
    address: Optional[str] = None
    postal: Optional[str] = None
    totalPrice: Optional[float] = None
    shipping_fee: Optional[int] = None
    email: Optional[str] = None
    cell: Optional[str] = None


class PaymentNotification(BaseModel):
    """
    Received from PayFast ITN (Instant Transaction Notification).
    PayFast sends this as form data to the paymentNotify endpoint.
    """
    m_payment_id: Optional[str] = None
    payment_status: Optional[str] = None
    amount_gross: Optional[str] = None
    pf_payment_id: Optional[str] = None


class PendingSaleResponse(BaseModel):
    """Returned to the client after creating a pending sale."""
    id: int
    paymentId: str
    prodCodes: str
    name: str
    address: Optional[str] = None
    postal: Optional[str] = None
    totalPrice: Optional[float] = None
    shipping_fee: Optional[int] = None
    email: Optional[str] = None
    cell: Optional[str] = None
    insertTime: Optional[datetime] = None

    class Config:
        from_attributes = True