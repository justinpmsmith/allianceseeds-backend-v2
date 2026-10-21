# AllianceSeeds API

Python/FastAPI rewrite of the AllianceSeeds backend. Replaces the original Spring Boot implementation.

---

## Tech Stack

- **FastAPI** — web framework
- **SQLAlchemy** — ORM
- **PostgreSQL** — database
- **Pydantic** — request/response validation
- **python-jose** — JWT validation against Keycloak
- **Nginx** — media file serving
- **Docker** — containerisation of infrastructure (postgres, pgadmin, nginx)

---

## Project Structure

```
allianceseeds-api/
│
├── main.py                         # FastAPI app setup, router registration, CORS
├── config.py                       # All settings loaded from .env via pydantic-settings
├── database.py                     # SQLAlchemy engine and session factory
├── dependencies.py                 # Reusable FastAPI dependencies (DB session, auth)
│
├── .env                            # Environment variables (never commit this)
├── docker-compose.yml              # Infrastructure: postgres, pgadmin, nginx
│
├── infra/
│   └── nginx/
│       └── nginx.conf              # Nginx config: serves /media/ and proxies /api/v1/
│
├── domain/
│   ├── entities/                   # SQLAlchemy ORM models — map directly to DB tables
│   │   ├── product.py
│   │   ├── category.py
│   │   ├── user.py
│   │   ├── pending_sale.py
│   │   └── sold_product.py
│   │
│   └── schemas/                    # Pydantic models — define API request/response shapes
│       ├── product.py
│       ├── category.py
│       ├── user.py
│       ├── pending_sale.py
│       └── sold_product.py
│
├── repositories/                   # DB operations only — no business logic
│   ├── product_repo.py
│   ├── category_repo.py
│   ├── user_repo.py
│   ├── pending_sale_repo.py
│   └── sold_product_repo.py
│
├── handlers/                       # Business logic — orchestrates repos and services
│   ├── product_handler.py
│   ├── category_handler.py
│   ├── user_handler.py
│   ├── customer_handler.py
│   └── pending_sale_handler.py
│
├── services/                       # Reusable infrastructure services
│   ├── email_service.py            # SMTP email sending with optional attachments
│   └── media_service.py            # File upload, path generation, deletion
│
└── routers/                        # HTTP layer only — thin, no business logic
    ├── products.py
    ├── categories.py
    ├── users.py
    ├── customers.py
    ├── pending_sales.py
    └── auth.py
```

---

## Request / Response Envelope

All endpoints return the same response shape to maintain compatibility with existing frontends:

```json
{
    "meta": {
        "success": true,
        "message": "OK"
    },
    "data": {}
}
```

---

## Architecture Flow

```
Router          (HTTP only — parse request, return response)
  ↓
Handler         (business logic — orchestrates repos and services)
  ↓           ↘
Repository      Email Service     Media Service
  ↓
Database
```

---

## Authentication

- `/client/` endpoints — public, no auth required
- `/admin/` endpoints — protected by Keycloak JWT
- JWT is validated against the Keycloak JWK set URI on every request
- Token is passed as `Authorization: Bearer <token>` header

---

## Media Files

Images and documents are no longer stored as base64 strings in the database. Instead:

- Files are saved to disk by the API on upload
- Nginx serves the files statically
- Only the file path/URL is stored in the database

### File structure on disk:
```
/media/
├── products/
│   └── {CATEGORY}/
│       ├── {prodCode}_1.jpg
│       ├── {prodCode}_2.jpg
│       └── ...
├── documents/
│   └── {prodCode}.pdf
└── categories/
    └── {categoryName}.jpg
```

### Media URLs:
```
http(s)://yourdomain.com/media/products/{CATEGORY}/{prodCode}_1.jpg
http(s)://yourdomain.com/media/documents/{prodCode}.pdf
http(s)://yourdomain.com/media/categories/{categoryName}.jpg
```

---

## Endpoints

### Auth
| Method | Path | Access |
|--------|------|--------|
| GET | `/api/v1/admin/amAuth` | Admin |

