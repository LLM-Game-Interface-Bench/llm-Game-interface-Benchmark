from pydantic import BaseModel


class GameResponse(BaseModel):
    process_llm_model: str
    process_time: float
    script: str
    plan: str
    promptTokenCount: int
    candidatesTokenCount: int
    totalTokenCount: int
    player_pos: tuple
    goal_pos: tuple
    fail_count: int = 0
