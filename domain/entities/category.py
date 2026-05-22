from sqlalchemy import Column, Integer, String, Text
from database import Base


class Category(Base):
    __tablename__ = "category"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)

    # Relative file path to the category image e.g. "categories/SEEDS.jpg"
    # Previously stored as a base64 string
    photo = Column(Text, nullable=True)