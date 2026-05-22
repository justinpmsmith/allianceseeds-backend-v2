from typing import Generator
import logging
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from jose.backends import RSAKey
import httpx

from database import SessionLocal
from config import get_settings, Settings

logger = logging.getLogger(__name__)

# Bearer token scheme — extracts the JWT from the Authorization header
bearer_scheme = HTTPBearer()

# Cache the Keycloak public keys so we don't fetch them on every request
_jwks_cache: dict | None = None


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a SQLAlchemy DB session per request.
    Ensures the session is always closed after the request completes.

    Usage in a router:
        db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def _get_jwks(settings: Settings) -> dict:
    """
    Fetches and caches the Keycloak public keys (JWKS).
    These are used to verify the signature of incoming JWTs.
    """
    global _jwks_cache
    if _jwks_cache is None:
        async with httpx.AsyncClient() as client:
            response = await client.get(settings.keycloak_jwk_set_uri)
            response.raise_for_status()
            _jwks_cache = response.json()
    return _jwks_cache


async def require_admin(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> dict:
    """
    FastAPI dependency that validates the Keycloak JWT on admin endpoints.
    Raises 401 if the token is missing, expired, or invalid.

    Usage in a router:
        _: dict = Depends(require_admin)
    """
    token = credentials.credentials

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Fetch Keycloak public keys
        jwks = await _get_jwks(settings)

        # Decode and validate the token
        # jose will select the correct key from the JWKS using the token's 'kid' header
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            audience=settings.keycloak_resource_id if settings.keycloak_resource_id else None,
            options={"verify_aud": False},  # set to True once resource_id is confirmed
        )
        return payload

    except JWTError as e:
        logger.error(f"JWT validation error: {e}")
        raise credentials_exception
    except Exception as e:
        logger.error(f"Unexpected auth error: {e}")
        raise credentials_exception