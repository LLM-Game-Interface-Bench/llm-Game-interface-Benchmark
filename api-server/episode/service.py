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
            game_state = await self._get_game_state()
            episodes = []
            
            for i, prompt in enumerate(request.prompts, 1):
                script_start_time = time.time()
                
                # GameRequest 생성
                game_request = GameRequest(
                    user_prompt=prompt,
                    game_state=game_state,
                    target_llm_model=request.target_llm_model
                )
                
                # LLM Controller 호출
                response = await self._call_llm_game_script(game_request)
                script_process_time = time.time() - script_start_time
                
                # 생성된 스크립트 로그 출력
                print(f"[Episode {i}/{len(request.prompts)}] Generated script for prompt: '{prompt}'")
                print(f"Generated script: {response.script}")
                print(f"Script generation time: {script_process_time:.2f}s")
                print("=" * 50)
                
                # 8001 포트로 스크립트 실행 요청
                last_position = await self._execute_script(response.script)
                
                if last_position is not None:
                    # Episode 생성
                    episode = Episode(
                        user_prompt=prompt,
                        plan="",  # 미구현
                        token=0,  # 미구현
                        generation_time=script_process_time,
                        model=request.target_llm_model,
                        game_state=game_state.model_dump(),
                        scripts=response.script,
                        last_position=last_position,
                        shortest_path=0,  # 미구현
                        score=0  # 미구현
                    )
                    episodes.append(episode)
                else:
                    episodes.append(None)
            
            return episodes
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Episode 생성 실패: {str(e)}")

    async def _get_game_state(self) -> GameState:
        """8001 포트에서 게임 상태 가져오기"""
        game_data = None
        async with httpx.AsyncClient(timeout=10.0) as client:
            for url in TEST_SERVER_URLS:
                try:
                    response = await client.get(f"{url}/game_state")
                    response.raise_for_status()
                    game_data = response.json()["game_state"]
                    break
                except Exception:
                    continue
            
            if not game_data:
                raise Exception("test-server에 연결할 수 없습니다. 모든 URL 시도 실패")
        
        # GameState 객체로 변환
        map_data = MapData(**game_data["map"])
        return GameState(map=map_data, api=game_data["api"])

    async def _call_llm_game_script(self, game_request: GameRequest) -> GameResponse:
        """LLM Controller의 /game-script 엔드포인트 호출"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8000/llm/game-script",  # 내부 호출
                json=game_request.model_dump(),
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return GameResponse(**response.json())

    async def _execute_script(self, script: str) -> Optional[dict]:
        """스크립트를 8001 포트로 전송하여 실행 결과 받기"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                for url in TEST_SERVER_URLS:
                    try:
                        response = await client.post(
                            f"{url}/simulate",
                            json={"script": script},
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