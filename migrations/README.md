# Migrations (Alembic)

Schema migrations for online-store-backend-v2. Alembic is the single source of
schema truth — `Base.metadata.create_all` has been removed from app startup, so
**always run `alembic upgrade head` before starting the backend** (locally and
in deployment).

## Revisions

### 0001_legacy_to_v2
One-off migration that turns a legacy (Spring Boot) database into the v2 schema
and decodes all embedded base64 media into real files served by nginx.

What it does against a legacy snapshot:

| Table | Transform |
|---|---|
| `product.photos` | JSON array of data URIs -> files at `media/products/{CATEGORY}/{prod_code}_{n}.{ext}`, column rewritten to a JSON array of relative paths |
| `product.document` | `{"name":..., "content": "data:..."}` -> file at `media/documents/{prod_code}.pdf`; `content: null` placeholders -> NULL |
| `category.photo` | single raw data URI -> file at `media/categories/{NAME}.{ext}` |
| `sold_product.photos` | JSON array of data URIs -> files at `media/sold/{prod_code}_{id}_{n}.{ext}` (self-contained historical snapshots) |
| `sold_product.document` | same as product.document |
| `product.category` | data fix: rows with `category = ''` are reassigned to `'OTHER'` (6 in-stock products in the snapshot) |
| `article`, `brochure`, `flyway_schema_history` | dropped (dead tables from the legacy backend) |

It is calibrated against the production snapshot
`db_backps/allianceSeeds_20261020.dump`: all columns were already snake_case
(Spring's naming strategy), so **no column renames are performed**. Old and new
types differ only in width (`bigint` vs `Integer`, `real` vs `Float`) which is
compatible — left untouched.

On an **empty** database the same revision simply creates the v2 schema from
the SQLAlchemy metadata.

The migration is **idempotent**: rows already holding media paths are skipped,
so an interrupted run can be re-run safely. It is **not reversible** — restore
a backup instead.

## Local workflow (test on a snapshot)

```bash
# 1. make sure the postgres container is up (repo root of backend v2)
docker compose up -d

# 2. restore a snapshot into a scratch database (dump files live in migrations/dumps/)
docker exec allianceSeeds-db createdb -U allianceSeeds_admin allianceSeeds
docker exec -i allianceSeeds-db pg_restore -U allianceSeeds_admin -d allianceSeeds \
    --no-owner --no-privileges < migrations/dumps/<snapshot>.dump

# 3. run the migration + verify (MEDIA_ROOT / DATABASE_* come from .env)
alembic upgrade head
python scripts/verify.py
```

Keep a pristine copy of the snapshot in a separate database (e.g.
`allianceSeeds_old`) if you want `verify.py` to compare row counts, or just for
reference.

## Go-live workflow

1. Take a fresh `pg_dump` of the production DB (`pg_dump -Fc allianceSeeds`).
2. Restore it locally and run `alembic upgrade head` + `verify.py` — confirm.
3. Back up the production DB again, then on the VPS run:
   `alembic upgrade head` with the **production** `.env` (its `MEDIA_ROOT` must
   point at the live nginx media volume so decoded files land where nginx
   serves them).
4. Verify, then switch the services over to v2.

## Notes

- Dump files are gitignored (`migrations/dumps/`).
- `alembic upgrade head` on a fresh machine needs `.env` with `DATABASE_*` and
  `MEDIA_ROOT` before it will run.
- Future schema changes: edit models, then
  `alembic revision --autogenerate -m "..."` (review by hand), then
  `alembic upgrade head` in each environment.
