from pydantic import BaseModel


class GameResponse(BaseModel):
    process_llm_model: str
    process_time: float
    script: str
    promptTokenCount: int
    candidatesTokenCount: int
    totalTokenCount: int
