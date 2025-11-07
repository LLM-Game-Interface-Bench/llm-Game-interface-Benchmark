from sqlalchemy.orm import Session
from fastapi import HTTPException
from .entity import Episode
from .schema import EpisodeCreate, EpisodeGenerateResponse, EpisodeGenerateScriptsResponse, EpisodeGenerateScriptsRequest, EpisodeGenerateRequest, GamePlan
from common.config import TEST_SERVER_URLS
from common.schemas.game_request import GameRequest, GameState, MapData
from common.schemas.game_response import GameResponse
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
    
    def get_episodes(self, skip: int = 0, limit: int = 100):
        return self.db.query(Episode).offset(skip).limit(limit).all()
    
    def get_episode_by_id(self, episode_id: int):
        db_episode = self.db.query(Episode).filter(Episode.id == episode_id).first()
        if not db_episode:
            raise HTTPException(status_code=404, detail="Episode not found")
        return db_episode
    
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
                    script_process_time = time.time() - script_start_time
                    
                    # 생성된 스크립트 로그 출력
                    print(f"[Script Generation {i}/{len(request.prompts)}] Generated script for prompt: '{prompt}'")
                    print(f"Generated script: {response.script}")
                    print(f"Script generation time: {script_process_time:.2f}s")
                    print("=" * 50)
                    
                    # 스크립트 정보 저장
                    script_responses.append({
                        'prompt': prompt,
                        'script': response.script,
                        'plan': response.plan,
                        'token': response.totalTokenCount,
                        'generation_time': script_process_time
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
                
                scores_data = self.calculate_scores(script_info, last_position)
                
                if last_position is not None:
                    # Episode 생성 및 데이터베이스 저장
                    episode = Episode(
                        user_prompt=script_info['prompt'],
                        plan=script_info['plan'],
                        token=script_info['token'],
                        generation_time=script_info['generation_time'],
                        model=request.target_llm_model,
                        game_state=game_state.model_dump(),
                        scripts=script_info['script'],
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
            

    async def _get_game_state(self, map_number) -> GameState:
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
    
    def calculate_scores(self, script_info:dict,last_position:dict)->dict:
        """Calculate comprehensive score for episode"""
        
        goal_pos = {'x':15,'y':34}
        init_pos={'x':15,'y':5}

        goal_score = 1.0 if goal_pos==last_position else 0.0
        
        # Distance improvement score
        
        initial_distance = ((goal_pos['x'] - init_pos['x'])**2 + (goal_pos['y'] - init_pos['y'])**2)**0.5
        final_distance = ((goal_pos['x'] - last_position['x'])**2 + (goal_pos['y'] - last_position['y'])**2)**0.5

        distance_score = max(0, (initial_distance - final_distance) / initial_distance)

        # Token efficiency score (lower token usage = higher score)
        token_efficiency = max(0, 1.0 - (script_info['token']/ 10000))
        
        # Time efficiency score
        time_efficiency = max(0, 1.0 - (script_info['generation_time'] / 30))
        
        # Weighted final score
        final_score = (
            goal_score * 0.4 +
            distance_score * 0.25 +
            token_efficiency * 0.15 +
            time_efficiency * 0.2
        )
        
        scores={
            'success':goal_score,
            'distance_score':distance_score,
            'token_score':token_efficiency,
            'time_score':time_efficiency,
            'score':final_score
        }

        return scores

    def export_episodes_to_csv(self, episodes: List[Union[Episode, None]], model_name: str):
        """Export episodes to CSV file"""
        import csv
        import os
        from datetime import datetime
        
        # Filter out None episodes
        valid_episodes = [ep for ep in episodes if ep is not None]
        
        if not valid_episodes:
            print("No valid episodes to export")
            return
        
        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"episode_results_{model_name}_{timestamp}.csv"
        filepath = os.path.join(os.path.dirname(__file__), filename)
        
        # CSV headers
        headers = [
            'id', 'user_prompt', 'plan','model', 'generation_time', 'token', 
            'last_position', 'success','distance','token_score','time_score', 'score', 'scripts'
        ]
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(headers)
                
                for episode in valid_episodes:
                    row = [
                        episode.id,
                        episode.user_prompt,
                        episode.plan,
                        episode.model,
                        episode.generation_time,
                        episode.token,
                        str(episode.last_position),
                        episode.success,
                        episode.distance_score,
                        episode.token_score,
                        episode.time_score,
                        episode.score,
                        episode.scripts[:100] + '...' if len(episode.scripts) > 100 else episode.scripts
                    ]
                    writer.writerow(row)
            
            print(f"CSV file exported successfully: {filepath}")
            print(f"Exported {len(valid_episodes)} episodes")
            
        except Exception as e:
            print(f"Error exporting CSV: {str(e)}")

