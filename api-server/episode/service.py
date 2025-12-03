from sqlalchemy.orm import Session
from fastapi import HTTPException
from episode.entity import Episode
from .schema import EpisodeCreate, EpisodeGenerateResponse, EpisodeGenerateScriptsResponse, EpisodeGenerateScriptsRequest, EpisodeGenerateRequest, GamePlan, AutoBenchmarkRequest, AutoBenchmarkResponse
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
    
    def delete_all_episodes(self):
        """모든 Episode 데이터 삭제"""
        # 방법 1: SQLAlchemy ORM 방식 (한 번의 SQL DELETE 실행)
        deleted_count = self.db.query(Episode).delete()
        self.db.commit()
        return {"deleted_count": deleted_count, "message": f"{deleted_count}개의 에피소드가 삭제되었습니다."}
    
    async def generate_prompts(self, request: EpisodeGenerateRequest) -> EpisodeGenerateResponse:
        """8001 포트에서 게임 상태를 가져와 프롬프트 10개 생성"""
        try:
            # 게임 상태 가져오기
            game_state = await self._get_game_state()
            
            # 프롬프트 생성을 위한 특별한 요청
            prompt_generation_request = GameRequest(
                user_prompt='''
                This is API call for generating prompts. This call shares the codes for making scripts, so you should ignore the commands that order you to generate movement scripts.
                Based on this game situation, generate 10 different natural language commands that a player might use to navigate and complete objectives.           
                Each command should be a simple, actionable instruction. Return only the natural prompt, one per line, without numbers or formatting.
                
                ''',
                game_state=game_state,
                target_llm_model=request.target_llm_model
            )
            
            # LLM Controller 호출
            response = await self._call_llm_game_script(prompt_generation_request)
            
            # 응답에서 프롬프트 리스트 추출
            generated_prompts = self._parse_prompts_from_script(response.script)
            
            return EpisodeGenerateResponse(generated_prompts=generated_prompts)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"프롬프트 생성 실패: {str(e)}")

    async def generate_scripts_from_prompts(self, request: EpisodeGenerateScriptsRequest) -> List[Union[Episode, None]]:
        """각 프롬프트에 대해 스크립트 생성 후 8001 포트로 실행하여 Episode 생성"""
        try:
            print(f"[DEBUG] Starting script generation with model: {request.target_llm_model}")
            game_state = await self._get_game_state(request.map_index)
            
            # 1단계: 모든 프롬프트에 대해 스크립트 생성
            script_responses = []
            for i, prompt in enumerate(request.prompts, 1):
                try:
                    print(f"[DEBUG] Processing prompt {i}/{len(request.prompts)}: '{prompt}'")
                    script_start_time = time.time()
                    
                    # GameRequest 생성
                    game_request = GameRequest(
                        user_prompt=prompt,
                        game_state=game_state,
                        target_llm_provider = request.target_llm_provider,
                        target_llm_model=request.target_llm_model
                    )
                    
                    # LLM Controller 호출
                    response = await self._call_llm_game_script(game_request)
     
                    # 생성된 스크립트 로그 출력
                    print(f"[Script Generation {i}/{len(request.prompts)}] Generated script for prompt: '{prompt}'")
                    print(f"Generated script: {response.script}")
                    print(f"Script generation time: {response.process_time:.2f}s")
                    print("=" * 50)
                    
                    # 스크립트 정보 저장
                    script_responses.append({
                        'prompt': prompt,
                        'script': response.script,
                        'plan': response.plan,
                        'token': response.totalTokenCount,
                        'generation_time': response.process_time,
                        'player_pos':response.player_pos,
                        'goal_pos':response.goal_pos,
                        'fail_count': getattr(response, 'fail_count', 0)
                    })
                    
                except Exception as script_error:
                    print(f"[ERROR] Script generation failed for prompt {i}: '{prompt}'")
                    print(f"[ERROR] Model: {request.target_llm_model}")
                    print(f"[ERROR] Error type: {type(script_error).__name__}")
                    print(f"[ERROR] Error message: {str(script_error)}")
                    print(f"[ERROR] Full traceback:")
                    import traceback
                    traceback.print_exc()
                    print("=" * 50)
                    raise script_error  # 재발생시켜 상위에서 처리
            
            # 2단계: 생성된 스크립트들을 각각 실행하여 Episode 생성
            episodes = []
            for i, script_info in enumerate(script_responses, 1):
                print(f"[Script Execution {i}/{len(script_responses)}] Executing script for prompt: '{script_info['prompt']}'")
                
                # 8001 포트로 스크립트 실행 요청
                last_position = await self._execute_script(script_info['script'], request.map_index)
                
                scores_data = calculate_scores(script_info, game_state, last_position, last_position)

                if last_position is not None:
                    # Episode 생성 및 데이터베이스 저장
                    episode = Episode(
                        user_prompt=script_info['prompt'],
                        plan=script_info['plan'],
                        token=script_info['token'],
                        generation_time=script_info['generation_time'],
                        multi_agent_system=False,
                        plan_model=request.target_llm_model,
                        validation_model=request.target_llm_model,
                        script_model=request.target_llm_model,
                        game_state=game_state.model_dump(),
                        scripts=script_info['script'],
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
                    episodes.append(episode)
                    print(f"Episode created successfully with last_position: {last_position}")
                else:
                    episodes.append(None)
                    print("Episode creation failed - script execution returned None")
                
                print("-" * 30)
            
            # Generate CSV file after completion
            #self.export_episodes_to_csv(episodes, request.target_llm_model)
            return episodes
            
        except Exception as e:
            print(f"[CRITICAL ERROR] Episode generation completely failed")
            print(f"[CRITICAL ERROR] Model: {request.target_llm_model}")
            print(f"[CRITICAL ERROR] Error type: {type(e).__name__}")
            print(f"[CRITICAL ERROR] Error message: {str(e)}")
            print(f"[CRITICAL ERROR] Full traceback:")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=500, detail=f"Episode 생성 실패 (Model: {request.target_llm_model}): {str(e)}")
            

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
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                for url in TEST_SERVER_URLS:
                    try:
                        response = await client.post(
                            f"{url}/simulate",
                            json={"script": script, "map_index": map_index},
                            headers={"Content-Type": "application/json"}
                        )
                        response.raise_for_status()
                        result = response.json()
                        
                        # {"x": int, "y": int} 형태 검증
                        if isinstance(result, dict) and "x" in result and "y" in result:
                            return result
                        else:
                            return None
                            
                    except Exception:
                        continue
                        
                return None  # 모든 URL 시도 실패
                
        except Exception:
            return None

    def _parse_prompts_from_script(self, script: str) -> List[str]:
        """스크립트에서 프롬프트 리스트 추출 (간단한 파싱)"""
        if not script:
            return ["Move to the goal", "Explore the area", "Find the exit"]
        
        # 줄바꿈으로 분리하고 정리
        lines = [line.strip() for line in script.split('\n') if line.strip()]
        
        # 최대 10개까지만
        return lines[:10] if lines else ["Move to the goal"]
    
    def generate_csv_content(self, start_id: int = None, count: int = None) -> str:
        """Generate CSV content as string for download"""
        import csv
        import io
        from datetime import datetime
        
        # Filter episodes based on parameters
        if start_id is not None and count is not None:
            # Get episodes starting from start_id with count limit
            valid_episodes = self.db.query(Episode).filter(Episode.id >= start_id).limit(count).all()
        else:
            # Get all episodes
            valid_episodes = self.get_episodes(0, 10000)
        
        if not valid_episodes:
            return ""
        
        # CSV headers
        headers = [
            'id', 'user_prompt', 'plan','mas','plan_model','validation_model','script_model', 'generation_time', 'token', 
            'last_position', 'success','distance','token_score','time_score', 'score', 'scripts','fail_count','map_index'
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
                episode.scripts[:100] + '...' if episode.scripts and len(episode.scripts) > 100 else episode.scripts,
                episode.fail_count,
                episode.map_index
            ]
            writer.writerow(row)
        
        return output.getvalue()

    async def auto_benchmark(self, request: AutoBenchmarkRequest) -> AutoBenchmarkResponse:

        try:
            # Use dynamic provider_model_pairs or fallback to hardcoded pairs
            if request.node_pools and len(request.provider_model_pairs) > 0:
                # Dynamic mode: use node_pools to generate combinations
                print(f"[DEBUG] Raw node_pools: {request.node_pools}")
                print(f"[DEBUG] Type of node_pools: {type(request.node_pools)}")
                
                try:
                    plan_pool, validate_pool, script_pool = request.node_pools
                    print(f"[DEBUG] plan_pool: {plan_pool}, type: {type(plan_pool)}")
                    print(f"[DEBUG] validate_pool: {validate_pool}, type: {type(validate_pool)}")
                    print(f"[DEBUG] script_pool: {script_pool}, type: {type(script_pool)}")
                    
                    # Ensure pools are lists
                    if not isinstance(plan_pool, (list, tuple)):
                        plan_pool = [plan_pool]
                    if not isinstance(validate_pool, (list, tuple)):
                        validate_pool = [validate_pool]
                    if not isinstance(script_pool, (list, tuple)):
                        script_pool = [script_pool]
                    
                    # Generate all combinations from pools
                    combinations = []
                    for plan_idx in plan_pool:
                        for validate_idx in validate_pool:
                            for script_idx in script_pool:
                                combinations.append((plan_idx, validate_idx, script_idx))
                except Exception as pool_error:
                    print(f"[ERROR] Failed to parse node_pools: {pool_error}")
                    raise Exception(f"Invalid node_pools format: {pool_error}")
                
                total_combinations = len(combinations)
                print(f"[AUTO BENCHMARK] Using dynamic provider-model pools")
                print(f"[AUTO BENCHMARK] Available pairs: {len(request.provider_model_pairs)}")
                print(f"[AUTO BENCHMARK] Plan pool: {plan_pool}")
                print(f"[AUTO BENCHMARK] Validate pool: {validate_pool}")
                print(f"[AUTO BENCHMARK] Script pool: {script_pool}")
                print(f"[AUTO BENCHMARK] All combinations: {combinations}")
                print(f"[AUTO BENCHMARK] Generated combinations: {len(combinations)}")
            else:
                # Fallback mode: use hardcoded pairs
                plan_validate_pairs=[
                    {"provider": "gemini-text", "model": "gemini-2.0-flash-lite"}
                ]
                script_pairs=[
                    {"provider": "gemini-text", "model": "gemini-2.0-flash-lite"}
                ]
                
                from .schema import ProviderModelPair
                plan_validate_objs = [ProviderModelPair(**pair) for pair in plan_validate_pairs]
                script_objs = [ProviderModelPair(**pair) for pair in script_pairs]
                
                # Generate all combinations
                combinations = []
                for plan_idx in range(len(plan_validate_objs)):
                    for validate_idx in range(len(plan_validate_objs)):
                        for script_idx in range(len(script_objs)):
                            combinations.append((plan_idx, validate_idx, script_idx))
                
                # Use hardcoded pairs as provider_model_pairs
                request.provider_model_pairs = plan_validate_objs + script_objs
                total_combinations = len(combinations)
                print(f"[AUTO BENCHMARK] Using fallback hardcoded pairs")
                print(f"[AUTO BENCHMARK] Generated combinations: {len(combinations)}")
            
            total_executions = len(request.user_prompts) * total_combinations * request.execution_count
            completed_executions = 0
            created_episode_ids = []
            
            print(f"[AUTO BENCHMARK] Prompts: {len(request.user_prompts)}")
            print(f"[AUTO BENCHMARK] Total combinations per prompt: {total_combinations}")
            print(f"[AUTO BENCHMARK] Total executions: {total_executions}")
        
            # 게임 상태 가져오기
            game_state = await self._get_game_state(request.map_index)
        
            # Dynamic combination testing
            for prompt_idx,prompt in enumerate(request.user_prompts):
                for combination in combinations:
                    plan_idx, validate_idx, script_idx = combination
                    
                    # Get provider-model pairs from indices and ensure they are objects
                    from .schema import ProviderModelPair
                    
                    plan_pair = request.provider_model_pairs[plan_idx]
                    validate_pair = request.provider_model_pairs[validate_idx]
                    script_pair = request.provider_model_pairs[script_idx]
                    
                    for execution_num in range(request.execution_count):
                        try:
                            progress_percent = round((completed_executions / total_executions) * 100, 1)
                            print(f"[AUTO BENCHMARK] {progress_percent}% ({completed_executions + 1}/{total_executions})")
                            print(f"Prompt: {prompt}")
                            print(f"Plan: {plan_pair.provider}/{plan_pair.model}")
                            print(f"Validate: {validate_pair.provider}/{validate_pair.model}")
                            print(f"Script: {script_pair.provider}/{script_pair.model}")

                            # MasModelSpecificRequest 생성 (각 노드별 provider-model 지정)
                            mas_request = MasModelSpecificRequest(
                                user_prompt=prompt,
                                game_state=game_state,
                                plan_provider=plan_pair.provider,
                                plan_model=plan_pair.model,
                                validation_provider=validate_pair.provider,
                                validation_model=validate_pair.model,
                                script_provider=script_pair.provider,
                                script_model=script_pair.model
                            )
                                
                            # MAS 호출
                            response = await self._call_mas_gen(mas_request)
                                
                            # 스크립트 실행
                            last_position = await self._execute_script(response.script, request.map_index)
                                
                            if last_position is not None:
                                # 점수 계산을 위한 script_info 생성
                                script_info = {
                                    'prompt': prompt,
                                    'script': response.script,
                                    'plan': response.plan,
                                    'token': response.totalTokenCount,
                                    'generation_time': response.process_time,
                                    'player_pos': response.player_pos,
                                    'goal_pos': response.goal_pos,
                                    'fail_count': getattr(response, 'fail_count', 0)
                                }
                                    
                                # Use first predict_move or last_position as fallback
                                predict = request.predict_move[prompt_idx]
                                scores_data = calculate_scores(script_info, game_state, last_position, predict)
                                    
                                # Episode 생성 및 저장
                                episode = Episode(
                                    user_prompt=prompt,
                                    plan=response.plan,
                                    token=response.totalTokenCount,
                                    generation_time=response.process_time,
                                    multi_agent_system=request.multi_agent_system,
                                    plan_model=plan_pair.model,
                                    validation_model=validate_pair.model,
                                    script_model=script_pair.model,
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
                                    
                                print(f"Episode created successfully with ID: {episode.id}")
                            else:
                                print(f"Script execution failed")
                                
                            completed_executions += 1
                                
                        except Exception as e:
                            print(f"[ERROR] Execution failed: {str(e)}")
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
            # Use provider_model_pairs if available, otherwise fallback
            if request.provider_model_pairs:
                total_combinations = len(request.user_prompts) * len(request.provider_model_pairs)
                total_executions = total_combinations * request.execution_count
            else:
                # Fallback to old format
                total_combinations = len(request.user_prompts) * len(getattr(request, 'plan_models', []))
                total_executions = total_combinations * request.execution_count
            
            completed_executions = 0
            created_episode_ids = []
            
            print(f"[SINGLE BENCHMARK] Starting with {total_combinations} combinations, {total_executions} total executions")
            
            # 게임 상태 가져오기
            game_state = await self._get_game_state(request.map_index)
            
            # 모든 조합 실행
            for prompt_idx, user_prompt in enumerate(request.user_prompts):
                for pair in request.provider_model_pairs:
                    for execution_num in range(request.execution_count):
                        try:
                            progress_percent = round((completed_executions / total_executions) * 100, 1)
                            print(f"[SINGLE BENCHMARK] {progress_percent}% ({completed_executions + 1}/{total_executions})")
                            print(f"Prompt: {user_prompt[:50]}...")
                            print(f"Model: {pair.model}/{pair.provider}")
                            
                            # GameRequest 생성 (싱글 에이전트용)
                            game_request = GameRequest(
                                user_prompt=user_prompt,
                                game_state=game_state,
                                target_llm_model=pair.model,
                                target_llm_provider=pair.provider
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
                                    
                                predict = request.predict_move[prompt_idx]
                                scores_data = calculate_scores(script_info, game_state, last_position, predict)
                                    
                                # Episode 생성 및 저장
                                episode = Episode(
                                    user_prompt=user_prompt,
                                    plan=game_response.plan,
                                    token=game_response.totalTokenCount,
                                    generation_time=game_response.process_time,
                                    multi_agent_system=False,
                                    plan_model=pair.model,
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
                                    
                                print(f"✅ Episode created successfully with ID: {episode.id}")
                            else:
                                print(f"❌ Script execution failed")
                                
                            completed_executions += 1
                                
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

    def get_episode_statistics(self):
        """Episode 통계 데이터 조회"""
        try:
            from sqlalchemy import func, case, text
            
            # 데이터베이스 연결 테스트
            print(f"[DEBUG] Database session: {self.db}")
            print(f"[DEBUG] Episode class: {Episode}")
            print(f"[DEBUG] Episode table name: {Episode.__tablename__}")
            
            # 직접 SQL 실행 테스트
            from sqlalchemy import text
            result = self.db.execute(text("SELECT COUNT(*) FROM episodes")).scalar()
            print(f"[DEBUG] Direct SQL count: {result}")
            
            total_episodes = self.db.query(Episode).count()
            print(f"[DEBUG] ORM count: {total_episodes}")
            
            # 첫 번째 레코드 확인
            first_episode = self.db.query(Episode).first()
            print(f"[DEBUG] First episode: {first_episode}")
            if first_episode:
                print(f"[DEBUG] First episode ID: {first_episode.id}")
            
            if total_episodes == 0:
                print("[DEBUG] No episodes found, returning default stats")
                return {
                    "total_episodes": 0,
                    "success_rate": {"average": 0.0, "high_success_count": 0, "low_success_count": 0},
                    "scores": {"average": 0.0, "minimum": 0.0, "maximum": 0.0},
                    "tokens": {"average": 0.0, "minimum": 0, "maximum": 0},
                    "generation_time": {"average": 0.0, "minimum": 0.0, "maximum": 0.0},
                    "model_performance": [],
                    "agent_comparison": []
                }
            
            success_stats = self.db.query(
                func.avg(func.coalesce(Episode.success, 0)).label('avg_success'),
                func.count(case((Episode.success >= 0.8, 1))).label('high_success'),
                func.count(case((Episode.success < 0.5, 1))).label('low_success')
            ).first()
            
            score_stats = self.db.query(
                func.avg(func.coalesce(Episode.score, 0)).label('avg_score'),
                func.min(func.coalesce(Episode.score, 0)).label('min_score'),
                func.max(func.coalesce(Episode.score, 0)).label('max_score')
            ).first()
            
            token_stats = self.db.query(
                func.avg(func.coalesce(Episode.token, 0)).label('avg_token'),
                func.min(func.coalesce(Episode.token, 0)).label('min_token'),
                func.max(func.coalesce(Episode.token, 0)).label('max_token')
            ).first()
            
            time_stats = self.db.query(
                func.avg(func.coalesce(Episode.generation_time, 0)).label('avg_time'),
                func.min(func.coalesce(Episode.generation_time, 0)).label('min_time'),
                func.max(func.coalesce(Episode.generation_time, 0)).label('max_time')
            ).first()
            
            model_stats = self.db.query(
                Episode.plan_model,
                func.count(Episode.id).label('count'),
                func.avg(func.coalesce(Episode.success, 0)).label('avg_success'),
                func.avg(func.coalesce(Episode.score, 0)).label('avg_score')
            ).filter(Episode.plan_model.isnot(None)).group_by(Episode.plan_model).all()
            
            agent_comparison = self.db.query(
                Episode.multi_agent_system,
                func.count(Episode.id).label('count'),
                func.avg(func.coalesce(Episode.success, 0)).label('avg_success'),
                func.avg(func.coalesce(Episode.score, 0)).label('avg_score'),
                func.avg(func.coalesce(Episode.generation_time, 0)).label('avg_time')
            ).group_by(Episode.multi_agent_system).all()
            
            return {
                "total_episodes": total_episodes,
                "success_rate": {
                    "average": float(success_stats.avg_success or 0),
                    "high_success_count": int(success_stats.high_success or 0),
                    "low_success_count": int(success_stats.low_success or 0)
                },
                "scores": {
                    "average": float(score_stats.avg_score or 0),
                    "minimum": float(score_stats.min_score or 0),
                    "maximum": float(score_stats.max_score or 0)
                },
                "tokens": {
                    "average": float(token_stats.avg_token or 0),
                    "minimum": int(token_stats.min_token or 0),
                    "maximum": int(token_stats.max_token or 0)
                },
                "generation_time": {
                    "average": float(time_stats.avg_time or 0),
                    "minimum": float(time_stats.min_time or 0),
                    "maximum": float(time_stats.max_time or 0)
                },
                "model_performance": [
                    {
                        "model": stat.plan_model or "Unknown",
                        "count": int(stat.count or 0),
                        "avg_success": float(stat.avg_success or 0),
                        "avg_score": float(stat.avg_score or 0)
                    } for stat in model_stats
                ],
                "agent_comparison": [
                    {
                        "type": "Multi-Agent" if stat.multi_agent_system else "Single-Agent",
                        "count": int(stat.count or 0),
                        "avg_success": float(stat.avg_success or 0),
                        "avg_score": float(stat.avg_score or 0),
                        "avg_time": float(stat.avg_time or 0)
                    } for stat in agent_comparison
                ]
            }
        except Exception as e:
            print(f"[ERROR] Statistics calculation failed: {str(e)}")
            import traceback
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            return {
                "total_episodes": 0,
                "success_rate": {"average": 0.0, "high_success_count": 0, "low_success_count": 0},
                "scores": {"average": 0.0, "minimum": 0.0, "maximum": 0.0},
                "tokens": {"average": 0.0, "minimum": 0, "maximum": 0},
                "generation_time": {"average": 0.0, "minimum": 0.0, "maximum": 0.0},
                "model_performance": [],
                "agent_comparison": []
            }

    async def _call_mas_gen(self, mas_request: MasModelSpecificRequest) -> GameResponse:
        """MAS 생성 API 호출"""
        try:
            async with httpx.AsyncClient(timeout=100.0) as client:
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
