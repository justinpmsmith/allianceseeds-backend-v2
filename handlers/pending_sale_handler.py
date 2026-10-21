import json
import logging
from sqlalchemy.orm import Session

from repositories.pending_sale_repo import PendingSaleRepo
from repositories.product_repo import ProductRepo
from repositories.sold_product_repo import SoldProductRepo
from domain.entities.pending_sale import PendingSale
from domain.entities.product import Product
from domain.entities.sold_product import SoldProduct
from domain.schemas.pending_sale import PendingSaleCreate, PaymentNotification
from domain.schemas.response import ApiResponse, success_response, error_response
from services.email_service import EmailService
from services.media_service import MediaService
from config import Settings

logger = logging.getLogger(__name__)


class PendingSaleHandler:

    def __init__(self, db: Session, settings: Settings):
        self.pending_sale_repo = PendingSaleRepo(db)
        self.product_repo = ProductRepo(db)
        self.sold_product_repo = SoldProductRepo(db)
        self.email_service = EmailService(settings)
        self.media_service = MediaService(settings)
        self.settings = settings

    def create_pending_sale(self, data: PendingSaleCreate) -> ApiResponse:
        existing = self.pending_sale_repo.get_by_payment_id(data.paymentId)
        if existing:
            return error_response("A pending sale with this payment ID already exists")

        pending_sale = PendingSale(
            payment_id=data.paymentId,
            prod_codes=json.dumps(data.prodCodes),
            name=data.name,
            address=data.address,
            postal=data.postal,
            total_price=data.totalPrice,
            shipping_fee=data.shipping_fee,
            email=data.email,
            cell=data.cell,
        )

        created = self.pending_sale_repo.create(pending_sale)
        return success_response({
            "id": created.id,
            "paymentId": created.payment_id,
            "name": created.name,
            "prodCodes": data.prodCodes,
            "totalPrice": created.total_price,
            "email": created.email,
        })

    def get_all_pending_sales(self) -> ApiResponse:
        pending_sales = self.pending_sale_repo.get_all()
        result = []
        for ps in pending_sales:
            result.append({
                "id": ps.id,
                "paymentId": ps.payment_id,
                "name": ps.name,
                "prodCodes": json.loads(ps.prod_codes) if ps.prod_codes else [],
                "address": ps.address,
                "postal": ps.postal,
                "totalPrice": ps.total_price,
                "shipping_fee": ps.shipping_fee,
                "email": ps.email,
                "cell": ps.cell,
                "insertTime": ps.insert_time,
            })
        return success_response(result)

    def process_payment_notification(self, notification: PaymentNotification) -> ApiResponse:
        """
        Handles the PayFast ITN (Instant Transaction Notification):
        1. Validate payment status is COMPLETE
        2. Find the matching pending sale
        3. Process stock (decrement or delete)
        4. Record sold products
        5. Send confirmation email
        6. Delete the pending sale
        """
        if notification.payment_status != "COMPLETE":
            return error_response(
                f"Payment status is not COMPLETE: {notification.payment_status}"
            )

        pending_sale = self.pending_sale_repo.get_by_payment_id(notification.m_payment_id)
        if not pending_sale:
            return error_response(
                f"No pending sale found for payment ID: {notification.m_payment_id}"
            )

        try:
            prod_codes = json.loads(pending_sale.prod_codes)
        except Exception:
            return error_response("Failed to parse product codes from pending sale")

        products = self.product_repo.get_by_prod_codes(prod_codes)

        # Split into products to delete (qty <= 1) and products to decrement
        to_delete = [p for p in products if p.quantity <= 1]
        to_update = [p for p in products if p.quantity > 1]

        for product in to_update:
            product.quantity -= 1

        if to_delete:
            self.product_repo.delete_many(to_delete)
        if to_update:
            for product in to_update:
                self.product_repo.update(product)

        # Record sold products
        self._record_sold_products(pending_sale, products)

        # Send confirmation email
        email_sent = self._send_purchase_confirmation(pending_sale, products)

        # Delete the pending sale — it has been fully processed
        self.pending_sale_repo.delete(pending_sale)

        return success_response() if email_sent else error_response(
            "Sale processed but confirmation email failed to send"
        )

    def _record_sold_products(
        self, pending_sale: PendingSale, products: list[Product]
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
                customer_name=pending_sale.name,
                customer_email=pending_sale.email or "NA",
                customer_address=pending_sale.address or "NA",
                customer_postal=pending_sale.postal or "NA",
            )
            for p in products
        ]
        self.sold_product_repo.create_many(sold_products)

    def _send_purchase_confirmation(
        self, pending_sale: PendingSale, products: list[Product]
    ) -> bool:
        recipients = self.settings.admin_email_list
        if pending_sale.email:
            recipients = recipients + [pending_sale.email]

        subject = "SportVest Purchase Confirmation"

        body_lines = [
            f"Dear {pending_sale.name},",
            "",
            "Thank you for your purchase.",
            "",
        ]

        if pending_sale.address:
            body_lines += [
                "If you have chosen to collect your order we will be in contact shortly; "
                "otherwise you can expect your order in 2-5 working days.",
                f"Location: {pending_sale.address}",
            ]
            if pending_sale.postal and pending_sale.postal != "NA":
                body_lines.append(f"Town: {pending_sale.postal}")
            if pending_sale.cell:
                body_lines.append(f"Contact Cell: {pending_sale.cell}")
            if pending_sale.email:
                body_lines.append(f"Contact Email: {pending_sale.email}")
            body_lines.append("")

        body_lines.append("Items purchased:")
        for p in products:
            body_lines.append(f"  - {p.name}: R{p.price:.2f}")

        shipping = pending_sale.shipping_fee or 0
        body_lines.append(f"\nShipping fee: R{float(shipping):.2f}")
        if pending_sale.total_price:
            body_lines.append(f"Total: R{pending_sale.total_price:.2f}")

        body_lines += [
            "",
            "If you have any queries please contact us at:",
            f"Email: {self.settings.admin_emails.split(',')[0].strip()}",
            f"Cell: {self.settings.admin_cell}",
            "",
            "Thank you for your support",
        ]

        body = "\n".join(body_lines)

        # Attach first image from each product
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