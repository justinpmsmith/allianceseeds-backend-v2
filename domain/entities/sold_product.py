from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from sqlalchemy.sql import func
from database import Base


class SoldProduct(Base):
    __tablename__ = "sold_product"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date_sold = Column(DateTime, default=func.now())

    prod_code = Column(String, nullable=False)
    category = Column(String, nullable=False)
    name = Column(String, nullable=False)

    # JSON array of media file paths — snapshot of the product at time of sale
    photos = Column(Text, nullable=True)

    price = Column(Float, nullable=False)
    document = Column(Text, nullable=True)
    info = Column(Text, nullable=True)
    quantity = Column(Integer, nullable=False, default=1)

    customer_name = Column(String, nullable=False)
    customer_email = Column(String, nullable=True)
    customer_address = Column(Text, nullable=True)
    customer_postal = Column(String, nullable=True)