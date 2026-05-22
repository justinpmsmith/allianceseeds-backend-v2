from pydantic import BaseModel
from typing import Any, Optional


class Meta(BaseModel):
    success: bool
    message: str = "OK"


class ApiResponse(BaseModel):
    """
    Standard response envelope used by all endpoints.
    Maintains compatibility with existing frontends.

    Example:
        {
            "meta": { "success": true, "message": "OK" },
            "data": { ... }
        }
    """
    meta: Meta
    data: Optional[Any] = None


def success_response(data: Any = None, message: str = "OK") -> ApiResponse:
    return ApiResponse(meta=Meta(success=True, message=message), data=data)


def error_response(message: str) -> ApiResponse:
    return ApiResponse(meta=Meta(success=False, message=message), data=None)
