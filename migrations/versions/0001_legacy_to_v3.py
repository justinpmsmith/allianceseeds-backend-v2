"""Legacy (Spring Boot) -> v3 (FastAPI): decode media, align data, drop dead tables.

Calibrated against the production snapshot db_backps/allianceSeeds_20261020.dump:

- All columns are ALREADY snake_case (Spring Boot's CamelCaseToUnderscoresNamingStrategy
  applied to the JPA entities) -> no column renames needed.
- product.photos / sold_product.photos: JSON arrays of data URIs (image/jpeg, image/png).
- category.photo: a single RAW data URI string (NOT JSON).
- product.document / sold_product.document: JSON {"name": ..., "content": "data:...|null"}.
  In the snapshot every document has content=null -> all become NULL.
- user table is already lowercase 'user' with id/name/password.
- Dead tables 'article' and 'brochure' (0 rows) and legacy 'flyway_schema_history'
  are dropped; Alembic's alembic_version becomes the sole schema marker.
- Data fix: 6 in-stock products have category='' -> reassigned to 'OTHER'.

The migration is idempotent: rows already holding media paths are skipped,
so an interrupted run can simply be re-run.

Revision ID: 0001
Revises:
Create Date: 2026-10-20
"""
from __future__ import annotations

import base64
import json
import logging
from pathlib import Path

import sqlalchemy as sa
from alembic import op

from config import get_settings
from database import Base

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

MIME_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}
DEFAULT_EXT = ".jpg"


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

def _decode_data_uri(value: str) -> tuple[bytes, str]:
    """Decodes a data URI (or bare base64) -> (raw bytes, file extension)."""
    if value.startswith("data:"):
        header, _, payload = value.partition(",")
        mime = header[5:].partition(";")[0].strip().lower()
    else:
        payload = value
        mime = ""
    ext = MIME_EXT.get(mime, DEFAULT_EXT)
    return base64.b64decode(payload), ext


def _write_file(relative_dir: str, filename_base: str, raw: bytes, ext: str) -> str:
    """Writes bytes under media_root/<relative_dir> and returns the relative path."""
    settings = get_settings()
    media_root = Path(settings.media_root)
    dir_path = media_root / relative_dir
    dir_path.mkdir(parents=True, exist_ok=True)
    abs_path = dir_path / f"{filename_base}{ext}"
    abs_path.write_bytes(raw)
    return f"{relative_dir}/{filename_base}{ext}"


def _transform_photos(
    photos_json: str | None, row_key: str, relative_dir: str, filename_base: str
) -> str | None:
    """
    Transforms a legacy photos JSON array (data URIs) into a JSON array of
    relative media paths. Returns None (keep as-is) when nothing needs doing.
    """
    if not photos_json:
        return None
    try:
        items = json.loads(photos_json)
    except (TypeError, ValueError):
        log.warning(f"  [{row_key}] photos is not valid JSON — leaving unchanged")
        return None
    if not isinstance(items, list) or not items:
        return None
    if not any(isinstance(i, str) and i.startswith("data:") for i in items):
        return None  # already migrated (holds paths)

    paths = []
    changed = False
    for index, item in enumerate(items, start=1):
        if isinstance(item, str) and item.startswith("data:"):
            raw, ext = _decode_data_uri(item)
            paths.append(_write_file(relative_dir, f"{filename_base}_{index}", raw, ext))
            changed = True
        else:
            paths.append(item)
    return json.dumps(paths) if changed else None


# Sentinel meaning "the document column must be cleared (set NULL)"
CLEAR_DOCUMENT = "__CLEAR__"


def _transform_document(document: str | None, prod_code: str) -> str | None:
    """
    Transforms a legacy document JSON string {"name":..., "content": "data:...|null"}
    into a relative media path, CLEAR_DOCUMENT when there is no content,
    or None when nothing needs doing.
    """
    if document is None:
        return None
    if document.startswith("documents/"):
        return None  # already migrated
    if document.startswith("{"):
        try:
            obj = json.loads(document)
        except (TypeError, ValueError):
            log.warning(f"  [{prod_code}] document is not valid JSON — leaving unchanged")
            return None
        content = obj.get("content") if isinstance(obj, dict) else None
        if not content:
            return CLEAR_DOCUMENT
        raw, ext = _decode_data_uri(content)
        return _write_file("documents", prod_code, raw, ext)
    # Bare base64 without the JSON wrapper — defensive fallback
    raw, ext = _decode_data_uri(document)
    return _write_file("documents", prod_code, raw, ext)


def _fetch_ids(bind, table: str) -> list[int]:
    return [r[0] for r in bind.execute(sa.text(f"SELECT id FROM {table}")).fetchall()]


