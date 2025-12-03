from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from common.database import get_db
from .service import EpisodeService
from .schema import Episode, EpisodeCreate, EpisodeGenerateResponse, EpisodeGenerateScriptsResponse, EpisodeGenerateScriptsRequest, EpisodeGenerateRequest, AutoBenchmarkRequest, AutoBenchmarkResponse
from typing import Union
import os

router = APIRouter(prefix="/episodes", tags=["episodes"])

@router.post("/", response_model=Episode)
def create_episode(episode: EpisodeCreate, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.create_episode(episode)

@router.get("/", response_model=List[Episode])
def read_episodes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.get_episodes(skip, limit)

@router.get("/benchmark-stats")
async def get_episode_stats(db: Session = Depends(get_db)):
    """Episode 통계 데이터 조회"""
    episode_service = EpisodeService(db)
    return episode_service.get_episode_statistics()

@router.get("/download-csv")
async def download_episodes_csv(download_type: str = "all", start_id: int = None, count: int = None, db: Session = Depends(get_db)):
    """Episode 데이터를 CSV로 다운로드"""
    from fastapi.responses import Response
    from datetime import datetime
    
    episode_service = EpisodeService(db)
    
    if download_type == "current" and start_id is not None and count is not None:
        csv_content = episode_service.generate_csv_content(start_id, count)
        filename_suffix = f"current_{count}_episodes"
    else:
        csv_content = episode_service.generate_csv_content()
        filename_suffix = "all_episodes"
    
    if not csv_content:
        raise HTTPException(status_code=404, detail="No episodes found")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"episode_results_{filename_suffix}_{timestamp}.csv"
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.post("/generate", response_model=EpisodeGenerateResponse)
async def generate_episode_prompts(request: EpisodeGenerateRequest, db: Session = Depends(get_db)):
    """게임 상태 기반 프롬프트 10개 생성"""
    episode_service = EpisodeService(db)
    return await episode_service.generate_prompts(request)

@router.post("/generate-scripts", response_model=List[Union[Episode, None]])
async def generate_episode_scripts(request: EpisodeGenerateScriptsRequest, db: Session = Depends(get_db)):
    """프롬프트 리스트로 Episode 생성 (실행 결과 포함)"""
    episode_service = EpisodeService(db)
    return await episode_service.generate_scripts_from_prompts(request)

@router.post("/auto/mas", response_model=AutoBenchmarkResponse)
async def auto_benchmark_mas(request: AutoBenchmarkRequest, db: Session = Depends(get_db)):
    """MAS 자동 벤치마킹 시스템 (멀티에이전트)"""
    print("[DEBUG] MAS benchmark endpoint called!", flush=True)
    print(f"[DEBUG] Request data: {request.model_dump()}", flush=True)
    episode_service = EpisodeService(db)
    return await episode_service.auto_benchmark(request)

@router.post("/auto/single", response_model=AutoBenchmarkResponse)
async def auto_benchmark_single(request: AutoBenchmarkRequest, db: Session = Depends(get_db)):
    """싱글 에이전트 벤치마킹 시스템"""
    print("[DEBUG] Single benchmark endpoint called!", flush=True)
    print(f"[DEBUG] Request data: {request.model_dump()}", flush=True)
    episode_service = EpisodeService(db)
    return await episode_service.auto_benchmark_single(request)

@router.post("/test/mas")
async def run_mas_test(request: dict):
    """Execute MAS test directly"""
    import httpx
    print("[DEBUG] ===========================================", flush=True)
    print("[DEBUG] MAS test endpoint called!", flush=True)
    print(f"[DEBUG] Request received: {request}", flush=True)
    
    try:
        # Extract config from request
        config = {
            "map_index": request.get("map_index", 1),
            "execution_count": request.get("execution_count", 1),
            "provider_model_pairs": request.get("provider_model_pairs", []),
            "node_pools": request.get("node_pools", None)
        }
        print(f"[DEBUG] Config: {config}", flush=True)
        
        # Direct test execution (copied from test script)
        base_url = "http://localhost:8000"
        
        test_prompts = [
            "Move up 2 times",
            "Move far up and then move far right", 
            "Move to the goal"
        ]
        
        # Get map index from config or default
        map_index = config.get('map_index')
        print(f"[DEBUG] Using map_index: {map_index}")

        #Expected Movement
        if map_index == 1:
            target_movements = [
                "UU",
                "UUURRR",
                {"x": 4, "y": 4}
            ]
            print(f"[DEBUG] Map 1 selected - target_movements: {target_movements}")
        elif map_index == 2:
            target_movements = [
                "UU",
                "UUUUURRRR",
                {"x": 8, "y": 1}
            ]
            print(f"[DEBUG] Map 2 selected - target_movements: {target_movements}")
        elif map_index == 3:     
            target_movements = [
                "UU",
                "UUUUUUUUUUUUURRRRRR",
                {"x": 31, "y": 14}
            ]
            print(f"[DEBUG] Map 3 selected - target_movements: {target_movements}")
        else:
            print(f"[DEBUG] Unknown map_index: {map_index}, using default target_movements")
            target_movements = ["UU", "UUURRR", {"x": 4, "y": 4}]
            
        provider_model_pairs = config.get('provider_model_pairs', [
            {"provider": "gemini-text", "model": "gemini-2.0-flash-lite"}
        ])
        
        node_pools = config.get('node_pools', [[0], [0], [0]])
        exec_count = config.get('execution_count', 1)
        map_index = config.get('map_index', 1)
        
        payload = {
            "user_prompts": test_prompts,
            "predict_move": target_movements,
            "multi_agent_system": True,
            "provider_model_pairs": provider_model_pairs,
            "node_pools": node_pools,
            "execution_count": exec_count,
            "map_index": map_index
        }
        
        print(f"[DEBUG] Calling /episodes/auto/mas with payload: {payload}", flush=True)
        
        async with httpx.AsyncClient(timeout=100000) as client:
            response = await client.post(
                f"{base_url}/episodes/auto/mas",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"[DEBUG] Response Status: {response.status_code}", flush=True)
            
            if response.status_code == 200:
                result = response.json()
                print("[DEBUG] ✅ Auto benchmark completed!", flush=True)
                return {"success": True, "result": result, "completed_executions": result.get("completed_executions", 0), "created_episode_ids": result.get("created_episode_ids", [])}
            else:
                error = response.text
                print(f"[DEBUG] ❌ Auto benchmark failed: {error}", flush=True)
                return {"success": False, "error": error}
                
    except Exception as e:
        print(f"[ERROR] Exception in MAS test: {str(e)}", flush=True)
        import traceback
        print(f"[ERROR] Traceback: {traceback.format_exc()}", flush=True)
        return {"success": False, "error": str(e)}

@router.post("/test/single")
async def run_single_test(request: dict):
    """Execute Single test directly"""
    import httpx
    print("[DEBUG] ===========================================", flush=True)
    print("[DEBUG] Single test endpoint called!", flush=True)
    print(f"[DEBUG] Request received: {request}", flush=True)
    
    try:
        # Extract config from request
        config = {
            "map_index": request.get("map_index", 1),
            "execution_count": request.get("execution_count", 1),
            "provider_model_pairs": request.get("provider_model_pairs", [])
        }
        print(f"[DEBUG] Config: {config}", flush=True)
        
        # Direct test execution (copied from test script)
        base_url = "http://localhost:8000"
        
        test_prompts = [
            "Move up 2 times",
            "Move far up and then move far right",
            "Move to the goal"
        ]
        
        map_index = config.get('map_index')
        print(f"[DEBUG] Using map_index: {map_index}")

        #Expected Movement
        if map_index == 1:
            target_movements = [
                "UU",
                "UUURRR",
                {"x": 4, "y": 4}
            ]
            print(f"[DEBUG] Map 1 selected - target_movements: {target_movements}")
        elif map_index == 2:
            target_movements = [
                "UU",
                "UUUUURRRR",
                {"x": 8, "y": 1}
            ]
            print(f"[DEBUG] Map 2 selected - target_movements: {target_movements}")
        elif map_index == 3:     
            target_movements = [
                "UU",
                "UUUUUUUUUUUUURRRRRR",
                {"x": 31, "y": 14}
            ]
            print(f"[DEBUG] Map 3 selected - target_movements: {target_movements}")
        else:
            print(f"[DEBUG] Unknown map_index: {map_index}, using default target_movements")
            target_movements = ["UU", "UUURRR", {"x": 4, "y": 4}]
            
        
        provider_model_pairs = config.get('provider_model_pairs', [
            {"provider": "gemini-text", "model": "gemini-2.0-flash-lite"}
        ])
        
        exec_count = config.get('execution_count', 1)
        map_index = config.get('map_index', 1)
        
        payload = {
            "user_prompts": test_prompts,
            "predict_move": target_movements,
            "multi_agent_system": False,
            "provider_model_pairs": provider_model_pairs,
            "execution_count": exec_count,
            "map_index": map_index
        }
        
        print(f"[DEBUG] Calling /episodes/auto/single with payload: {payload}", flush=True)
        
        async with httpx.AsyncClient(timeout=100000) as client:
            response = await client.post(
                f"{base_url}/episodes/auto/single",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"[DEBUG] Response Status: {response.status_code}", flush=True)
            
            if response.status_code == 200:
                result = response.json()
                print("[DEBUG] ✅ Single agent benchmark completed!", flush=True)
                return {"success": True, "result": result, "completed_executions": result.get("completed_executions", 0), "created_episode_ids": result.get("created_episode_ids", [])}
            else:
                error = response.text
                print(f"[DEBUG] ❌ Single agent benchmark failed: {error}", flush=True)
                return {"success": False, "error": error}
                
    except Exception as e:
        print(f"[ERROR] Exception in Single test: {str(e)}", flush=True)
        import traceback
        print(f"[ERROR] Traceback: {traceback.format_exc()}", flush=True)
        return {"success": False, "error": str(e)}

@router.get("/test/ping")
async def test_ping():
    """Simple test endpoint to verify API routing"""
    print("[DEBUG] Ping endpoint called!", flush=True)
    return {"status": "ok", "message": "Test endpoint is working"}

@router.delete("/all")
def delete_all_episodes(db: Session = Depends(get_db)):
    """모든 Episode 데이터 삭제"""
    episode_service = EpisodeService(db)
    return episode_service.delete_all_episodes()

@router.get("/{episode_id}", response_model=Episode)
def read_episode(episode_id: int, db: Session = Depends(get_db)):
    episode_service = EpisodeService(db)
    return episode_service.get_episode_by_id(episode_id)
