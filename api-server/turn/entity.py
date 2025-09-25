from sqlalchemy import Column, String, Integer, JSON
from common.base_entity import BaseEntity

class Turn(BaseEntity):
    __tablename__ = "turns"

    game_state = Column(JSON)
    plan = Column(String)
    script = Column(JSON)
    turn_no = Column(Integer)