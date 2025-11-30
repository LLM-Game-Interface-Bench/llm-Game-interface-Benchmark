from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, Boolean
from common.base_entity import BaseEntity

class Episode(BaseEntity):
    __tablename__ = "episodes"

    user_prompt = Column(String)
    plan = Column(String)
    token = Column(Integer)
    generation_time = Column(Float)

    multi_agent_system = Column(Boolean)
    plan_model = Column(String)
    validation_model = Column(String)
    script_model = Column(String)
    
    game_state = Column(JSON)
    scripts = Column(String)
    last_position = Column(JSON)  # {"x"= int, "y"= int} 형태로 저장
    success= Column(Float)
    distance_score= Column(Float)
    token_score= Column(Float)
    time_score= Column(Float)
    score= Column(Float)
    fail_count = Column(Integer)
    map_index = Column(Integer)
