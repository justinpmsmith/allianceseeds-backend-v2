from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from sqlalchemy.sql import func
from database import Base


class Product(Base):
    __tablename__ = "product"

    id = Column(Integer, primary_key=True, autoincrement=True)
    insert_time = Column(DateTime, default=func.now(), onupdate=func.now())

    prod_code = Column(String, unique=True, nullable=False)
    category = Column(String, nullable=False)
    name = Column(String, nullable=False)

    # Stores a JSON array of relative file paths e.g. ["products/SEEDS/abc123_1.jpg"]
    # Previously stored base64 strings — now stores media file paths
    photos = Column(Text, nullable=True)

    price = Column(Float, nullable=False)

    # Relative file path to the product PDF document e.g. "documents/abc123.pdf"
    # Previously stored as a base64 string
    document = Column(Text, nullable=True)

    info = Column(Text, nullable=True)
    quantity = Column(Integer, nullable=False, default=0)