### Products
| Method | Path | Access |
|--------|------|--------|
| POST | `/api/v1/admin/addProduct` | Admin |
| POST | `/api/v1/admin/updateProduct` | Admin |
| DELETE | `/api/v1/admin/deleteProductByProdCode` | Admin |
| DELETE | `/api/v1/admin/deleteProductsByCategory` | Admin |
| GET | `/api/v1/admin/getSoldProducts` | Admin |
| GET | `/api/v1/admin/getSoldProductById` | Admin |
| GET | `/api/v1/client/getAllProducts` | Public |
| GET | `/api/v1/client/getProductByProdCode` | Public |
| GET | `/api/v1/client/getProductsByCategory` | Public |
| GET | `/api/v1/client/getCategoryProdCodes` | Public |

### Categories
| Method | Path | Access |
|--------|------|--------|
| POST | `/api/v1/admin/addCategory` | Admin |
| POST | `/api/v1/admin/updateCategory` | Admin |
| DELETE | `/api/v1/admin/deleteCategoryByName` | Admin |
| GET | `/api/v1/client/getAllCategories` | Public |
| GET | `/api/v1/client/getCategoryNames` | Public |
| GET | `/api/v1/client/getCategoryByName` | Public |

### Users
| Method | Path | Access |
|--------|------|--------|
| POST | `/api/v1/admin/addUser` | Admin |
| DELETE | `/api/v1/admin/deleteUserByName` | Admin |
| POST | `/api/v1/client/authenticateUser` | Public |

### Customers
| Method | Path | Access |
|--------|------|--------|
| POST | `/api/v1/client/contactUs` | Public |
| POST | `/api/v1/client/sellSomething` | Public |

### Pending Sales
| Method | Path | Access |
|--------|------|--------|
| POST | `/api/v1/client/createPendingSale` | Public |
| GET | `/api/v1/admin/getAllPendingSales` | Admin |
| POST | `/api/v1/client/paymentNotify` | Public |

---

## Development Setup

Infrastructure (postgres, pgadmin, nginx) runs in Docker. The FastAPI app runs directly in the terminal for rapid development.

### 1. Start infrastructure
```bash
docker-compose up -d
```

### 2. Create and activate virtual environment
```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the API
```bash
uvicorn main:app --reload --port 9090
```

API will be available at `http://localhost:9090/api/v1/`
Interactive docs at `http://localhost:9090/docs`

---

## Environment Variables

All config lives in `.env` in the project root. See `.env.example` for all required variables.

---

## Docker (Production)

The backend is containerised and runs in `docker-compose.yml` alongside the db and nginx (media) services. On startup the container runs `alembic upgrade head` before starting uvicorn — a no-op when the schema is already current, so restarts are safe. The db container must be healthy first (built-in `pg_isready` healthcheck gates the backend).

Deployment workflow (build locally, ship images):

```bash
# 1. build + tag the image (docker-compose.yml pins the tag, e.g. allianceseeds-api:3.0.2)
# NOTE for cross-arch exports (Mac -> amd64 VPS):
#   docker buildx build --platform linux/amd64 -t allianceseeds-api:3.0.2 --load .
#   docker save allianceseeds-api:3.0.2 | gzip > allianceseeds-api_3.0.2.tar.gz
docker compose build

# 2. export for the VPS
docker save allianceseeds-api:3.0.2 | gzip > allianceseeds-api_3.0.2.tar.gz

# 3. on the VPS: load, then compose up with the VPS compose file (backend/db first —
#    this compose file creates the shared 'codesmith' network the other services join)
docker load < allianceseeds-api.tar.gz
docker compose up -d
```

Environment on the VPS is provided by the VPS compose file (`DATABASE_HOST=<db container>`,
`MEDIA_ROOT=/media`, plus the usual secrets). `MEDIA_ROOT` must point at the same
location nginx mounts so decoded/uploaded media files are served.

Verify after deploy:

```bash
docker compose run --rm allianceSeeds-api python scripts/verify.py
```