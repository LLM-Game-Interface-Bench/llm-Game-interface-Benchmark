from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional, List, Union


class EpisodeBase(BaseModel):
    user_prompt: Optional[str] = None
    plan: Optional[str] = None
    token: Optional[int] = None
    generation_time: Optional[float] = None
    multi_agent_system: Optional[bool] = None
    plan_model: Optional[str] = None
    validation_model: Optional[str] = None
    script_model: Optional[str] = None
    game_state: Optional[Dict[str, Any]] = None
    scripts: Optional[str] = None
    last_position: Optional[Dict[str, int]] = None
    success: Optional[float] = None
    distance_score: Optional[float] = None
    token_score: Optional[float] = None
    time_score: Optional[float] = None
    score: Optional[float] = None
    fail_count: Optional[int] = None
    map_index: Optional[int] = None


class EpisodeCreate(EpisodeBase):
    pass


class Episode(EpisodeBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ProviderModelPair(BaseModel):
    provider: str
    model: str

class AutoBenchmarkRequest(BaseModel):
    user_prompts: List[str]
    multi_agent_system: bool = True
    plan_models: List[str]
    plan_providers: List[str]
    validation_models: List[str]
    validation_providers: List[str]
    script_models: List[str]
    script_providers: List[str]
    execution_count: int = 1
    map_index: int = 1

class AutoBenchmarkResponse(BaseModel):
    total_combinations: int
    total_executions: int
    completed_executions: int
    status: str
    created_episode_ids: List[int]
