from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ProductCreate(BaseModel):
    """Used when adding a new product — admin upload endpoint (multipart form)."""
    prod_code: str
    category: str
    name: str
    price: float
    quantity: int
    info: Optional[str] = None


class ProductUpdate(BaseModel):
    """Used when updating an existing product — admin upload endpoint (multipart form)."""
    prod_code: str
    category: str
    name: str
    price: float
    quantity: int
    info: Optional[str] = None


class ProductResponse(BaseModel):
    """Returned to the client — photos and document are full URLs served by Nginx."""
    id: int
    prodCode: str
    category: str
    name: str
    photos: Optional[list[str]] = None     # list of full media URLs
    price: float
    document: Optional[str] = None         # full media URL
    info: Optional[str] = None
    quantity: int
    insertTime: Optional[datetime] = None

    class Config:
        from_attributes = True


class ProductsSoldRequest(BaseModel):
    """Sent by the client when a direct purchase is made (non-PayFast flow)."""
    name: str
    address: Optional[str] = None
    totalPrice: float
    shipping_fee: Optional[int] = None
    prodCodes: list[str]
    email: Optional[str] = None
    cell: Optional[str] = None