def _transform_media_rows(bind, table: str, photos_dir_fn, document: bool) -> dict:
    """
    Iterates rows of `table` and rewrites photos/document columns to media paths.
    photos_dir_fn(row_dict) -> (relative_dir, filename_base) for photo files.
    """
    stats = {"photos": 0, "document": 0, "skipped": 0}
    ids = _fetch_ids(bind, table)
    for i, row_id in enumerate(ids, start=1):
        row = bind.execute(
            sa.text(
                f"SELECT id, prod_code, category, name, photos, document "
                f"FROM {table} WHERE id = :id"
            ),
            {"id": row_id},
        ).mappings().first()
        if row is None:
            continue

        rel_dir, base = photos_dir_fn(row)
        new_photos = _transform_photos(row["photos"], row["prod_code"], rel_dir, base)
        new_document = None
        if document:
            new_document = _transform_document(row["document"], row["prod_code"])

        if new_photos is None and new_document is None:
            stats["skipped"] += 1
            continue

        if new_photos is not None:
            bind.execute(
                sa.text(f"UPDATE {table} SET photos = :photos WHERE id = :id"),
                {"photos": new_photos, "id": row_id},
            )
            stats["photos"] += 1
        if new_document is not None:
            if new_document == CLEAR_DOCUMENT:
                bind.execute(
                    sa.text(f"UPDATE {table} SET document = NULL WHERE id = :id"),
                    {"id": row_id},
                )
            else:
                bind.execute(
                    sa.text(f"UPDATE {table} SET document = :document WHERE id = :id"),
                    {"document": new_document, "id": row_id},
                )
            stats["document"] += 1
        if i % 50 == 0:
            log.info(f"  {table}: processed {i}/{len(ids)}")
    return stats


def _table_exists(bind, name: str) -> bool:
    return sa.inspect(bind).has_table(name)


def _row_count(bind, table: str) -> int:
    return bind.execute(sa.text(f"SELECT COUNT(*) FROM {table}")).scalar() or 0


# ----------------------------------------------------------------------
# Migration
# ----------------------------------------------------------------------

def upgrade() -> None:
    bind = op.get_bind()

    # ---------------------------------------------------------------
    # Path A: fresh / empty database -> create the v3 schema directly
    # ---------------------------------------------------------------
    if not _table_exists(bind, "product"):
        log.info("No legacy tables found — creating v3 schema from metadata.")
        Base.metadata.create_all(bind)
        return

    # ---------------------------------------------------------------
    # Path B: legacy production snapshot -> transform in place
    # ---------------------------------------------------------------
    log.info("Legacy schema detected — transforming in place.")
    for table in ("product", "category", "sold_product", "pending_sale", '"user"'):
        log.info(f"  {table}: {_row_count(bind, table)} rows")

    # Data fix: products with an empty category go to the catch-all bucket
    fixed = bind.execute(
        sa.text("UPDATE product SET category = 'OTHER' WHERE category = ''")
    ).rowcount
    if fixed:
        log.info(f"  Data fix: reassigned {fixed} product(s) with empty category to 'OTHER'")

    # Data fix: trim whitespace from category values (legacy data has e.g. 'CYCLING ')
    # NOTE: product.category / sold_product.category / category.name must stay in
    # sync — they are matched by string equality. A trimmed-name collision would
    # violate the unique constraint and abort the migration safely.
    for table in ("product", "sold_product"):
        n = bind.execute(
            sa.text(f"UPDATE {table} SET category = btrim(category) WHERE category <> btrim(category)")
        ).rowcount
        if n:
            log.info(f"  Data fix: trimmed whitespace from {n} {table}.category value(s)")
    n = bind.execute(
        sa.text("UPDATE category SET name = btrim(name) WHERE name <> btrim(name)")
    ).rowcount
    if n:
        log.info(f"  Data fix: trimmed whitespace from {n} category.name value(s)")

    # product.photos -> products/{CATEGORY}/{prod_code}_{n}.{ext}
    def product_dir(row):
        category = (row["category"] or "").upper()
        if not category:
            raise ValueError(
                f"Product id={row['id']} ({row['prod_code']}) has an empty category"
            )
        return f"products/{category}", row["prod_code"]

    stats = _transform_media_rows(bind, "product", product_dir, document=True)
    log.info(f"  product: photos transformed={stats['photos']}, documents resolved={stats['document']}")

    # category.photo -> categories/{NAME}.{ext}  (single RAW data URI, not JSON)
    cat_stats = {"photos": 0}
    for cat in bind.execute(sa.text("SELECT id, name, photo FROM category")).mappings():
        photo = cat["photo"]
        if not photo or photo.startswith("categories/"):
            continue
        if not photo.startswith("data:"):
            log.warning(
                f"  category {cat['name']!r} (id={cat['id']}) has an unexpected "
                f"photo format — leaving unchanged"
            )
            continue
        raw, ext = _decode_data_uri(photo)
        path = _write_file("categories", cat["name"].upper(), raw, ext)
        bind.execute(
            sa.text("UPDATE category SET photo = :photo WHERE id = :id"),
            {"photo": path, "id": cat["id"]},
        )
        cat_stats["photos"] += 1
    log.info(f"  category: photos transformed={cat_stats['photos']}")

    # sold_product.photos -> sold/{prod_code}_{id}_{n}.{ext}
    def sold_dir(row):
        return "sold", f"{row['prod_code']}_{row['id']}"

    stats = _transform_media_rows(bind, "sold_product", sold_dir, document=True)
    log.info(f"  sold_product: photos transformed={stats['photos']}, documents resolved={stats['document']}")

    # Drop legacy-only tables (Alembic is the schema marker now)
    for table in ("article", "brochure", "flyway_schema_history"):
        if _table_exists(bind, table):
            n = _row_count(bind, table)
            log.info(f"  dropping {table} ({n} rows)")
            op.execute(f'DROP TABLE IF EXISTS "{table}"')

    log.info("Legacy -> v3 transform complete.")


def downgrade() -> None:
    # Not reversible: decoded media files cannot be re-embedded as base64.
    raise NotImplementedError(
        "0001_legacy_to_v3 is not reversible. Restore the pre-migration "
        "database backup instead."
    )
