from sqlalchemy import Column, String, Integer, JSON
from .base import BaseEntity

class Turn(BaseEntity):
    __tablename__ = "turns"

    game_state = Column(JSON)
    plan = Column(String)
    script = Column(JSON)
    turn_no = Column(Integer)