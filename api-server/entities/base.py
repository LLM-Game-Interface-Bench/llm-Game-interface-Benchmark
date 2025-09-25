from sqlalchemy import Column, Integer, DateTime
from sqlalchemy.sql import func
from config.database import Base

class BaseEntity(Base):
    __abstract__ = True
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())