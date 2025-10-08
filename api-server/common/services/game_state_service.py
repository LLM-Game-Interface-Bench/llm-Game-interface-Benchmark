from ..schemas.game_request import GameRequest, GameState, MapData
from ..schemas.game_response import GameResponse
import time
import json


class GameStateService:
    @staticmethod
    def validate_game_request(request: GameRequest) -> bool:
        """게임 요청 데이터 검증"""
        try:
            # 기본 필드 검증은 Pydantic이 처리
            # 추가 비즈니스 로직 검증
            if not request.user_prompt.strip():
                raise ValueError("User prompt cannot be empty")
            
            if not request.game_state.api:
                raise ValueError("API list cannot be empty")
            
            return True
        except Exception as e:
            raise ValueError(f"Game request validation failed: {str(e)}")
    
    @staticmethod
    def create_llm_context(request: GameRequest) -> str:
        """LLM에 전달할 컨텍스트 생성"""
        context = {
            "rule_prompt": request.rule_prompt,
            "user_prompt": request.user_prompt,
            "game_state": {
                "map": request.game_state.map.dict(),
                "api": request.game_state.api
            }
        }
        return json.dumps(context, indent=2)
    
    @staticmethod
    def create_mock_response(request: GameRequest) -> GameResponse:
        """테스트용 모의 응답 생성"""
        start_time = time.time()
        
        # 간단한 모의 스크립트 생성
        available_apis = request.game_state.api
        mock_script = "\n".join(available_apis[:2]) if available_apis else "No API available"
        
        process_time = time.time() - start_time
        
        return GameResponse(
            process_llm_model=request.target_llm_model or "MockModel",
            process_time=process_time,
            script=mock_script
        )