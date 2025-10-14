from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from common.database import get_db
from .service import EpisodeService
from .schema import Episode, EpisodeCreate, EpisodeGenerateResponse
from common.schemas.game_request import GameRequest

router = APIRouter(prefix="/episodes", tags=["episodes"])

@router.post("/", response_model=Episode)
def create_episode(episode: EpisodeCreate, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.create_episode(episode)

@router.get("/", response_model=List[Episode])
def read_episodes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.get_episodes(skip, limit)

@router.get("/{episode_id}", response_model=Episode)
def read_episode(episode_id: int, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.get_episode_by_id(episode_id)

@router.post("/generate", response_model=EpisodeGenerateResponse)
async def generate_episode_prompts(request: GameRequest, db: Session = Depends(get_db)):
    """게임 상태 기반 프롬프트 10개 생성"""
    episode_service = EpisodeService(db)
    return await episode_service.generate_prompts(request)