import requests
import os
import httpx
import json
from typing import Dict, List, Any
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



    # 아래는 MAS를 위한 service들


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
        
        # 토큰 사용량 및 시간 출력
        print(f"[Plan Generation] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
        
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
        
        # 토큰 사용량 및 시간 출력
        print(f"[Plan Validation] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
        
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
        
        # 토큰 사용량 및 시간 출력
        print(f"[Script Generation] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
        
        return ScriptResponse(
            script=final_script,
            process_llm_model=llm_response.model_id,
            process_time=process_time,
            promptTokenCount=llm_response.usageMetadata.promptTokenCount,
            candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
            totalTokenCount=llm_response.usageMetadata.totalTokenCount,
        )
    
    async def mas_generate(self, plan_request: PlanRequest) -> GameResponse:
        """Multi Agent System 순차 실행 API - Plan 생성 → 검증 → Script 생성"""
        import time
        import asyncio
        
        total_start_time = time.time()
        
        # 1단계: Plan 생성
        print("\n[MAS] 1단계: Plan 생성 시작...")
        import sys
        sys.stdout.flush()
        try:
            plan_response = await asyncio.wait_for(
                self.generate_plan(plan_request), 
                timeout=60.0
            )
            print(f"[MAS] Plan 생성 완료: {plan_response.plan[:100]}...")
            sys.stdout.flush()
        except asyncio.TimeoutError:
            raise Exception("Plan 생성 타임아웃 (60초)")
        
        # 2단계: Plan 검증
        print("\n[MAS] 2단계: Plan 검증 시작...")
        sys.stdout.flush()
        plan_val_request = PlanValRequest(
            plan=plan_response.plan,
            map_index=plan_request.map_index,
            target_llm_provider=plan_request.target_llm_provider,
            target_llm_model=plan_request.target_llm_model
        )
        
        try:
            validation_response = await asyncio.wait_for(
                self.validate_plan(plan_val_request),
                timeout=60.0
            )
            print(f"[MAS] Plan 검증 완료: validation={validation_response.validation}")
            sys.stdout.flush()
        except asyncio.TimeoutError:
            raise Exception("Plan 검증 타임아웃 (60초)")
        
        # 3단계: 최종 Plan 결정 및 Script 생성
        if validation_response.validation:
            final_plan = plan_response.plan
            print(f"[MAS] 원본 Plan 채택: {final_plan[:50]}...")
            sys.stdout.flush()
        else:
            final_plan = validation_response.alternative_plan or plan_response.plan
            print(f"[MAS] 대안 Plan 채택: {final_plan[:50]}...")
            sys.stdout.flush()
        
        print("\n[MAS] 3단계: Script 생성 시작...")
        sys.stdout.flush()
        script_request = ScriptRequest(
            plan=final_plan,
            map_index=plan_request.map_index,
            target_llm_provider=plan_request.target_llm_provider,
            target_llm_model=plan_request.target_llm_model
        )
        
        try:
            script_response = await asyncio.wait_for(
                self.generate_script(script_request),
                timeout=60.0
            )
            print(f"[MAS] Script 생성 완료: {script_response.script[:50]}...")
            sys.stdout.flush()
        except asyncio.TimeoutError:
            raise Exception("Script 생성 타임아웃 (60초)")
        
        total_process_time = time.time() - total_start_time
        print(f"[MAS] 전체 처리 완료: {total_process_time:.2f}초")
        
        # 4단계: 스크립트 실행
        print("\n[MAS] 4단계: 스크립트 실행 시작...")
        sys.stdout.flush()
        last_position = await self._execute_script(script_response.script, plan_request.map_index)
        
        if last_position is not None:
            print(f"[MAS] 스크립트 실행 완료: {last_position}")
            sys.stdout.flush()
        else:
            print("[MAS] 스크립트 실행 실패")
            sys.stdout.flush()
            last_position = {"x": 0, "y": 0}  # 기본값
        
        print(f"[MAS] 전체 처리 완료: {total_process_time:.2f}초")
        
        # 최종 토큰 사용량 및 시간 출력
        total_tokens = plan_response.totalTokenCount + validation_response.totalTokenCount + script_response.totalTokenCount
        print(f"[MAS Final] 최종 결과 - 전체 시간: {total_process_time:.2f}초, 총 토큰: {total_tokens}개")
        sys.stdout.flush()
        
        # GameResponse 형식으로 반환
        return GameResponse(
            process_llm_model=script_response.process_llm_model,
            process_time=total_process_time,
            script=script_response.script,
            plan=final_plan,
            promptTokenCount=plan_response.promptTokenCount + validation_response.promptTokenCount + script_response.promptTokenCount,
            candidatesTokenCount=plan_response.candidatesTokenCount + validation_response.candidatesTokenCount + script_response.candidatesTokenCount,
            totalTokenCount=total_tokens,
        )
    
    async def _execute_script(self, script: str, map_index: int):
        """EpisodeService의 _execute_script 메서드 참고"""
        import httpx
        from common.config import TEST_SERVER_URLS
        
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

    async def get_available_models(self) -> Dict[str, List[str]]:
        '''사용가능한 LLM모델 조회'''
        result = {}
        try:
            response = requests.get(
                f"{self.base_url}/providers",
                headers=self.headers
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}
            
        providers = response.json()["providers"]
        for provider in providers:
            if provider.find("text") == -1:
                continue
            try:
                response = requests.get(
                    f"{self.base_url}/models/{provider}",
                    headers=self.headers
                )
                response.raise_for_status()
                models = response.json()["models"]
                result[provider] = models
                
            except:
                continue
        return result

        