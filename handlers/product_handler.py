import json
import logging
from fastapi import UploadFile
from sqlalchemy.orm import Session

from repositories.product_repo import ProductRepo
from repositories.sold_product_repo import SoldProductRepo
from domain.entities.product import Product
from domain.entities.sold_product import SoldProduct
from domain.schemas.product import ProductCreate, ProductUpdate
from domain.schemas.response import ApiResponse, success_response, error_response
from services.email_service import EmailService
from services.media_service import MediaService
from config import Settings

logger = logging.getLogger(__name__)


class ProductHandler:

    def __init__(self, db: Session, settings: Settings):
        self.product_repo = ProductRepo(db)
        self.sold_product_repo = SoldProductRepo(db)
        self.email_service = EmailService(settings)
        self.media_service = MediaService(settings)
        self.settings = settings

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _build_product_response(self, product: Product) -> dict:
        """Converts a Product entity to a response dict with full media URLs."""
        return {
            "id": product.id,
            "prodCode": product.prod_code,
            "category": product.category,
            "name": product.name,
            "photos": self.media_service.resolve_photo_urls(product.photos),
            "price": product.price,
            "document": self.media_service.resolve_document_url(product.document),
            "info": product.info,
            "quantity": product.quantity,
            "insertTime": product.insert_time,
        }

    def _build_sold_product_response(self, sold: SoldProduct) -> dict:
        """Converts a SoldProduct entity to a response dict with full media URLs."""
        return {
            "id": sold.id,
            "dateSold": sold.date_sold,
            "prodCode": sold.prod_code,
            "category": sold.category,
            "name": sold.name,
            "photos": self.media_service.resolve_photo_urls(sold.photos),
            "price": sold.price,
            "document": self.media_service.resolve_document_url(sold.document),
            "info": sold.info,
            "quantity": sold.quantity,
            "customerName": sold.customer_name,
            "customerEmail": sold.customer_email,
            "customerAddress": sold.customer_address,
            "customerPostal": sold.customer_postal,
        }

    # ------------------------------------------------------------------
    # Product CRUD
    # ------------------------------------------------------------------

    async def add_product(
        self,
        data: ProductCreate,
        images: list[UploadFile],
        document: UploadFile | None,
    ) -> ApiResponse:
        # Check for duplicate prod_code
        existing = self.product_repo.get_by_prod_code(data.prod_code)
        if existing:
            return error_response("A product with this product code already exists")

        # Save images and document to disk
        photo_paths = await self.media_service.save_product_images(
            data.prod_code, data.category, images
        )
        document_path = None
        if document:
            document_path = await self.media_service.save_product_document(
                data.prod_code, document
            )

        product = Product(
            prod_code=data.prod_code,
            category=data.category.upper(),
            name=data.name,
            photos=json.dumps(photo_paths) if photo_paths else None,
            price=data.price,
            document=document_path,
            info=data.info,
            quantity=data.quantity,
        )

        created = self.product_repo.create(product)
        return success_response(self._build_product_response(created))

    async def update_product(
        self,
        data: ProductUpdate,
        images: list[UploadFile],
        document: UploadFile | None,
    ) -> ApiResponse:
        existing = self.product_repo.get_by_prod_code(data.prod_code)

        # Delete old media files if we are replacing them
        if existing:
            if images:
                self.media_service.delete_product_images(existing.photos)
            if document:
                self.media_service.delete_product_document(existing.document)

        # Save new media files
        photo_paths = []
        if images:
            photo_paths = await self.media_service.save_product_images(
                data.prod_code, data.category, images
            )
        elif existing:
            # Keep existing photos if no new images were uploaded
            photo_paths = json.loads(existing.photos) if existing.photos else []

        document_path = existing.document if existing else None
        if document:
            document_path = await self.media_service.save_product_document(
                data.prod_code, document
            )

        product = Product(
            id=existing.id if existing else None,
            prod_code=data.prod_code,
            category=data.category.upper(),
            name=data.name,
            photos=json.dumps(photo_paths) if photo_paths else None,
            price=data.price,
            document=document_path,
            info=data.info,
            quantity=data.quantity,
        )

        updated = self.product_repo.update(product)
        return success_response(self._build_product_response(updated))

    def delete_product_by_prod_code(self, prod_code: str) -> ApiResponse:
        product = self.product_repo.get_by_prod_code(prod_code)
        if product:
            self.media_service.delete_product_images(product.photos)
            self.media_service.delete_product_document(product.document)
            self.product_repo.delete(product)
        return success_response()

    def delete_products_by_category(self, category: str) -> ApiResponse:
        products = self.product_repo.get_by_category(category)
        for product in products:
            self.media_service.delete_product_images(product.photos)
            self.media_service.delete_product_document(product.document)
        if products:
            self.product_repo.delete_many(products)
        return success_response()

    # ------------------------------------------------------------------
    # Product queries
    # ------------------------------------------------------------------

    def get_all_products(self) -> ApiResponse:
        products = self.product_repo.get_all()
        in_stock = [p for p in products if p.quantity > 0]
        return success_response([self._build_product_response(p) for p in in_stock])

    def get_product_by_prod_code(self, prod_code: str) -> ApiResponse:
        product = self.product_repo.get_by_prod_code(prod_code)
        if not product:
            return success_response(None)
        return success_response(self._build_product_response(product))

    def get_products_by_category(self, category: str) -> ApiResponse:
        products = self.product_repo.get_by_category(category)
        in_stock = [p for p in products if p.quantity > 0]
        return success_response([self._build_product_response(p) for p in in_stock])

    def get_category_prod_codes(self, category: str) -> ApiResponse:
        products = self.product_repo.get_by_category(category)
        in_stock_codes = [p.prod_code for p in products if p.quantity > 0]
        return success_response(in_stock_codes)

    # ------------------------------------------------------------------
    # Sold products
    # ------------------------------------------------------------------

    def get_all_sold_products(self) -> ApiResponse:
        sold_products = self.sold_product_repo.get_all()
        return success_response(
            [self._build_sold_product_response(s) for s in sold_products]
        )

    def get_sold_product_by_id(self, id: int) -> ApiResponse:
        sold = self.sold_product_repo.get_by_id(id)
        if not sold:
            return error_response(f"Sold product with id {id} not found")
        return success_response(self._build_sold_product_response(sold))