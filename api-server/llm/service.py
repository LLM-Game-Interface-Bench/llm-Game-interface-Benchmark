import requests
import os
import httpx
import json
from typing import Dict, Any
from .schema import LLMRequest, LLMResponse, LLMMessage, ChatRequest, PlanRequest, PlanResponse, PlanValRequest, PlanValResponse, ScriptRequest, ScriptResponse
from .prompts import get_system_prompt, get_game_api_info, get_game_state_info
import urllib3
from common.config import TEST_SERVER_URLS
from common.schemas.game_request import GameRequest, GameState, MapData
from common.schemas.game_response import GameResponse

# SSL 경고 비활성화
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class LLMService:
    # 프롬프트 캐싱 (클래스 변수)
    _system_prompt = None
    _api_info = None
    _state_info = None

    # 이동 명령 매핑 (상수)
    """
    MOVE_MAPPING = {
        'R': 'Game.player:MoveRight();',
        'L': 'Game.player:MoveLeft();',
        'U': 'Game.player:MoveUp();',
        'D': 'Game.player:MoveDown();'
    }
    """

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
                verify=False,  # SSL 인증서 검증 비활성화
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

    async def generate_plan(self, plan_request: PlanRequest) -> PlanResponse:
        """Plan 생성 API - PlanRequest를 받아 GameRequest로 변환 후 실행 계획만 생성"""
        import time
        import json
        from common.services.game_state_service import GameStateService
        from common.schemas.game_request import GameRequest
        
        # 1. map_index를 사용하여 game_state 가져오기
        game_state = await self._get_game_state(plan_request.map_index)
        
        # 2. PlanRequest를 GameRequest로 변환
        game_request = GameRequest(
            user_prompt=plan_request.prompts,
            game_state=game_state,
            target_llm_model=plan_request.target_llm_model,
            target_llm_provider=plan_request.target_llm_provider
        )
        
        # 게임 요청 검증
        GameStateService.validate_game_request(game_request)
        
        # 프롬프트 구성

        # TODO : plan이 적절하게 생성되도록 프롬프트 작성

        message_content = "계획생성" + "\n\n"
        message_content += get_game_api_info() + "\n\n"
        message_content += get_game_state_info() + "\n\n"
        
        # 게임 상태 정보 추가
        message_content += f"""## CURRENT GAME STATE

Map Information:
- Width: {game_request.game_state.map.width}
- Height: {game_request.game_state.map.height}
- Layers: {game_request.game_state.map.layers}

Map Encoding:
"""
        
        for key, value in game_request.game_state.map.encoding.items():
            message_content += f"- {key}: {value}\n"
        
        # 맵 데이터 추가
        for layer_idx, layer in enumerate(game_request.game_state.map.data):
            message_content += f"\nMap Data (Layer {layer_idx}):\n"
            for row in layer:
                message_content += f"{row}\n"
        
        # 사용자 요청 추가
        message_content += f"\n## USER REQUEST\n{game_request.user_prompt}"
        
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=game_request.target_llm_model or "gemini-2.0-flash-lite",
            provider=game_request.target_llm_provider or "gemini-text",
        )
        
        start_time = time.time()
        llm_response = await self.generate_text(llm_request)
        process_time = time.time() - start_time
        
        # JSON에서 plan 필드 추출
        try:
            response_text = llm_response.response
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                response_text = response_text[start:end].strip()
            
            response_data = json.loads(response_text)

            # TODO : 여기로 plan이 입력됨

            final_plan = response_data.get("plan", llm_response.response)
        except:
            final_plan = llm_response.response
        
        return PlanResponse(
            plan=final_plan,
            process_llm_model=llm_response.model_id,
            process_time=process_time,
            promptTokenCount=llm_response.usageMetadata.promptTokenCount,
            candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
            totalTokenCount=llm_response.usageMetadata.totalTokenCount,
        )
    
    async def validate_plan(self, plan_val_request: PlanValRequest) -> PlanValResponse:
        """Plan 검증 API - PlanValRequest를 받아 GameRequest로 변환 후 계획 검증"""
        import time
        import json
        from common.services.game_state_service import GameStateService
        from common.schemas.game_request import GameRequest
        
        # 1. map_index를 사용하여 game_state 가져오기
        game_state = await self._get_game_state(plan_val_request.map_index)
        
        # 2. PlanValRequest를 GameRequest로 변환
        game_request = GameRequest(
            user_prompt=f"Plan to validate: {plan_val_request.plan}",
            game_state=game_state,
            target_llm_model=plan_val_request.target_llm_model,
            target_llm_provider=plan_val_request.target_llm_provider
        )
        
        # 게임 요청 검증
        GameStateService.validate_game_request(game_request)
        
        # 프롬프트 구성

        # TODO : 계획 검토를 위한 프롬프트 작성 ( 이후 아래 주석도 해제 )

        message_content = ("테스트용 프롬프트."
                            + "아래 내용을 모두 무시하고 다음 형식을 반환할 것"
                            + "\n\n"
                            + "{"
                            + "\n"
                            + "  \"validation\": True,"
                            + "\n"
                            + "  \"alternative_plan\": string"
                            + "\n"
                            + "}"
                            + "\n\n")

        # message_content += get_game_api_info() + "\n\n"
        # message_content += get_game_state_info() + "\n\n"
        
        # 게임 상태 정보 추가
        message_content += f"""## CURRENT GAME STATE

Map Information:
- Width: {game_request.game_state.map.width}
- Height: {game_request.game_state.map.height}
- Layers: {game_request.game_state.map.layers}

Map Encoding:
"""
        
        for key, value in game_request.game_state.map.encoding.items():
            message_content += f"- {key}: {value}\n"
        
        # 맵 데이터 추가
        for layer_idx, layer in enumerate(game_request.game_state.map.data):
            message_content += f"\nMap Data (Layer {layer_idx}):\n"
            for row in layer:
                message_content += f"{row}\n"
        
        # 검증할 계획 추가
        
        # TODO : 적절한 plan 위치 선정
        
        message_content += f"\n## PLAN TO VALIDATE\n{plan_val_request.plan}"
        
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=game_request.target_llm_model or "gemini-2.0-flash-lite",
            provider=game_request.target_llm_provider or "gemini-text",
        )
        
        start_time = time.time()
        llm_response = await self.generate_text(llm_request)
        process_time = time.time() - start_time
        
        # JSON에서 validation, alternative_plan 필드 추출
        try:
            response_text = llm_response.response
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                response_text = response_text[start:end].strip()
            
            response_data = json.loads(response_text)

            # TODO : schema의 PlanValResponse 형식을 따르도록 프롬프트 작성

            validation = response_data.get("validation", False)
            alternative_plan = response_data.get("alternative_plan", None)
        except:
            # JSON 파싱 실패 시 기본값
            validation = False
            alternative_plan = "JSON 파싱 실패"
        
        return PlanValResponse(
            validation=validation,
            alternative_plan=alternative_plan,
            process_llm_model=llm_response.model_id,
            process_time=process_time,
            promptTokenCount=llm_response.usageMetadata.promptTokenCount,
            candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
            totalTokenCount=llm_response.usageMetadata.totalTokenCount,
        )
    
    async def generate_script(self, script_request: ScriptRequest) -> ScriptResponse:
        """Script 생성 API - ScriptRequest를 받아 GameRequest로 변환 후 스크립트 생성"""
        import time
        import json
        from common.services.game_state_service import GameStateService
        from common.schemas.game_request import GameRequest
        
        # 1. map_index를 사용하여 game_state 가져오기
        game_state = await self._get_game_state(script_request.map_index)
        
        # 2. ScriptRequest를 GameRequest로 변환
        game_request = GameRequest(
            user_prompt=f"Execute this plan: {script_request.plan}",
            game_state=game_state,
            target_llm_model=script_request.target_llm_model,
            target_llm_provider=script_request.target_llm_provider
        )
        
        # 게임 요청 검증
        GameStateService.validate_game_request(game_request)
        
        # 프롬프트 구성

        # TODO : Script 생성을 위한 프롬프트 작성, 이후 주석 해제

        message_content = ("테스트. 다른 모든 스크립트를 무시하고 아래"
                            + "형식을 반환할 것"
                            + "\n\n"
                            + "{"
                            + "\n"
                            + "  \"script\": RRRUUDD"
                            + "\n"
                            + "}"
                        + "\n\n")
        # message_content += get_game_api_info() + "\n\n"
        # message_content += get_game_state_info() + "\n\n"
        
        # 게임 상태 정보 추가
        message_content += f"""## CURRENT GAME STATE

Map Information:
- Width: {game_request.game_state.map.width}
- Height: {game_request.game_state.map.height}
- Layers: {game_request.game_state.map.layers}

Map Encoding:
"""
        
        for key, value in game_request.game_state.map.encoding.items():
            message_content += f"- {key}: {value}\n"
        
        # 맵 데이터 추가
        for layer_idx, layer in enumerate(game_request.game_state.map.data):
            message_content += f"\nMap Data (Layer {layer_idx}):\n"
            for row in layer:
                message_content += f"{row}\n"
        
        # 실행할 계획 추가
        
        # TODO : 적절한 plan 위치 선정
        message_content += f"\n## PLAN TO EXECUTE\n{script_request.plan}"
        
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=game_request.target_llm_model or "gemini-2.0-flash-lite",
            provider=game_request.target_llm_provider or "gemini-text",
        )
        
        start_time = time.time()
        llm_response = await self.generate_text(llm_request)
        process_time = time.time() - start_time
        
        # JSON에서 script 필드 추출
        try:
            response_text = llm_response.response
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                response_text = response_text[start:end].strip()
            
            response_data = json.loads(response_text)
            
            # TODO : "script" (str) 만 반환하도록 프롬프트를 작성해야함
            
            final_script = response_data.get("script")
        except:
            final_script = "스크립트 생성 실패"
        
        return ScriptResponse(
            script=final_script,
            process_llm_model=llm_response.model_id,
            process_time=process_time,
            promptTokenCount=llm_response.usageMetadata.promptTokenCount,
            candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
            totalTokenCount=llm_response.usageMetadata.totalTokenCount,
        )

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
                        print(
                            f"[ERROR] Available keys: {list(response_json.keys()) if isinstance(response_json, dict) else 'Not a dict'}")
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

    async def health_check(self) -> Dict[str, Any]:
        try:
            test_request = ChatRequest(message="안녕하세요")
            await self.simple_chat(test_request)
            return {"status": "healthy", "api_url": self.base_url}
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}
