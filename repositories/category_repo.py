from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from domain.entities.category import Category


class CategoryRepo:

    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> list[Category]:
        return self.db.query(Category).all()

    def get_by_name(self, name: str) -> Optional[Category]:
        return (
            self.db.query(Category)
            .filter(func.upper(Category.name) == name.upper())
            .first()
        )

    def get_all_names(self) -> list[str]:
        results = self.db.query(Category.name).all()
        return [r.name for r in results]

    def create(self, category: Category) -> Category:
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        return category

    def update(self, category: Category) -> Category:
        self.db.merge(category)
        self.db.commit()
        return category

    def delete(self, category: Category) -> None:
        self.db.delete(category)
        self.db.commit()
