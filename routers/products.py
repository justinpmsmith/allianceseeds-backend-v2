import json
from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import Optional

from dependencies import get_db, require_admin
from handlers.product_handler import ProductHandler
from domain.schemas.product import ProductCreate, ProductUpdate, ProductsSoldRequest
from domain.schemas.response import ApiResponse
from config import get_settings, Settings

router = APIRouter()


def get_handler(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProductHandler:
    return ProductHandler(db, settings)


# ------------------------------------------------------------------
# Admin endpoints
# ------------------------------------------------------------------

@router.post("/admin/addProduct")
async def add_product(
    prod_code: str = Form(...),
    category: str = Form(...),
    name: str = Form(...),
    price: float = Form(...),
    quantity: int = Form(...),
    info: Optional[str] = Form(None),
    images: list[UploadFile] = File(default=[]),
    document: Optional[UploadFile] = File(None),
    handler: ProductHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    data = ProductCreate(
        prod_code=prod_code,
        category=category,
        name=name,
        price=price,
        quantity=quantity,
        info=info,
    )
    return await handler.add_product(data, images, document)


@router.post("/admin/updateProduct")
async def update_product(
    prod_code: str = Form(...),
    category: str = Form(...),
    name: str = Form(...),
    price: float = Form(...),
    quantity: int = Form(...),
    info: Optional[str] = Form(None),
    images: list[UploadFile] = File(default=[]),
    document: Optional[UploadFile] = File(None),
    handler: ProductHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    data = ProductUpdate(
        prod_code=prod_code,
        category=category,
        name=name,
        price=price,
        quantity=quantity,
        info=info,
    )
    return await handler.update_product(data, images, document)


@router.delete("/admin/deleteProductByProdCode")
def delete_product_by_prod_code(
    prodCode: str,
    handler: ProductHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.delete_product_by_prod_code(prodCode)


@router.delete("/admin/deleteProductsByCategory")
def delete_products_by_category(
    category: str,
    handler: ProductHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.delete_products_by_category(category)


@router.get("/admin/getSoldProducts")
def get_sold_products(
    handler: ProductHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.get_all_sold_products()


@router.get("/admin/getSoldProductById")
def get_sold_product_by_id(
    id: int,
    handler: ProductHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.get_sold_product_by_id(id)


# ------------------------------------------------------------------
# Client endpoints
# ------------------------------------------------------------------

@router.get("/client/getAllProducts")
def get_all_products(
    handler: ProductHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.get_all_products()


@router.get("/client/getProductByProdCode")
def get_product_by_prod_code(
    prodCode: str,
    handler: ProductHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.get_product_by_prod_code(prodCode)


@router.get("/client/getProductsByCategory")
def get_products_by_category(
    category: str,
    handler: ProductHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.get_products_by_category(category)


@router.get("/client/getCategoryProdCodes")
def get_category_prod_codes(
    category: str,
    handler: ProductHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.get_category_prod_codes(category)


@router.post("/client/productsSold")
def products_sold(
    request: ProductsSoldRequest,
    handler: ProductHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.handle_products_sold(request)
