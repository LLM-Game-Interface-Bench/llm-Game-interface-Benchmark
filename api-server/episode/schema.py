from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional, List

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

class EpisodeGenerateResponse(BaseModel):
    generated_prompts: List[str]
    game_context: str
    generation_time: float

class GamePlan(BaseModel):
    prompt: str
    script: str
    process_time: float
    process_model_id: str

class EpisodeGenerateRequest(BaseModel):
    target_llm_model: Optional[str] = None

class EpisodeGenerateScriptsRequest(BaseModel):
    prompts: List[str]
    target_llm_model: Optional[str] = None

class EpisodeGenerateScriptsResponse(BaseModel):
    game_plans: List[GamePlan]
    total_generation_time: float
    game_context: str