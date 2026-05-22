import os
import uuid
import json
import logging
from pathlib import Path
from fastapi import UploadFile

from config import Settings

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_DOCUMENT_TYPES = {"application/pdf"}
IMAGE_EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


class MediaService:

    def __init__(self, settings: Settings):
        self.media_root = Path(settings.media_root)
        self.media_base_url = settings.media_base_url.rstrip("/")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ensure_dir(self, path: Path) -> None:
        """Creates directory and all parents if they don't exist."""
        path.mkdir(parents=True, exist_ok=True)

    def _full_url(self, relative_path: str) -> str:
        """Converts a stored relative path to a full Nginx-served URL."""
        return f"{self.media_base_url}/{relative_path}"

    def _abs_path(self, relative_path: str) -> Path:
        """Converts a stored relative path to an absolute path on disk."""
        return self.media_root / relative_path

    # ------------------------------------------------------------------
    # Product images
    # Stored at:  /media/products/{CATEGORY}/{prod_code}_{n}.jpg
    # Relative:   products/{CATEGORY}/{prod_code}_{n}.jpg
    # ------------------------------------------------------------------

    async def save_product_images(
        self,
        prod_code: str,
        category: str,
        files: list[UploadFile],
    ) -> list[str]:
        """
        Saves uploaded product images to disk.

        Returns:
            List of relative file paths to store in the database.
        """
        category_upper = category.upper()
        dir_path = self.media_root / "products" / category_upper
        self._ensure_dir(dir_path)

        relative_paths = []

        for index, file in enumerate(files, start=1):
            if file.content_type not in ALLOWED_IMAGE_TYPES:
                logger.warning(f"Skipping unsupported file type: {file.content_type}")
                continue

            extension = IMAGE_EXTENSIONS.get(file.content_type, ".jpg")
            filename = f"{prod_code}_{index}{extension}"
            abs_path = dir_path / filename
            relative_path = f"products/{category_upper}/{filename}"

            content = await file.read()
            with open(abs_path, "wb") as f:
                f.write(content)

            relative_paths.append(relative_path)
            logger.info(f"Saved product image: {relative_path}")

        return relative_paths

    def delete_product_images(self, photos_json: str | None) -> None:
        """
        Deletes product image files from disk given the stored JSON path array.

        Args:
            photos_json: JSON string array of relative paths e.g. '["products/SEEDS/abc_1.jpg"]'
        """
        if not photos_json:
            return
        try:
            paths = json.loads(photos_json)
            for relative_path in paths:
                abs_path = self._abs_path(relative_path)
                if abs_path.exists():
                    abs_path.unlink()
                    logger.info(f"Deleted product image: {relative_path}")
        except Exception as e:
            logger.error(f"Error deleting product images: {e}")

    # ------------------------------------------------------------------
    # Product document (PDF)
    # Stored at:  /media/documents/{prod_code}.pdf
    # Relative:   documents/{prod_code}.pdf
    # ------------------------------------------------------------------

    async def save_product_document(
        self,
        prod_code: str,
        file: UploadFile,
    ) -> str | None:
        """
        Saves an uploaded product PDF document to disk.

        Returns:
            Relative file path to store in the database, or None on failure.
        """
        if file.content_type not in ALLOWED_DOCUMENT_TYPES:
            logger.warning(f"Skipping unsupported document type: {file.content_type}")
            return None

        dir_path = self.media_root / "documents"
        self._ensure_dir(dir_path)

        filename = f"{prod_code}.pdf"
        abs_path = dir_path / filename
        relative_path = f"documents/{filename}"

        content = await file.read()
        with open(abs_path, "wb") as f:
            f.write(content)

        logger.info(f"Saved product document: {relative_path}")
        return relative_path

    def delete_product_document(self, document_path: str | None) -> None:
        """Deletes a product document file from disk."""
        if not document_path:
            return
        try:
            abs_path = self._abs_path(document_path)
            if abs_path.exists():
                abs_path.unlink()
                logger.info(f"Deleted product document: {document_path}")
        except Exception as e:
            logger.error(f"Error deleting product document: {e}")

    # ------------------------------------------------------------------
    # Category image
    # Stored at:  /media/categories/{CATEGORY_NAME}.jpg
    # Relative:   categories/{CATEGORY_NAME}.jpg
    # ------------------------------------------------------------------

    async def save_category_image(
        self,
        category_name: str,
        file: UploadFile,
    ) -> str | None:
        """
        Saves an uploaded category image to disk.

        Returns:
            Relative file path to store in the database, or None on failure.
        """
        if file.content_type not in ALLOWED_IMAGE_TYPES:
            logger.warning(f"Skipping unsupported file type: {file.content_type}")
            return None

        dir_path = self.media_root / "categories"
        self._ensure_dir(dir_path)

        extension = IMAGE_EXTENSIONS.get(file.content_type, ".jpg")
        filename = f"{category_name.upper()}{extension}"
        abs_path = dir_path / filename
        relative_path = f"categories/{filename}"

        content = await file.read()
        with open(abs_path, "wb") as f:
            f.write(content)

        logger.info(f"Saved category image: {relative_path}")
        return relative_path

    def delete_category_image(self, photo_path: str | None) -> None:
        """Deletes a category image file from disk."""
        if not photo_path:
            return
        try:
            abs_path = self._abs_path(photo_path)
            if abs_path.exists():
                abs_path.unlink()
                logger.info(f"Deleted category image: {photo_path}")
        except Exception as e:
            logger.error(f"Error deleting category image: {e}")

    # ------------------------------------------------------------------
    # URL resolution
    # Used by handlers to convert stored paths to full URLs for responses
    # ------------------------------------------------------------------

    def resolve_photo_urls(self, photos_json: str | None) -> list[str]:
        """
        Converts a stored JSON array of relative paths to full Nginx URLs.

        Args:
            photos_json: JSON string e.g. '["products/SEEDS/abc_1.jpg"]'

        Returns:
            List of full URLs e.g. ["http://localhost/media/products/SEEDS/abc_1.jpg"]
        """
        if not photos_json:
            return []
        try:
            paths = json.loads(photos_json)
            return [self._full_url(p) for p in paths]
        except Exception as e:
            logger.error(f"Error resolving photo URLs: {e}")
            return []

    def resolve_document_url(self, document_path: str | None) -> str | None:
        """Converts a stored relative document path to a full Nginx URL."""
        if not document_path:
            return None
        return self._full_url(document_path)

    def get_abs_paths_from_json(self, photos_json: str | None) -> list[str]:
        """
        Converts a stored JSON array of relative paths to absolute paths on disk.
        Used by the email service when attaching product images to emails.

        Args:
            photos_json: JSON string e.g. '["products/SEEDS/abc_1.jpg"]'

        Returns:
            List of absolute paths e.g. ["/media/products/SEEDS/abc_1.jpg"]
        """
        if not photos_json:
            return []
        try:
            paths = json.loads(photos_json)
            return [str(self._abs_path(p)) for p in paths]
        except Exception as e:
            logger.error(f"Error resolving absolute paths: {e}")
            return []
