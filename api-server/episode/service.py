from sqlalchemy.orm import Session
from fastapi import HTTPException
from .entity import Episode
from .schema import EpisodeCreate, AutoBenchmarkRequest, AutoBenchmarkResponse
from common.config import TEST_SERVER_URLS
from common.schemas.game_request import GameRequest, GameState, MapData, MasModelSpecificRequest
from common.schemas.game_response import GameResponse
from .calculate import calculate_scores
import time
import httpx
import logging
from typing import List, Optional, Union

class EpisodeService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_episode(self, episode: EpisodeCreate):
        db_episode = Episode(**episode.model_dump())
        self.db.add(db_episode)
        self.db.commit()
        self.db.refresh(db_episode)
        return db_episode
    
    def get_episodes(self, skip: int = 0, limit: int = 10000):
        return self.db.query(Episode).offset(skip).limit(limit).all()
    
    def get_episode_by_id(self, episode_id: int):
        db_episode = self.db.query(Episode).filter(Episode.id == episode_id).first()
        if not db_episode:
            raise HTTPException(status_code=404, detail="Episode not found")
        return db_episode

    async def _get_game_state(self, map_number: int = 1) -> GameState:
        """8001 포트에서 게임 상태 가져오기"""
        game_data = None
        async with httpx.AsyncClient(timeout=10.0) as client:
            for url in TEST_SERVER_URLS:
                try:
                    print(f"[DEBUG] Requesting game state from: {url}/game-state?map={map_number}")
                    response = await client.get(f"{url}/game-state?map={map_number}")
                    response.raise_for_status()
                    
                    response_json = response.json()
                    print(f"[DEBUG] Game state response: {response_json}")
                    
                    if response_json is None:
                        print(f"[ERROR] Response JSON is None from {url}")
                        continue
                        
                    if "game_state" not in response_json:
                        print(f"[ERROR] 'game_state' key not found in response from {url}")
                        print(f"[ERROR] Available keys: {list(response_json.keys()) if isinstance(response_json, dict) else 'Not a dict'}")
                        continue
                        
                    game_data = response_json["game_state"]
                    print(f"[DEBUG] Successfully got game_data from {url}")
                    break
                    
                except Exception as e:
                    print(f"[ERROR] Failed to get game state from {url}: {str(e)}")
                    continue
            
            if not game_data:
                raise Exception("test-server에 연결할 수 없습니다. 모든 URL 시도 실패")
        
        # GameState 객체로 변환
        map_data = MapData(**game_data["map"])
        return GameState(map=map_data, api=game_data["api"])

    async def _call_llm_game_script(self, game_request: GameRequest) -> GameResponse:
        """LLM Controller의 /game-script 엔드포인트 호출"""
        try:
            print(f"[DEBUG] Calling LLM with model: {game_request.target_llm_model}")
            # 타임 아웃을 100초로 늘림
            async with httpx.AsyncClient(timeout=100.0) as client:
                response = await client.post(
                    "http://localhost:8000/llm/game-script",  # 내부 호출
                    json=game_request.model_dump(),
                    headers={"Content-Type": "application/json"}
                )
                
                print(f"[DEBUG] LLM API response status: {response.status_code}")
                
                if response.status_code != 200:
                    print(f"[ERROR] LLM API returned non-200 status: {response.status_code}")
                    print(f"[ERROR] Response text: {response.text}")
                
                response.raise_for_status()
                response_data = response.json()
                print(f"[DEBUG] LLM API response received successfully")
                return GameResponse(**response_data)
                
        except httpx.TimeoutException as e:
            print(f"[ERROR] LLM API timeout for model {game_request.target_llm_model}: {str(e)}")
            raise Exception(f"LLM API 타임아웃 (Model: {game_request.target_llm_model})")
        except httpx.HTTPStatusError as e:
            print(f"[ERROR] LLM API HTTP error for model {game_request.target_llm_model}: {e.response.status_code}")
            print(f"[ERROR] Response content: {e.response.text}")
            raise Exception(f"LLM API HTTP 오류 (Model: {game_request.target_llm_model}, Status: {e.response.status_code})")
        except Exception as e:
            print(f"[ERROR] Unexpected error calling LLM API for model {game_request.target_llm_model}: {str(e)}")
            raise Exception(f"LLM API 호출 실패 (Model: {game_request.target_llm_model}): {str(e)}")

    async def _execute_script(self, script: str, map_index: int) -> Optional[dict]:
        """스크립트를 8001 포트로 전송하여 실행 결과 받기"""
        print(f"[DEBUG] Executing script on map {map_index}: {script[:100]}...")
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                for url in TEST_SERVER_URLS:
                    try:
                        print(f"[DEBUG] Trying URL: {url}/simulate")
                        response = await client.post(
                            f"{url}/simulate",
                            json={"script": script, "map_index": map_index},
                            headers={"Content-Type": "application/json"}
                        )
                        print(f"[DEBUG] Response status: {response.status_code}")
                        response.raise_for_status()
                        result = response.json()
                        print(f"[DEBUG] Response result: {result}")
                        
                        # {"x": int, "y": int} 형태 검증
                        if isinstance(result, dict) and "x" in result and "y" in result:
                            print(f"[DEBUG] Valid position result: {result}")
                            return result
                        else:
                            print(f"[DEBUG] Invalid result format: {result}")
                            return None
                            
                    except Exception as e:
                        print(f"[DEBUG] Failed to execute script on {url}: {str(e)}")
                        continue
                        
                print(f"[DEBUG] All URLs failed for script execution")
                return None  # 모든 URL 시도 실패
                
        except Exception as e:
            print(f"[DEBUG] Script execution error: {str(e)}")
            return None

    def _parse_prompts_from_script(self, script: str) -> List[str]:
        """스크립트에서 프롬프트 리스트 추출 (간단한 파싱)"""
        if not script:
            return ["Move to the goal", "Explore the area", "Find the exit"]
        
        # 줄바꿈으로 분리하고 정리
        lines = [line.strip() for line in script.split('\n') if line.strip()]
        
        # 최대 10개까지만
        return lines[:10] if lines else ["Move to the goal"]
    
    def generate_csv_content(self) -> str:
        """Generate CSV content as string for download"""
        import csv
        import io
        from datetime import datetime
        
        # Filter out None episodes
        valid_episodes = self.get_episodes(0, 10000)
        
        if not valid_episodes:
            return ""
        
        # CSV headers
        headers = [
            'id', 'user_prompt', 'plan','mas','plan_model','validation_model','script_model', 'generation_time', 'token', 
            'last_position', 'success','distance','token_score','time_score', 'score', 'scripts'
        ]
        
        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        
        for episode in valid_episodes:
            row = [
                episode.id,
                episode.user_prompt,
                episode.plan,
                getattr(episode, 'multi_agent_system', True),
                getattr(episode, 'plan_model', ''),
                getattr(episode, 'validation_model', ''),
                getattr(episode, 'script_model', ''),
                episode.generation_time,
                episode.token,
                str(episode.last_position),
                episode.success,
                episode.distance_score,
                episode.token_score,
                episode.time_score,
                episode.score,
                episode.scripts[:100] + '...' if episode.scripts and len(episode.scripts) > 100 else episode.scripts
            ]
            writer.writerow(row)
        
        return output.getvalue()

    async def auto_benchmark_mas(self, request: AutoBenchmarkRequest) -> AutoBenchmarkResponse:
        """MAS 자동 벤치마킹 시스템"""
        try:
            # 총 조합 수 계산
            total_combinations = (
                len(request.user_prompts) * 
                len(request.plan_models) * 
                len(request.validation_models) * 
                len(request.script_models)
            )
            total_executions = total_combinations * request.execution_count
            completed_executions = 0
            created_episode_ids = []
            
            print(f"[AUTO BENCHMARK] Starting MAS benchmark")
            print(f"[AUTO BENCHMARK] Prompts: {len(request.user_prompts)}")
            print(f"[AUTO BENCHMARK] Plan models: {len(request.plan_models)}")
            print(f"[AUTO BENCHMARK] Validation models: {len(request.validation_models)}")
            print(f"[AUTO BENCHMARK] Script models: {len(request.script_models)}")
            print(f"[AUTO BENCHMARK] Total combinations: {total_combinations}")
            print(f"[AUTO BENCHMARK] Total executions: {total_executions}")
        
            # 게임 상태 가져오기
            game_state = await self._get_game_state(request.map_index)
        
            # 모든 조합 테스트
            for user_prompt in request.user_prompts:
                for plan_idx, (plan_model, plan_provider) in enumerate(zip(request.plan_models, request.plan_providers)):
                    for val_idx, (validation_model, validation_provider) in enumerate(zip(request.validation_models, request.validation_providers)):
                        for script_idx, (script_model, script_provider) in enumerate(zip(request.script_models, request.script_providers)):
                            for execution_num in range(request.execution_count):
                                try:
                                    progress_percent = round((completed_executions / total_executions) * 100, 1)
                                    filled = int(progress_percent / 2)  # 50 chars max
                                    bar = '█' * filled + '░' * (50 - filled)
                                    print(f"\n{'='*60}")
                                    print(f"[MAS BENCHMARK] [{bar}] {progress_percent}% ({completed_executions + 1}/{total_executions})")
                                    print(f"Prompt: {user_prompt[:50]}...")
                                    print(f"Models - Plan: {plan_model}/{plan_provider}, Val: {validation_model}/{validation_provider}, Script: {script_model}/{script_provider}")
                                    print(f"{'='*60}")
                                    
                                    # MasModelSpecificRequest 생성
                                    print(f"[DEBUG] Creating MAS request...")
                                    mas_request = MasModelSpecificRequest(
                                        user_prompt=user_prompt,
                                        game_state=game_state,
                                        plan_provider=plan_provider,
                                        plan_model=plan_model,
                                        validation_provider=validation_provider,
                                        validation_model=validation_model,
                                        script_provider=script_provider,
                                        script_model=script_model
                                    )
                                
                                    # MAS 호출
                                    print(f"[DEBUG] Calling MAS API...")
                                    response = await self._call_mas_gen(mas_request)
                                    print(f"[DEBUG] MAS API response received: plan={response.plan[:50]}..., script={response.script[:50]}...")
                                
                                    # 스크립트 실행
                                    print(f"[DEBUG] Executing script...")
                                    last_position = await self._execute_script(response.script, request.map_index)
                                    print(f"[DEBUG] Script execution result: {last_position}")
                                
                                    if last_position is not None:
                                        print(f"[DEBUG] Creating episode...")
                                        # 점수 계산을 위한 script_info 생성
                                        script_info = {
                                            'prompt': user_prompt,
                                            'script': response.script,
                                            'plan': response.plan,
                                            'token': response.totalTokenCount,
                                            'generation_time': response.process_time,
                                            'player_pos': response.player_pos,
                                            'goal_pos': response.goal_pos,
                                            'fail_count': getattr(response, 'fail_count', 0)
                                        }
                                    
                                        # Use default predict position
                                        predict = {"x": 4, "y": 4}
                                        scores_data = calculate_scores(script_info, game_state, last_position, predict)
                                        print(f"[DEBUG] Scores calculated: {scores_data}")
                                    
                                        # Episode 생성 및 저장
                                        episode = Episode(
                                            user_prompt=user_prompt,
                                            plan=response.plan,
                                            token=response.totalTokenCount,
                                            generation_time=response.process_time,
                                            multi_agent_system=True,
                                            plan_model=plan_model,
                                            validation_model=validation_model,
                                            script_model=script_model,
                                            game_state=game_state.model_dump(),
                                            scripts=response.script,
                                            last_position=last_position,
                                            success=scores_data['success'],
                                            distance_score=scores_data['distance_score'],
                                            token_score=scores_data['token_score'],
                                            time_score=scores_data['time_score'],
                                            score=scores_data['score'],
                                            fail_count=script_info['fail_count'],
                                            map_index=request.map_index
                                        )
                                        self.db.add(episode)
                                        self.db.commit()
                                        self.db.refresh(episode)
                                        created_episode_ids.append(episode.id)
                                        
                                        success_rate = len([ep for ep in created_episode_ids]) / (completed_executions + 1) * 100
                                        print(f"✅ Episode created successfully with ID: {episode.id}")
                                        print(f"📊 Success Rate: {success_rate:.1f}% ({len(created_episode_ids)}/{completed_executions + 1})")
                                    else:
                                        print(f"❌ Script execution failed - last_position is None")
                                    
                                    completed_executions += 1
                                    remaining = total_executions - completed_executions
                                    print(f"⏳ Remaining: {remaining} executions")
                                    
                                except Exception as e:
                                    print(f"❌ [ERROR] Execution failed: {str(e)}")
                                    import traceback
                                    print(f"❌ [ERROR] Traceback: {traceback.format_exc()}")
                                    completed_executions += 1
                                    continue
        
            return AutoBenchmarkResponse(
                total_combinations=total_combinations,
                total_executions=total_executions,
                completed_executions=completed_executions,
                status="completed",
                created_episode_ids=created_episode_ids
            )
        
        except Exception as e:
            print(f"[CRITICAL ERROR] Auto benchmark failed: {str(e)}")
            raise HTTPException(status_code=500, detail=f"자동 벤치마킹 실패: {str(e)}")
    
    async def auto_benchmark_single(self, request: AutoBenchmarkRequest) -> AutoBenchmarkResponse:
        """싱글 에이전트 자동 벤치마킹 시스템"""
        try:
            # 총 조합 수 계산 (plan_model만 사용)
            total_combinations = len(request.user_prompts) * len(request.plan_models)
            total_executions = total_combinations * request.execution_count
            completed_executions = 0
            created_episode_ids = []
            
            print(f"[SINGLE BENCHMARK] Starting with {total_combinations} combinations, {total_executions} total executions")
            
            # 게임 상태 가져오기
            game_state = await self._get_game_state(request.map_index)
            
            # 모든 조합 실행
            for user_prompt in request.user_prompts:
                for plan_model, plan_provider in zip(request.plan_models, request.plan_providers):
                    for execution_num in range(request.execution_count):
                        try:
                            progress_percent = round((completed_executions / total_executions) * 100, 1)
                            filled = int(progress_percent / 2)  # 50 chars max
                            bar = '█' * filled + '░' * (50 - filled)
                            print(f"\n{'='*60}")
                            print(f"[SINGLE BENCHMARK] [{bar}] {progress_percent}% ({completed_executions + 1}/{total_executions})")
                            print(f"Prompt: {user_prompt[:50]}...")
                            print(f"Model: {plan_model}/{plan_provider}")
                            print(f"{'='*60}")
                            
                            # GameRequest 생성 (싱글 에이전트용)
                            game_request = GameRequest(
                                user_prompt=user_prompt,
                                game_state=game_state,
                                target_llm_model=plan_model,
                                target_llm_provider=plan_provider
                            )
                            
                            # 싱글 에이전트 LLM 호출
                            game_response = await self._call_llm_game_script(game_request)
                            
                            # 스크립트 실행
                            last_position = await self._execute_script(game_response.script, request.map_index)
                            
                            if last_position is not None:
                                # 점수 계산을 위한 script_info 생성
                                script_info = {
                                    'prompt': user_prompt,
                                    'script': game_response.script,
                                    'plan': game_response.plan,
                                    'token': game_response.totalTokenCount,
                                    'generation_time': game_response.process_time,
                                    'player_pos': game_response.player_pos,
                                    'goal_pos': game_response.goal_pos
                                }
                                
                                scores_data = calculate_scores(script_info, game_state, last_position, {"x": 4, "y": 4})
                                
                                # Episode 생성 및 저장
                                episode = Episode(
                                    user_prompt=user_prompt,
                                    plan=game_response.plan,
                                    token=game_response.totalTokenCount,
                                    generation_time=game_response.process_time,
                                    multi_agent_system=False,
                                    plan_model=plan_model,
                                    validation_model=None,
                                    script_model=None,
                                    game_state=game_state.model_dump(),
                                    scripts=game_response.script,
                                    last_position=last_position,
                                    success=scores_data['success'],
                                    distance_score=scores_data['distance_score'],
                                    token_score=scores_data['token_score'],
                                    time_score=scores_data['time_score'],
                                    score=scores_data['score'],
                                    map_index=request.map_index
                                )
                                self.db.add(episode)
                                self.db.commit()
                                self.db.refresh(episode)
                                created_episode_ids.append(episode.id)
                                
                                success_rate = len([ep for ep in created_episode_ids]) / (completed_executions + 1) * 100
                                print(f"✅ Episode created successfully with ID: {episode.id}")
                                print(f"📊 Success Rate: {success_rate:.1f}% ({len(created_episode_ids)}/{completed_executions + 1})")
                            else:
                                print(f"❌ Script execution failed")
                            
                            completed_executions += 1
                            remaining = total_executions - completed_executions
                            print(f"⏳ Remaining: {remaining} executions")
                            
                        except Exception as e:
                            print(f"❌ [ERROR] Execution failed: {str(e)}")
                            completed_executions += 1
                            continue
            
            return AutoBenchmarkResponse(
                total_combinations=total_combinations,
                total_executions=total_executions,
                completed_executions=completed_executions,
                status="completed",
                created_episode_ids=created_episode_ids
            )
            
        except Exception as e:
            print(f"[CRITICAL ERROR] Single benchmark failed: {str(e)}")
            raise HTTPException(status_code=500, detail=f"싱글 에이전트 벤치마킹 실패: {str(e)}")
    
    async def _call_mas_gen(self, mas_request: MasModelSpecificRequest) -> GameResponse:
        """MAS 생성 API 호출"""
        try:
            # 타임 아웃 200초로 확장 ( gemini-pro 사용시 오래걸릴 경우 대비 )
            async with httpx.AsyncClient(timeout=200.0) as client:
                response = await client.post(
                    "http://localhost:8000/llm/mas-gen",
                    json=mas_request.model_dump(),
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                response_data = response.json()
                return GameResponse(**response_data)
        except Exception as e:
            raise Exception(f"MAS API 호출 실패: {str(e)}")


