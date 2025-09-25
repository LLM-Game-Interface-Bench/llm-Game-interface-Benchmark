from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional

class EpisodeBase(BaseModel):
    efficiency: int
    execution_time: float
    initial_game_state: Dict[str, Any]
    instruction_following: int
    plan: str
    provider: str
    score: int
    score_comment: str
    user_prompt: str

class EpisodeCreate(EpisodeBase):
    started_at: datetime

class Episode(EpisodeBase):
    model_config = {"from_attributes": True}
    
    id: int
    created_at: datetime
    ended_at: Optional[datetime] = None
    started_at: datetime