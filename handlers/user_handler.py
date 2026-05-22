import logging
from sqlalchemy.orm import Session

from repositories.user_repo import UserRepo
from domain.entities.user import User
from domain.schemas.user import UserCreate, AuthenticateRequest
from domain.schemas.response import ApiResponse, success_response, error_response
from config import Settings

logger = logging.getLogger(__name__)


class UserHandler:

    def __init__(self, db: Session, settings: Settings):
        self.user_repo = UserRepo(db)
        self.settings = settings

    def add_user(self, data: UserCreate) -> ApiResponse:
        existing = self.user_repo.get_by_name(data.name)
        if existing:
            return error_response("A user with this name already exists")

        user = User(name=data.name, password=data.password)
        created = self.user_repo.create(user)
        return success_response({"id": created.id, "name": created.name})

    def delete_user_by_name(self, name: str) -> ApiResponse:
        user = self.user_repo.get_by_name(name)
        if user:
            self.user_repo.delete(user)
        return success_response()

    def authenticate(self, data: AuthenticateRequest) -> ApiResponse:
        user = self.user_repo.get_by_name(data.name)

        if not user or user.password != data.passwordHash:
            return error_response("Invalid username or password")

        # Return the Keycloak secret as the auth token
        # This matches the behaviour of the original Java implementation
        return success_response(self.settings.keycloak_secret)