from sqlalchemy.orm import Session
from typing import Optional
from domain.entities.pending_sale import PendingSale


class PendingSaleRepo:

    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> list[PendingSale]:
        return self.db.query(PendingSale).all()

    def get_by_payment_id(self, payment_id: str) -> Optional[PendingSale]:
        return (
            self.db.query(PendingSale)
            .filter(PendingSale.payment_id == payment_id)
            .first()
        )

    def create(self, pending_sale: PendingSale) -> PendingSale:
        self.db.add(pending_sale)
        self.db.commit()
        self.db.refresh(pending_sale)
        return pending_sale

    def delete(self, pending_sale: PendingSale) -> None:
        self.db.delete(pending_sale)
        self.db.commit()
