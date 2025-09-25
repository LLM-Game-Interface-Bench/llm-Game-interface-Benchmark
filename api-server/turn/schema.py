from pydantic import BaseModel
from datetime import datetime
from typing import Dict, List, Any

class TurnBase(BaseModel):
    game_state: Dict[str, Any]
    plan: str
    script: List[str]
    turn_no: int

class TurnCreate(TurnBase):
    pass

class Turn(TurnBase):
    model_config = {"from_attributes": True}
    
    id: int
    created_at: datetime