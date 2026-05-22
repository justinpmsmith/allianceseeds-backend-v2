from fastapi import APIRouter, Depends

from dependencies import require_admin
from domain.schemas.response import ApiResponse, success_response

router = APIRouter()


@router.get("/admin/amAuth")
def am_auth(_: dict = Depends(require_admin)) -> ApiResponse:
    """
    Simple endpoint for the frontend to verify that the current
    JWT token is valid and the user is authenticated as admin.
    Returns success if the token passes Keycloak validation.
    """
    return success_response()
