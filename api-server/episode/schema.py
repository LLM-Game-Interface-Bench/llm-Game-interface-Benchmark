from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional, List, Union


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
