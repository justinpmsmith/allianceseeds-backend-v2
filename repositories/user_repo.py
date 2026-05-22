from sqlalchemy.orm import Session
from typing import Optional
from domain.entities.user import User


class UserRepo:

    def __init__(self, db: Session):
        self.db = db

    def get_by_name(self, name: str) -> Optional[User]:
        return self.db.query(User).filter(User.name == name).first()

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete(self, user: User) -> None:
        self.db.delete(user)
        self.db.commit()
