from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class UserBase(BaseModel):
    name: str
    email: str


class UserCreate(UserBase):
    pass


class User(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class PromptEchoRequest(BaseModel):
    prompt: str


class PromptEchoResponse(BaseModel):
    prompt: str


class GameMap(BaseModel):
    layout: List[List[str]]
    width: int
    height: int


class PlayerLocation(BaseModel):
    x: int
    y: int


class CurrentState(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    map: GameMap
    player_location: PlayerLocation = Field(alias="player_location")
    tick: Optional[int] = None


class SAMGenerateRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    prompt: str
    game_api: List[str] = Field(default_factory=list, alias="gameAPI")
    current_state: Optional[CurrentState] = Field(default=None, alias="current_state")


class UsageMetadata(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    prompt_token_count: int = Field(default=0, alias="promptTokenCount")
    candidates_token_count: int = Field(default=0, alias="candidatesTokenCount")
    total_token_count: int = Field(default=0, alias="totalTokenCount")


class SAMGenerateResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    plan: str
    script: List[str]
    response: str
    model_id: str = Field(alias="model_id")
    provider: str
    usage_metadata: UsageMetadata = Field(alias="usageMetadata")
