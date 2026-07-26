import json
import logging
from fastapi import UploadFile
from sqlalchemy.orm import Session

from repositories.product_repo import ProductRepo
from repositories.sold_product_repo import SoldProductRepo
from domain.entities.product import Product
from domain.entities.sold_product import SoldProduct
from domain.schemas.product import ProductCreate, ProductUpdate, ProductsSoldRequest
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

    def handle_products_sold(self, request: ProductsSoldRequest) -> ApiResponse:
        products = self.product_repo.get_by_prod_codes(request.prodCodes)

        to_delete = [p for p in products if p.quantity <= 1]
        to_update = [p for p in products if p.quantity > 1]

        for product in to_update:
            product.quantity -= 1

        if to_delete:
            self.product_repo.delete_many(to_delete)
        if to_update:
            for product in to_update:
                self.product_repo.update(product)

        self._record_sold_products(request, products)
        email_sent = self._send_purchase_confirmation(request, products)

        return success_response() if email_sent else error_response("Sale recorded but confirmation email failed to send")

    def _record_sold_products(
        self, request: ProductsSoldRequest, products: list[Product]
    ) -> None:
        sold_products = [
            SoldProduct(
                prod_code=p.prod_code,
                category=p.category,
                name=p.name,
                photos=p.photos,
                price=p.price,
                document=p.document,
                info=p.info,
                quantity=1,
                customer_name=request.name,
                customer_email=request.email or "NA",
                customer_address=request.address or "NA",
            )
            for p in products
        ]
        self.sold_product_repo.create_many(sold_products)

    def _send_purchase_confirmation(
        self, request: ProductsSoldRequest, products: list[Product]
    ) -> bool:
        recipients = self.settings.admin_email_list
        if request.email:
            recipients = recipients + [request.email]

        subject = "SportVest Purchase Confirmation"

        body_lines = [
            f"Dear {request.name},",
            "",
            "Thank you for your purchase.",
            "",
        ]

        if request.address:
            body_lines += [
                "If you have chosen to collect your order we will be in contact shortly; "
                "otherwise you can expect your order in 2-5 working days.",
                f"Location: {request.address}",
            ]
            if request.cell:
                body_lines.append(f"Contact Cell: {request.cell}")
            if request.email:
                body_lines.append(f"Contact Email: {request.email}")
            body_lines.append("")

        body_lines.append("Items purchased:")
        for p in products:
            body_lines.append(f"  - {p.name}: R{p.price:.2f}")

        shipping = request.shipping_fee or 0
        body_lines.append(f"\nShipping fee: R{float(shipping):.2f}")
        if request.totalPrice:
            body_lines.append(f"Total: R{request.totalPrice:.2f}")

        body_lines += [
            "",
            "If you have any queries please contact us at:",
            f"Email: {self.settings.admin_emails.split(',')[0].strip()}",
            f"Cell: {self.settings.admin_cell}",
            "",
            "Thank you for your support",
        ]

        body = "\n".join(body_lines)

        attachment_paths = []
        for p in products:
            abs_paths = self.media_service.get_abs_paths_from_json(p.photos)
            if abs_paths:
                attachment_paths.append(abs_paths[0])

        if attachment_paths:
            return self.email_service.send_email_with_attachments(
                recipients, subject, body, attachment_paths
            )
        return self.email_service.send_email(recipients, subject, body)