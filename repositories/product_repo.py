from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from domain.entities.product import Product


class ProductRepo:

    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> list[Product]:
        return self.db.query(Product).all()

    def get_by_prod_code(self, prod_code: str) -> Optional[Product]:
        return self.db.query(Product).filter(Product.prod_code == prod_code).first()

    def get_by_category(self, category: str) -> list[Product]:
        return (
            self.db.query(Product)
            .filter(func.upper(Product.category) == category.upper())
            .all()
        )

    def get_by_prod_codes(self, prod_codes: list[str]) -> list[Product]:
        return self.db.query(Product).filter(Product.prod_code.in_(prod_codes)).all()

    def get_prod_codes_by_category(self, category: str) -> list[str]:
        results = (
            self.db.query(Product.prod_code)
            .filter(func.upper(Product.category) == category.upper())
            .all()
        )
        return [r.prod_code for r in results]

    def create(self, product: Product) -> Product:
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def update(self, product: Product) -> Product:
        self.db.merge(product)
        self.db.commit()
        return product

    def delete(self, product: Product) -> None:
        self.db.delete(product)
        self.db.commit()

    def delete_many(self, products: list[Product]) -> None:
        for product in products:
            self.db.delete(product)
        self.db.commit()
