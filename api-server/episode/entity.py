from sqlalchemy import Column, String, Integer, Float, DateTime, JSON
from common.base_entity import BaseEntity

class Episode(BaseEntity):
    __tablename__ = "episodes"

    user_prompt = Column(String)
    plan = Column(String)
    token = Column(Integer)
    generation_time = Column(Float)
    model = Column(String)
    game_state = Column(JSON)
    scripts = Column(String)
    last_position = Column(JSON)  # {"x": int, "y": int} 형태로 저장
    shortest_path = Column(Integer)
    score = Column(Integer)