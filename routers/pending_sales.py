from fastapi import APIRouter, Depends, Form
from sqlalchemy.orm import Session
from typing import Optional

from dependencies import get_db, require_admin
from handlers.pending_sale_handler import PendingSaleHandler
from domain.schemas.pending_sale import PendingSaleCreate, PaymentNotification
from domain.schemas.response import ApiResponse
from config import get_settings, Settings

router = APIRouter()


def get_handler(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PendingSaleHandler:
    return PendingSaleHandler(db, settings)


# ------------------------------------------------------------------
# Client endpoints
# ------------------------------------------------------------------

@router.post("/client/createPendingSale")
def create_pending_sale(
    data: PendingSaleCreate,
    handler: PendingSaleHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.create_pending_sale(data)


@router.post("/client/paymentNotify")
def payment_notify(
    # PayFast sends ITN as form data
    m_payment_id: Optional[str] = Form(None),
    payment_status: Optional[str] = Form(None),
    amount_gross: Optional[str] = Form(None),
    pf_payment_id: Optional[str] = Form(None),
    handler: PendingSaleHandler = Depends(get_handler),
) -> ApiResponse:
    notification = PaymentNotification(
        m_payment_id=m_payment_id,
        payment_status=payment_status,
        amount_gross=amount_gross,
        pf_payment_id=pf_payment_id,
    )
    return handler.process_payment_notification(notification)


# ------------------------------------------------------------------
# Admin endpoints
# ------------------------------------------------------------------

@router.get("/admin/getAllPendingSales")
def get_all_pending_sales(
    handler: PendingSaleHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.get_all_pending_sales()
