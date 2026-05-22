import logging
from fastapi import UploadFile
from sqlalchemy.orm import Session

from repositories.category_repo import CategoryRepo
from repositories.product_repo import ProductRepo
from domain.entities.category import Category
from domain.schemas.category import CategoryCreate, CategoryUpdate
from domain.schemas.response import ApiResponse, success_response, error_response
from services.media_service import MediaService
from config import Settings

logger = logging.getLogger(__name__)


class CategoryHandler:

    def __init__(self, db: Session, settings: Settings):
        self.category_repo = CategoryRepo(db)
        self.product_repo = ProductRepo(db)
        self.media_service = MediaService(settings)

    def _build_category_response(self, category: Category) -> dict:
        """Converts a Category entity to a response dict with full media URL."""
        return {
            "id": category.id,
            "name": category.name,
            "photo": self.media_service.resolve_document_url(category.photo),
        }

    async def add_category(
        self,
        data: CategoryCreate,
        image: UploadFile | None,
    ) -> ApiResponse:
        existing = self.category_repo.get_by_name(data.name)
        if existing:
            return error_response("A category with this name already exists")

        photo_path = None
        if image:
            photo_path = await self.media_service.save_category_image(data.name, image)

        category = Category(
            name=data.name.upper(),
            photo=photo_path,
        )

        created = self.category_repo.create(category)
        return success_response(self._build_category_response(created))

    async def update_category(
        self,
        data: CategoryUpdate,
        image: UploadFile | None,
    ) -> ApiResponse:
        existing = self.category_repo.get_by_name(data.name)

        photo_path = existing.photo if existing else None

        if image:
            # Delete old image before saving new one
            if existing:
                self.media_service.delete_category_image(existing.photo)
            photo_path = await self.media_service.save_category_image(data.name, image)

        category = Category(
            id=existing.id if existing else None,
            name=data.name.upper(),
            photo=photo_path,
        )

        updated = self.category_repo.update(category)
        return success_response(self._build_category_response(updated))

    def delete_category_by_name(self, name: str) -> ApiResponse:
        category = self.category_repo.get_by_name(name)
        if category:
            # Delete category image
            self.media_service.delete_category_image(category.photo)
            self.category_repo.delete(category)

            # Cascade — delete all products in this category and their media
            products = self.product_repo.get_by_category(name)
            for product in products:
                self.media_service.delete_product_images(product.photos)
                self.media_service.delete_product_document(product.document)
            if products:
                self.product_repo.delete_many(products)

        return success_response()

    def get_all_categories(self) -> ApiResponse:
        categories = self.category_repo.get_all()
        return success_response(
            [self._build_category_response(c) for c in categories]
        )

    def get_category_names(self) -> ApiResponse:
        names = self.category_repo.get_all_names()
        return success_response(names)

    def get_category_by_name(self, name: str) -> ApiResponse:
        category = self.category_repo.get_by_name(name)
        if not category:
            return error_response("Category not found")
        return success_response(self._build_category_response(category))
