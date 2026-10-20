import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base  # noqa: F401  (models registered for Alembic metadata)
from config import get_settings
from routers import (
    products_router,
    categories_router,
    users_router,
    customers_router,
    pending_sales_router,
    auth_router,
)

# ------------------------------------------------------------------
# Logging
# ------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Lifespan — runs on startup and shutdown
# ------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    # NOTE: schema is managed by Alembic (migrations/), NOT create_all.
    # Deployments must run `alembic upgrade head` before starting the app.
    logger.info("Starting up.")
    yield
    # Shutdown
    logger.info("Shutting down.")


# ------------------------------------------------------------------
# App
# ------------------------------------------------------------------

settings = get_settings()

app = FastAPI(
    title="AllianceSeeds API",
    version="2.0.0",
    description="AllianceSeeds backend — FastAPI rewrite of the original Spring Boot service.",
    root_path="/api/v1",        # all routes are served under /api/v1/
    lifespan=lifespan,
)


# ------------------------------------------------------------------
# CORS
# ------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # tighten this per environment when deploying
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Routers
# ------------------------------------------------------------------

app.include_router(auth_router)
app.include_router(products_router)
app.include_router(categories_router)
app.include_router(users_router)
app.include_router(customers_router)
app.include_router(pending_sales_router)


# ------------------------------------------------------------------
# Health check
# ------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}
