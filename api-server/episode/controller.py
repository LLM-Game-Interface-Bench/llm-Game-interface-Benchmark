from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from common.database import get_db
from .service import EpisodeService
from .schema import Episode, EpisodeCreate, EpisodeGenerateResponse, EpisodeGenerateScriptsResponse, EpisodeGenerateScriptsRequest, EpisodeGenerateRequest, AutoBenchmarkRequest, AutoBenchmarkResponse
from typing import Union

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


@router.post("/auto", response_model=AutoBenchmarkResponse)
async def auto_benchmark(request: AutoBenchmarkRequest, db: Session = Depends(get_db)):
    """MAS 자동 벤치마킹 시스템"""
    episode_service = EpisodeService(db)
    return await episode_service.auto_benchmark(request)