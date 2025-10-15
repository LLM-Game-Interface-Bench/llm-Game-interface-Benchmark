import requests
import os
import json
from typing import Dict, Any
from .schema import LLMRequest, LLMResponse, LLMMessage, ChatRequest
from .prompts import get_system_prompt, get_game_api_info, get_game_state_info
import urllib3

# SSL 경고 비활성화
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class LLMService:
    # 프롬프트 캐싱 (클래스 변수)
    _system_prompt = None
    _api_info = None
    _state_info = None
    
    # 이동 명령 매핑 (상수)
    MOVE_MAPPING = {
        'R': 'Game.player:MoveRight();',
        'L': 'Game.player:MoveLeft();',
        'U': 'Game.player:MoveUp();',
        'D': 'Game.player:MoveDown();'
    }
    
    def __init__(self):
        self.base_url = os.getenv("SOONSOON_API_ADDRESS")
        self.api_key = os.getenv("SOONSOON_API_KEY")
        self.headers = {"X-API-Key": self.api_key, "Content-Type": "application/json"}
        
        # 프롬프트 한 번만 로드
        if LLMService._system_prompt is None:
            LLMService._system_prompt = get_system_prompt()
            LLMService._api_info = get_game_api_info()
            LLMService._state_info = get_game_state_info()

    # async def game_chat(self, message: str, game_state: dict = None) -> LLMResponse:
    #
    #     # 캐시된 프롬프트 사용
    #     full_system_prompt = f"{self._system_prompt}\n\n{self._api_info}\n\n{self._state_info}"
    #
    #     # 사용자 메시지에 게임 상태 포함
    #     user_message = message
    #     if game_state:
    #         user_message = f"현재 게임 상태: {game_state}\n\n명령: {message}"
    #
    #     # LLM 요청 생성
    #     llm_request = LLMRequest(
    #         messages=[
    #             LLMMessage(role="system", content=full_system_prompt),
    #             LLMMessage(role="user", content=user_message),
    #         ],
    #         model_id="gemini-2.0-flash-lite",
    #         provider="gemini-text",
    #     )
    #
    #     # LLM 응답 받기
    #     llm_response = await self.generate_text(llm_request)
    #
    #     # 응답 처리 (U,D,R,L → Lua 변환)
    #     processed_response = self._process_game_response(llm_response.response)
    #
    #     # 처리된 응답으로 새 LLMResponse 생성
    #     return LLMResponse(
    #         response=processed_response,
    #         model_id=llm_response.model_id,
    #         provider=llm_response.provider,
    #         usageMetadata=llm_response.usageMetadata
    #     )

    async def generate_text(self, request: LLMRequest) -> LLMResponse:
        try:
            response = requests.post(
                f"{self.base_url}/generate/text",
                headers=self.headers,
                json=request.model_dump(),
                verify=False  # SSL 인증서 검증 비활성화
            )
            response.raise_for_status()
            return LLMResponse(**response.json())
        except requests.exceptions.RequestException as e:
            raise Exception(f"LLM API 호출 실패: {str(e)}")

    async def simple_chat(self, chat_request: ChatRequest) -> LLMResponse:
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=chat_request.message)],
            model_id="gemini-2.0-flash-lite",
            provider="gemini-text",
        )
        return await self.generate_text(llm_request)

    def _convert_moves_to_lua(self, moves: str) -> str:
        """
        U,D,R,L 문자열을 Lua 스크립트로 변환
        
        Args:
            moves: "RRU" 같은 이동 문자열
            
        Returns:
            str: Lua 스크립트
        """
        if not moves:
            return ""
        
        return moves

        lua_commands = []
        for move in moves:
            move_upper = move.upper()
            if move_upper in self.MOVE_MAPPING:
                lua_commands.append(self.MOVE_MAPPING[move_upper])
        
        return '\n'.join(lua_commands)
    
    def _process_game_response(self, llm_response: str) -> str:
        """
        LLM 응답을 처리하여 Unity 호환 형식으로 변환
        
        Args:
            llm_response: LLM이 반환한 응답 문자열
            
        Returns:
            str: Unity용 JSON (script 필드 포함)
        """
        try:
            # JSON 코드 블록에서 실제 JSON 추출
            if '```json' in llm_response:
                start = llm_response.find('```json') + 7
                end = llm_response.find('```', start)
                json_str = llm_response[start:end].strip()
            else:
                json_str = llm_response
            
            # JSON 파싱
            response_data = json.loads(json_str)
            
            # moves 필드가 있으면 script로 변환
            if 'moves' in response_data:
                moves = response_data['moves']
                script = self._convert_moves_to_lua(moves)
                
                # Unity 호환 형식으로 변환
                unity_response = {
                    "plan": response_data.get('plan', ''),
                    "script": script,
                    "moves": moves
                }
                
                return json.dumps(unity_response)
            
            # moves 필드가 없으면 원본 그대로
            return json_str
            
        except (json.JSONDecodeError, KeyError) as e:
            # 파싱 실패 시 원본 반환
            return llm_response

    async def health_check(self) -> Dict[str, Any]:
        try:
            test_request = ChatRequest(message="안녕하세요")
            await self.simple_chat(test_request)
            return {"status": "healthy", "api_url": self.base_url}
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}
