from sqlalchemy.orm import Session
from typing import Optional
from domain.entities.sold_product import SoldProduct


class SoldProductRepo:

    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> list[SoldProduct]:
        return self.db.query(SoldProduct).all()

    def get_by_id(self, id: int) -> Optional[SoldProduct]:
        return self.db.query(SoldProduct).filter(SoldProduct.id == id).first()

    def create(self, sold_product: SoldProduct) -> SoldProduct:
        self.db.add(sold_product)
        self.db.commit()
        self.db.refresh(sold_product)
        return sold_product

    def create_many(self, sold_products: list[SoldProduct]) -> list[SoldProduct]:
        for sold_product in sold_products:
            self.db.add(sold_product)
        self.db.commit()
        for sold_product in sold_products:
            self.db.refresh(sold_product)
        return sold_products
