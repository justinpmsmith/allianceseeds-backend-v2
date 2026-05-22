from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from dependencies import get_db, require_admin
from handlers.user_handler import UserHandler
from domain.schemas.user import UserCreate, AuthenticateRequest
from domain.schemas.response import ApiResponse
from config import get_settings, Settings

router = APIRouter()


def get_handler(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UserHandler:
    return UserHandler(db, settings)


# ------------------------------------------------------------------
# Admin endpoints
# ------------------------------------------------------------------

@router.post("/admin/addUser")
def add_user(
    data: UserCreate,
    handler: UserHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.add_user(data)


@router.delete("/admin/deleteUserByName")
def delete_user_by_name(
    name: str,
    handler: UserHandler = Depends(get_handler),
    _: dict = Depends(require_admin),
) -> ApiResponse:
    return handler.delete_user_by_name(name)


# ------------------------------------------------------------------
# Client endpoints
# ------------------------------------------------------------------

@router.post("/client/authenticateUser")
def authenticate_user(
    data: AuthenticateRequest,
    handler: UserHandler = Depends(get_handler),
) -> ApiResponse:
    return handler.authenticate(data)
