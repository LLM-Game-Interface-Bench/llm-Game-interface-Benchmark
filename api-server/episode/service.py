from sqlalchemy.orm import Session
from fastapi import HTTPException
from .entity import Episode
from .schema import EpisodeCreate, EpisodeGenerateResponse
from common.schemas.game_request import GameRequest
from llm.service import LLMService
from llm.schema import LLMMessage, LLMRequest
import time
import re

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
    
    async def generate_prompts(self, request: GameRequest) -> EpisodeGenerateResponse:
        """게임 상태 기반 프롬프트 10개 생성"""
        start_time = time.time()
        
        try:
            # 게임 상황 요약 생성
            game_context = self._create_game_context(request)
            
            # LLM에게 프롬프트 생성 요청
            llm_service = LLMService()
            
            # 프롬프트 생성 메시지 구성
            prompt_message = f"""게임 상황: {game_context}

이 게임 상황에서 플레이어가 할 법한 명령문 형태의 자연어 요청 10개를 생성해주세요.
각 요청은 '~를 해라', '~하세요' 같은 명령문 형태로 한 줄씩 번호 없이 출력해주세요.

예시:
Move to the goal
Go to the stairs
Explore the upper area
Find the exit
Avoid the walls
Head towards the target
Navigate to the next level
Search for items
Reach the destination
Move carefully forward"""
            
            llm_request = LLMRequest(
                messages=[LLMMessage(role="user", content=prompt_message)],
                model_id=request.target_llm_model or "gemini-2.0-flash-lite",
                provider="gemini-text"
            )
            
            # LLM 호출
            llm_response = await llm_service.generate_text(llm_request)
            
            # 응답에서 프롬프트 추출
            generated_prompts = self._parse_prompts(llm_response.response)
            
            generation_time = time.time() - start_time
            
            return EpisodeGenerateResponse(
                generated_prompts=generated_prompts,
                game_context=game_context,
                generation_time=generation_time
            )
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"프롬프트 생성 실패: {str(e)}")
    
    def _create_game_context(self, request: GameRequest) -> str:
        """게임 상태를 요약한 컨텍스트 생성"""
        map_info = request.game_state.map
        
        # 플레이어 위치 찾기
        player_pos = None
        for layer_idx, layer in enumerate(map_info.data):
            for row_idx, row in enumerate(layer):
                for col_idx, cell in enumerate(row):
                    if cell == map_info.encoding.get("player", 1):
                        player_pos = (layer_idx, row_idx, col_idx)
                        break
        
        context = f"{map_info.width}x{map_info.height} map with {map_info.layers} layers"
        if player_pos:
            context += f", player at layer {player_pos[0]} position ({player_pos[1]},{player_pos[2]})"
        
        return context
    
    def _parse_prompts(self, llm_response: str) -> list[str]:
        """LLM 응답에서 프롬프트 리스트 추출"""
        lines = llm_response.strip().split('\n')
        prompts = []
        
        for line in lines:
            # 빈 줄 제거
            line = line.strip()
            if not line:
                continue
            
            # 번호 제거 (1., 2., -, * 등)
            line = re.sub(r'^[0-9]+\.\s*', '', line)
            line = re.sub(r'^[-*]\s*', '', line)
            
            # 유효한 프롬프트만 추가
            if line and len(line) > 3:
                prompts.append(line)
        
        # 최대 10개까지만 반환
        return prompts[:10]