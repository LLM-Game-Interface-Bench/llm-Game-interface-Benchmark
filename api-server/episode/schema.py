from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional, List, Union

class EpisodeBase(BaseModel):
    user_prompt: str
    plan: Optional[str] = None
    token: Optional[int] = None
    generation_time: float
    model: str
    game_state: Dict[str, Any]
    scripts: str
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
    model_config = {"from_attributes": True}
    
    id: int

class EpisodeGenerateResponse(BaseModel):
    generated_prompts: List[str]

class GamePlan(BaseModel):
    prompt: str
    script: str
    process_time: float
    process_model_id: str
    plan: Optional[str] = None  # LLM이 생성한 계획 설명

class EpisodeGenerateRequest(BaseModel):
    target_llm_model: Optional[str] = None

class EpisodeGenerateScriptsRequest(BaseModel):
    prompts: List[str]
    target_llm_provider: Optional[str] = None
    target_llm_model: Optional[str] = None
    map_index: int

class EpisodeGenerateScriptsResponse(BaseModel):
    game_plans: List[GamePlan]
    total_generation_time: float
    game_context: str

class AutoBenchmarkRequest(BaseModel):
    user_prompts: List[str]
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
