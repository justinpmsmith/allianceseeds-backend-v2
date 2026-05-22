from pydantic import BaseModel


class UserCreate(BaseModel):
    """Used when adding a new admin user."""
    name: str
    password: str       # client sends the password hash


class AuthenticateRequest(BaseModel):
    """Used when authenticating a user."""
    name: str
    passwordHash: str


class UserResponse(BaseModel):
    """Returned after a successful operation — never exposes the password."""
    id: int
    name: str

    class Config:
        from_attributes = True