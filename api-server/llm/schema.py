from pydantic import BaseModel
from typing import List, Optional

class LLMMessage(BaseModel):
    role: str  # "user", "assistant", "system"
    content: str

class LLMRequest(BaseModel):
    messages: List[LLMMessage]
    model_id: str = "gemini-2.0-flash-lite"
    provider: str = "gemini-text"

class UsageMetadata(BaseModel):
    promptTokenCount: int
    candidatesTokenCount: int
    totalTokenCount: int

class LLMResponse(BaseModel):
    response: str
    model_id: str
    provider: str
    usageMetadata: UsageMetadata

class ChatRequest(BaseModel):
    message: str

class PlanRequest(BaseModel):
    prompts: str
    map_index: int
    target_llm_provider: Optional[str] = None
    target_llm_model: Optional[str] = None

class PlanResponse(BaseModel):
    plan: str
    process_llm_model: str
    process_time: float
    promptTokenCount: int
    candidatesTokenCount: int
    totalTokenCount: int

class PlanValRequest(BaseModel):
    plan: str
    map_index: int
    target_llm_provider: Optional[str] = None
    target_llm_model: Optional[str] = None

class PlanValResponse(BaseModel):
    validation: bool
    alternative_plan: Optional[str] = None
    process_llm_model: str
    process_time: float
    promptTokenCount: int
    candidatesTokenCount: int
    totalTokenCount: int

class ScriptRequest(BaseModel):
    plan: str
    map_index: int
    target_llm_provider: Optional[str] = None
    target_llm_model: Optional[str] = None

class ScriptResponse(BaseModel):
    script: str
    process_llm_model: str
    process_time: float
    promptTokenCount: int
    candidatesTokenCount: int
    totalTokenCount: int