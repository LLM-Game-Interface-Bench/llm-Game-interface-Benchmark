from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional, List

class Episode(BaseModel):
    id: int
    user_prompt: str
    plan: Optional[str] = None
    token: Optional[int] = None
    generation_time: float
    model: str
    game_state: Dict[str, Any]
    scripts: str
    last_position: Optional[Dict[str, int]] = None
    shortest_path: Optional[int] = None
    score: Optional[int] = None

class EpisodeGenerateScriptsRequest(BaseModel):
    prompts: List[str]
    target_llm_provider: str
    target_llm_model: str