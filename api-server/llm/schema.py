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

