from sqlalchemy import Column, String, Integer, Float, DateTime, JSON
from common.base_entity import BaseEntity

class Episode(BaseEntity):
    __tablename__ = "episodes"

    efficiency = Column(Integer)
    ended_at = Column(DateTime(timezone=True))
    execution_time = Column(Float)
    initial_game_state = Column(JSON)
    instruction_following = Column(Integer)
    plan = Column(String)
    provider = Column(String)
    score = Column(Integer)
    score_comment = Column(String)
    started_at = Column(DateTime(timezone=True))
    user_prompt = Column(String)