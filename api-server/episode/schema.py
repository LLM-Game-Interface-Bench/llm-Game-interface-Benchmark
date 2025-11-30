from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional, List, Union

class EpisodeBase(BaseModel):
    user_prompt: str
    plan: Optional[str] = None
    token: Optional[int] = None
    generation_time: float

    multi_agent_system: Optional[bool] = None
    plan_model: Optional[str] = None
    validation_model: Optional[str] = None
    script_model: Optional[str] = None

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
    id: int
    created_at: datetime
    class Config:


        from_attributes = True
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

class ProviderModelPair(BaseModel):
    provider: str
    model: str

class AutoBenchmarkRequest(BaseModel):
    user_prompts: List[str]
    predict_move: List[Union[dict,str]]
    multi_agent_system: bool = True
    provider_model_pairs: List[ProviderModelPair]
    # Three lists representing model pools for each node:
    # [plan_pool_indices, validate_pool_indices, script_pool_indices]
    # Each list contains indices pointing to provider_model_pairs entries
    node_pools: Optional[List[List[int]]] = None
    execution_count: int = 1
    map_index: int = 1

class AutoBenchmarkResponse(BaseModel):
    total_combinations: int
    total_executions: int
    completed_executions: int
    status: str
    created_episode_ids: List[int]
