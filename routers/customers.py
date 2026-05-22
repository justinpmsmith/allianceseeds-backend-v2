from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from dependencies import get_db
from handlers.customer_handler import CustomerHandler
from domain.schemas.response import ApiResponse
from config import get_settings, Settings

router = APIRouter()


class ContactUsRequest(BaseModel):
    name: str
    surname: str
    cell: str
    email: str
    message: str


class SellSomethingRequest(BaseModel):
    name: str
    surname: str
    cell: str
    email: str
    description: str
    price: str
    images: Optional[list[str]] = []    # base64 strings — emailed only, never stored


def get_handler(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CustomerHandler:
    return CustomerHandler(db, settings)


# ------------------------------------------------------------------
# Client endpoints
# ------------------------------------------------------------------

@router.post("/client/contactUs")
def contact_us(
    request: ContactUsRequest,
    handler: CustomerHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.contact_us(
        name=request.name,
        surname=request.surname,
        cell=request.cell,
        email=request.email,
        message=request.message,
    )


@router.post("/client/sellSomething")
def sell_something(
    request: SellSomethingRequest,
    handler: CustomerHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.sell_something(
        name=request.name,
        surname=request.surname,
        cell=request.cell,
        email=request.email,
        description=request.description,
        price=request.price,
        images=request.images,
    )
