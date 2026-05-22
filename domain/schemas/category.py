from pydantic import BaseModel
from typing import Optional


class CategoryCreate(BaseModel):
    """Used when adding a new category — admin upload endpoint (multipart form)."""
    name: str


class CategoryUpdate(BaseModel):
    """Used when updating an existing category — admin upload endpoint (multipart form)."""
    name: str


class CategoryResponse(BaseModel):
    """Returned to the client — photo is a full URL served by Nginx."""
    id: int
    name: str
    photo: Optional[str] = None     # full media URL

    class Config:
        from_attributes = True
