from sqlalchemy.orm import Session
from fastapi import HTTPException
from .entity import Episode
from .schema import EpisodeCreate, EpisodeGenerateResponse, EpisodeGenerateScriptsResponse, GamePlan
from common.schemas.game_request import GameRequest
from llm.service import LLMService
from llm.schema import LLMMessage, LLMRequest
import time
import re
import asyncio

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
            
            # 전체 게임 정보를 포함한 메시지 구성
            message_content = ""
            if request.rule_prompt:
                message_content += f"{request.rule_prompt}\n\n"
            
            message_content += f"""Map Information:
- Width: {request.game_state.map.width}
- Height: {request.game_state.map.height}
- Layers: {request.game_state.map.layers}

Map Encoding:
"""
            
            for key, value in request.game_state.map.encoding.items():
                message_content += f"- {key}: {value}\n"
            
            for layer_idx, layer in enumerate(request.game_state.map.data):
                message_content += f"\nMap Data (Layer {layer_idx}):\n"
                for row in layer:
                    message_content += f"{row}\n"
            
            message_content += f"\nAvailable Commands:\n"
            for cmd in request.game_state.api:
                message_content += f"- {cmd}\n"
            
            message_content += f"""\nBased on this game situation, generate 10 different natural language requests that a player might make.
Each request should be a command-style instruction in English, one per line, without numbers.

Examples:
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
                messages=[LLMMessage(role="user", content=message_content)],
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
        if not llm_response:
            return ["Move to the goal", "Explore the area", "Find the exit"]
        
        lines = llm_response.strip().split('\n')
        prompts = []
        
        for line in lines:
            # 빈 줄 제거
            line = line.strip()
            if not line:
                continue
            
            # 번호 제거 (1., 2., -, * 등)
            line = re.sub(r'^[0-9]+\.\\s*', '', line)
            line = re.sub(r'^[-*]\\s*', '', line)
            
            # 유효한 프롬프트만 추가
            if line and len(line) > 3:
                prompts.append(line)
        
        # 최소 1개는 보장
        if not prompts:
            return ["Move to the goal"]
        
        return prompts[:10]
    
    async def generate_scripts_from_prompts(self, request: GameRequest) -> EpisodeGenerateScriptsResponse:
        """먼저 프롬프트 10개 생성 후 각각으로 스크립트 생성"""
        start_time = time.time()
        
        try:
            # 1. 먼저 프롬프트 10개 생성
            prompt_response = await self.generate_prompts(request)
            
            # 2. 각 프롬프트로 스크립트 생성
            game_plans = []
            llm_service = LLMService()
            
            for prompt in prompt_response.generated_prompts:
                script_start_time = time.time()
                
                message_content = ""
                if request.rule_prompt:
                    message_content += f"{request.rule_prompt}\\n\\n"
                
                message_content += f"""Map Information:
- Width: {request.game_state.map.width}
- Height: {request.game_state.map.height}
- Layers: {request.game_state.map.layers}

Map Encoding:
"""
                
                for key, value in request.game_state.map.encoding.items():
                    message_content += f"- {key}: {value}\\n"
                
                for layer_idx, layer in enumerate(request.game_state.map.data):
                    message_content += f"\\nMap Data (Layer {layer_idx}):\\n"
                    for row in layer:
                        message_content += f"{row}\\n"
                
                message_content += f"\\nAvailable Commands:\\n"
                for cmd in request.game_state.api:
                    message_content += f"- {cmd}\\n"
                
                message_content += f"\\nUser Request: {prompt}\\n\\nGenerate movement commands to fulfill the user request. Return only the commands separated by newlines, without any markdown formatting or explanations."
                
                script_llm_request = LLMRequest(
                    messages=[LLMMessage(role="user", content=message_content)],
                    model_id=request.target_llm_model or "gemini-2.0-flash-lite",
                    provider="gemini-text"
                )
                
                # 스크립트 생성
                script_response = await llm_service.generate_text(script_llm_request)
                script_process_time = time.time() - script_start_time
                
                # GamePlan 생성
                game_plan = GamePlan(
                    prompt=prompt,
                    script=script_response.response,
                    process_time=script_process_time,
                    process_model_id=script_response.model_id
                )
                game_plans.append(game_plan)
            
            total_generation_time = time.time() - start_time
            
            return EpisodeGenerateScriptsResponse(
                game_plans=game_plans,
                total_generation_time=total_generation_time,
                game_context=prompt_response.game_context
            )
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"스크립트 생성 실패: {str(e)}")