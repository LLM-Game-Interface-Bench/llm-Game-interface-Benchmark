from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from common.database import get_db
from .service import EpisodeService
from .schema import Episode, EpisodeCreate, AutoBenchmarkRequest, AutoBenchmarkResponse

router = APIRouter(prefix="/episodes", tags=["episodes"])

@router.post("/", response_model=Episode)
def create_episode(episode: EpisodeCreate, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.create_episode(episode)

@router.get("/", response_model=List[Episode])
def read_episodes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.get_episodes(skip, limit)

@router.get("/download-csv")
async def download_episodes_csv(db: Session = Depends(get_db)):
    """Episode 데이터를 CSV로 다운로드"""
    from fastapi.responses import Response
    from datetime import datetime
    
    episode_service = EpisodeService(db)
    csv_content = episode_service.generate_csv_content()
    
    if not csv_content:
        raise HTTPException(status_code=404, detail="No episodes found")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"episode_results_{timestamp}.csv"
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/{episode_id}", response_model=Episode)
def read_episode(episode_id: int, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.get_episode_by_id(episode_id)


@router.post("/auto/mas", response_model=AutoBenchmarkResponse)
async def auto_benchmark_mas(request: AutoBenchmarkRequest, db: Session = Depends(get_db)):
    """MAS 자동 벤치마킹 시스템 (멀티에이전트)"""
    episode_service = EpisodeService(db)
    return await episode_service.auto_benchmark_mas(request)


@router.post("/auto/single", response_model=AutoBenchmarkResponse)
async def auto_benchmark_single(request: AutoBenchmarkRequest, db: Session = Depends(get_db)):
    """싱글 에이전트 벤치마킹 시스템"""
    episode_service = EpisodeService(db)
    return await episode_service.auto_benchmark_single(request)