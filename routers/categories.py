from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional

from dependencies import get_db, require_admin
from handlers.category_handler import CategoryHandler
from domain.schemas.category import CategoryCreate, CategoryUpdate
from domain.schemas.response import ApiResponse
from config import get_settings, Settings

router = APIRouter()


def get_handler(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CategoryHandler:
    return CategoryHandler(db, settings)


# ------------------------------------------------------------------
# Admin endpoints
# ------------------------------------------------------------------

@router.post("/admin/addCategory")
async def add_category(
    name: str = Form(...),
    image: Optional[UploadFile] = File(None),
    handler: CategoryHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    data = CategoryCreate(name=name)
    return await handler.add_category(data, image)


@router.post("/admin/updateCategory")
async def update_category(
    name: str = Form(...),
    image: Optional[UploadFile] = File(None),
    handler: CategoryHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    data = CategoryUpdate(name=name)
    return await handler.update_category(data, image)


@router.delete("/admin/deleteCategoryByName")
def delete_category_by_name(
    name: str,
    handler: CategoryHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.delete_category_by_name(name)


# ------------------------------------------------------------------
# Client endpoints
# ------------------------------------------------------------------

@router.get("/client/getAllCategories")
def get_all_categories(
    handler: CategoryHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.get_all_categories()


@router.get("/client/getCategoryNames")
def get_category_names(
    handler: CategoryHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.get_category_names()


@router.get("/client/getCategoryByName")
def get_category_by_name(
    name: str,
    handler: CategoryHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.get_category_by_name(name)
