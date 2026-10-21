"""Post-migration verification for 0001_legacy_to_v3.

Usage (repo root):
    python scripts/verify.py

Checks:
  1. v3 tables + alembic_version exist; legacy tables (article/brochure/
     flyway_schema_history) are gone.
  2. No base64 data remains in media columns.
  3. Every stored media path resolves to an existing file under MEDIA_ROOT.
  4. Photos columns are valid JSON arrays; category values are populated.
  5. If the legacy snapshot DB (allianceSeeds_old) is reachable, row counts
     are compared against it.

Exit code 0 = all checks passed, 1 = failures found.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import sqlalchemy as sa

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import get_settings  # noqa: E402

settings = get_settings()

failures: list[str] = []
warnings: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    mark = "PASS" if ok else "FAIL"
    line = f"[{mark}] {label}" + (f" — {detail}" if detail else "")
    print(line)
    if not ok:
        failures.append(line)


def warn(label: str, detail: str = "") -> None:
    line = f"[WARN] {label}" + (f" — {detail}" if detail else "")
    print(line)
    warnings.append(line)


def parse_paths(photos_json: str | None) -> list[str]:
    if not photos_json:
        return []
    return json.loads(photos_json)


def main() -> None:
    engine = sa.create_engine(settings.database_url)
    media_root = Path(settings.media_root)

    with engine.connect() as conn:
        tables = set(
            sa.inspect(conn).get_table_names()
        )

        # --- 1. schema shape -------------------------------------------------
        for t in ("product", "category", "sold_product", "pending_sale", "user"):
            check(f"table '{t}' exists", t in tables)
        check("table 'alembic_version' exists", "alembic_version" in tables)
        for t in ("article", "brochure", "flyway_schema_history"):
            check(f"legacy table '{t}' dropped", t not in tables)

        # --- 2. no base64 remaining ------------------------------------------
        for t, col in (
            ("product", "photos"),
            ("sold_product", "photos"),
        ):
            n = conn.execute(
                sa.text(f"SELECT COUNT(*) FROM {t} WHERE {col} LIKE '%data:%'")
            ).scalar()
            check(f"{t}.{col} has no base64 left", n == 0, f"{n} row(s) remaining")

        n = conn.execute(
            sa.text("SELECT COUNT(*) FROM category WHERE photo LIKE 'data:%'")
        ).scalar()
        check("category.photo has no base64 left", n == 0, f"{n} row(s) remaining")

        for t in ("product", "sold_product"):
            n = conn.execute(
                sa.text(f"SELECT COUNT(*) FROM {t} WHERE document LIKE '%{{\"name\"%'")
            ).scalar()
            check(f"{t}.document has no JSON placeholders left", n == 0, f"{n} row(s)")

        # --- 3. stored paths resolve to files --------------------------------
        total = missing = 0
        for t in ("product", "sold_product"):
            for row in conn.execute(sa.text(f"SELECT id, photos FROM {t} WHERE photos IS NOT NULL")):
                try:
                    paths = parse_paths(row.photos)
                except (TypeError, ValueError):
                    check(f"{t} id={row.id} photos JSON valid", False)
                    continue
                for p in paths:
                    total += 1
                    if not (media_root / p).is_file():
                        missing += 1
                        if missing <= 5:
                            warn(f"{t} id={row.id}: file missing", p)
        for row in conn.execute(sa.text("SELECT id, photo FROM category WHERE photo IS NOT NULL")):
            total += 1
            if not (media_root / row.photo).is_file():
                missing += 1
                warn(f"category id={row.id}: file missing", row.photo)
        for t in ("product", "sold_product"):
            for row in conn.execute(
                sa.text(f"SELECT id, document FROM {t} WHERE document IS NOT NULL")
            ):
                total += 1
                if not (media_root / row.document).is_file():
                    missing += 1
                    warn(f"{t} id={row.id}: document file missing", row.document)
        check(f"all referenced media files exist ({total} checked)", missing == 0,
              f"{missing} missing")

        # --- 4. data sanity ---------------------------------------------------
        n = conn.execute(sa.text("SELECT COUNT(*) FROM product WHERE category = ''")).scalar()
        check("no empty product categories", n == 0, f"{n} row(s)")

        n = conn.execute(
            sa.text("SELECT COUNT(*) FROM product WHERE prod_code IS NULL")
        ).scalar()
        check("no NULL prod_codes", n == 0, f"{n} row(s)")

        counts = {}
        for t in ("product", "category", "sold_product", "pending_sale", "user"):
            counts[t] = conn.execute(sa.text(f"SELECT COUNT(*) FROM {t}")).scalar()
        print("Row counts:", counts)

        # --- 5. compare against legacy snapshot DB if present ------------------
        legacy_url = settings.database_url.rsplit("/", 1)[0] + "/allianceSeeds_old"
        try:
            legacy = sa.create_engine(legacy_url)
            with legacy.connect():
                pass
        except Exception:
            legacy = None
            warn("legacy snapshot DB 'allianceSeeds_old' not reachable — skipping count comparison")
        if legacy is not None:
            with legacy.connect() as lconn:
                for t in ("product", "category", "sold_product", "pending_sale", "user"):
                    old_n = lconn.execute(sa.text(f"SELECT COUNT(*) FROM {t}")).scalar()
                    check(
                        f"row count matches legacy for '{t}'",
                        old_n == counts[t],
                        f"old={old_n} new={counts[t]}",
                    )

    print()
    if failures:
        print(f"RESULT: {len(failures)} FAILURE(S)")
        for f in failures:
            print("  " + f)
        sys.exit(1)
    print(f"RESULT: ALL CHECKS PASSED ({len(warnings)} warning(s))")


if __name__ == "__main__":
    main()
