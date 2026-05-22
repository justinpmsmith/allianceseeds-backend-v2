from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class SoldProductResponse(BaseModel):
    """Returned to admin — photos and document are full URLs served by Nginx."""
    id: int
    dateSold: Optional[datetime] = None
    prodCode: str
    category: str
    name: str
    photos: Optional[list[str]] = None      # list of full media URLs
    price: float
    document: Optional[str] = None          # full media URL
    info: Optional[str] = None
    quantity: int
    customerName: str
    customerEmail: Optional[str] = None
    customerAddress: Optional[str] = None

    class Config:
        from_attributes = True