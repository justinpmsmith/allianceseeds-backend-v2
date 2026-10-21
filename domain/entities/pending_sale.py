from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from sqlalchemy.sql import func
from database import Base


class PendingSale(Base):
    __tablename__ = "pending_sale"

    id = Column(Integer, primary_key=True, autoincrement=True)
    insert_time = Column(DateTime, default=func.now())

    payment_id = Column(String, unique=True, nullable=False)

    # JSON stringified list of product codes e.g. '["ABC001", "ABC002"]'
    prod_codes = Column(Text, nullable=False)

    name = Column(String, nullable=False)
    address = Column(Text, nullable=True)
    postal = Column(String, nullable=True)
    total_price = Column(Float, nullable=True)
    shipping_fee = Column(Integer, nullable=True)
    email = Column(String, nullable=True)
    cell = Column(String, nullable=True)