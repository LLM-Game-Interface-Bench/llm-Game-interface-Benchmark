from sqlalchemy import Column, String
from .base import BaseEntity

class User(BaseEntity):
    __tablename__ = "users"

    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)