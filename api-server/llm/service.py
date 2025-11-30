import requests
import os
import httpx
import json
from typing import Dict, List, Any
from .schema import LLMRequest, LLMResponse, LLMMessage, ChatRequest, PlanRequest, PlanResponse, PlanValRequest, PlanValResponse, ScriptRequest, ScriptResponse
from .prompts import get_system_prompt, get_game_api_info, get_game_state_info
from .mas_prompts import   get_prompt_for_plan,get_prompt_for_script,get_prompt_for_validate
from .map_converter import MapConverter, format_map_for_llm
import urllib3
from common.config import TEST_SERVER_URLS
from common.schemas.game_request import GameRequest, GameState, MapData, MasModelSpecificRequest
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
        """Plan 생성 API"""
        import time
        import json
        from common.services.game_state_service import GameStateService
        from common.schemas.game_request import GameRequest
        
        game_state = await self._get_game_state(plan_request.map_index)
        game_request = GameRequest(
            user_prompt=plan_request.prompts,
            game_state=game_state,
            target_llm_model=plan_request.target_llm_model,
            target_llm_provider=plan_request.target_llm_provider
        )
        GameStateService.validate_game_request(game_request)
        
        message_content = get_prompt_for_plan() + "\n\n"
        message_content += get_game_api_info() + "\n\n"
        message_content += get_game_state_info() + "\n\n"
        message_content += f"## CURRENT GAME STATE\n"
        message_content += format_map_for_llm(game_request.game_state, True)
        message_content += f"\n## USER REQUEST\n{game_request.user_prompt}"
        
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=game_request.target_llm_model or "gemini-2.0-flash-lite",
            provider=game_request.target_llm_provider or "gemini-text",
        )
        
        start_time = time.time()
        llm_response = await self.generate_text(llm_request)
        process_time = time.time() - start_time
        
        try:
            response_text = llm_response.response
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                response_text = response_text[start:end].strip()
            response_data = json.loads(response_text)
            final_plan = response_data.get("plan", llm_response.response)
        except:
            final_plan = llm_response.response
        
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
        """Plan 검증 API"""
        import time
        import json
        from common.services.game_state_service import GameStateService
        from common.schemas.game_request import GameRequest
        
        game_state = await self._get_game_state(plan_val_request.map_index)
        game_request = GameRequest(
            user_prompt=f"Plan to validate: {plan_val_request.plan}",
            game_state=game_state,
            target_llm_model=plan_val_request.target_llm_model,
            target_llm_provider=plan_val_request.target_llm_provider
        )
        GameStateService.validate_game_request(game_request)
        
        message_content = get_prompt_for_validate() + "\n\n"
        message_content += f"## CURRENT GAME STATE\n"
        message_content += format_map_for_llm(game_request.game_state, True)
        message_content += f"\n## PLAN TO VALIDATE\n{plan_val_request.plan}"
        
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=game_request.target_llm_model or "gemini-2.0-flash-lite",
            provider=game_request.target_llm_provider or "gemini-text",
        )
        
        start_time = time.time()
        llm_response = await self.generate_text(llm_request)
        process_time = time.time() - start_time
        
        try:
            response_text = llm_response.response
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                response_text = response_text[start:end].strip()
            response_data = json.loads(response_text)
            validation = response_data.get("validation", False)
            alternative_plan = response_data.get("alternative_plan", None)
        except:
            validation = False
            alternative_plan = None
        
        print(f"[Plan Validation] 완료 - 검증: {validation}, 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
        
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
        """Script 생성 API"""
        import time
        import json
        from common.services.game_state_service import GameStateService
        from common.schemas.game_request import GameRequest
        
        game_state = await self._get_game_state(script_request.map_index)
        game_request = GameRequest(
            user_prompt=f"Execute this plan: {script_request.plan}",
            game_state=game_state,
            target_llm_model=script_request.target_llm_model,
            target_llm_provider=script_request.target_llm_provider
        )
        GameStateService.validate_game_request(game_request)
        
        message_content = get_prompt_for_script() + "\n\n"
        message_content += f"## CURRENT GAME STATE\n"
        message_content += format_map_for_llm(game_request.game_state, True)
        message_content += f"\n## PLAN TO EXECUTE\n{script_request.plan}"
        
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=game_request.target_llm_model or "gemini-2.0-flash-lite",
            provider=game_request.target_llm_provider or "gemini-text",
        )
        
        start_time = time.time()
        llm_response = await self.generate_text(llm_request)
        process_time = time.time() - start_time
        
        try:
            response_text = llm_response.response
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                response_text = response_text[start:end].strip()
            response_data = json.loads(response_text)
            final_script = response_data.get("script")
        except:
            final_script = "스크립트 생성 실패"
        
        print(f"[Script Generation] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
        
        return ScriptResponse(
            script=final_script,
            process_llm_model=llm_response.model_id,
            process_time=process_time,
            promptTokenCount=llm_response.usageMetadata.promptTokenCount,
            candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
            totalTokenCount=llm_response.usageMetadata.totalTokenCount,
        )
    
    async def mas_generate(self, game_request: MasModelSpecificRequest) -> GameResponse:
        """Multi Agent System - MasModelSpecificRequest를 받아서 각 단계별로 다른 모델 사용"""
        import time
        from typing import TypedDict, List
        from langgraph.graph import StateGraph, END
        
        # State 정의
        class AgentState(TypedDict):
            game_request: MasModelSpecificRequest
            current_plan: str
            validation_success: bool
            iteration: int
            max_iterations: int
            script_response: ScriptResponse
            total_prompt_tokens: int
            total_candidates_tokens: int
            total_tokens: int
            total_fail_count: int
        
        # 노드 함수들 - game_state를 직접 사용
        async def plan_node(state: AgentState) -> AgentState:
            print("\n[LangGraph] Plan 생성 노드 실행...")
            import time
            import json
            
            message_content = get_prompt_for_plan() + "\n\n"
            message_content += get_game_api_info() + "\n\n"
            message_content += get_game_state_info() + "\n\n"
            message_content += f"## CURRENT GAME STATE\n"
            message_content += format_map_for_llm(state["game_request"].game_state, True)
            message_content += f"\n## USER REQUEST\n{state['game_request'].user_prompt}"
            
            # DEBUG: Plan 입력 로깅
            print(f"\n[DEBUG] Plan Agent 입력:")
            print(f"Model: {state['game_request'].plan_model or 'gemini-2.0-flash-lite'}")
            print(f"Provider: {state['game_request'].plan_provider or 'gemini-text'}")
            print(f"User Prompt: {state['game_request'].user_prompt[:100]}...")
            print(f"Message Length: {len(message_content)} characters")
            
            # DEBUG: Plan 전체 프롬프트 로깅
            print(f"\n[DEBUG] Plan Agent 전체 프롬프트:")
            print("=" * 100)
            print(message_content)
            print("=" * 100)
            
            llm_request = LLMRequest(
                messages=[LLMMessage(role="user", content=message_content)],
                model_id=state["game_request"].plan_model or "gemini-2.0-flash-lite",
                provider=state["game_request"].plan_provider or "gemini-text",
            )
            
            start_time = time.time()
            llm_response = await self.generate_text(llm_request)
            process_time = time.time() - start_time
            
            try:
                response_text = llm_response.response
                if '```json' in response_text:
                    start = response_text.find('```json') + 7
                    end = response_text.find('```', start)
                    response_text = response_text[start:end].strip()
                response_data = json.loads(response_text)
                final_plan = response_data.get("plan", llm_response.response)
            except:
                final_plan = llm_response.response
            
            # DEBUG: Plan 출력 로깅
            print(f"\n[DEBUG] Plan Agent 출력:")
            print(f"Generated Plan: {final_plan}")
            print(f"Process Time: {process_time:.2f}초")
            print(f"Tokens: {llm_response.usageMetadata.totalTokenCount}개")
            
            # DEBUG: Plan LLM 원본 응답 로깅
            print(f"\n[DEBUG] Plan Agent LLM 원본 응답:")
            print("=" * 100)
            print(llm_response.response)
            print("=" * 100)
            
            print(f"[Plan Generation] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
            
            state["current_plan"] = final_plan
            state["total_prompt_tokens"] = llm_response.usageMetadata.promptTokenCount
            state["total_candidates_tokens"] = llm_response.usageMetadata.candidatesTokenCount
            state["total_tokens"] = llm_response.usageMetadata.totalTokenCount
            state["iteration"] = 0
            state["validation_success"] = False
            state["total_fail_count"] = 0
            return state
        
        async def validate_node(state: AgentState) -> AgentState:
            print(f"\n[LangGraph] Validation 노드 실행 ({state['iteration'] + 1}/{state['max_iterations']})...")
            print(f"[LangGraph] 검증할 Plan: {state['current_plan']}")
            import time
            import json
            
            message_content = get_prompt_for_validate() + "\n\n"
            message_content += f"## CURRENT GAME STATE\n"
            message_content += format_map_for_llm(state["game_request"].game_state, True)
            message_content += f"\n## PLAN TO VALIDATE\n{state['current_plan']}"
            
            # DEBUG: Validation 입력 로깅
            print(f"\n[DEBUG] Validation Agent 입력:")
            print(f"Model: {state['game_request'].validation_model or 'gemini-2.0-flash-lite'}")
            print(f"Provider: {state['game_request'].validation_provider or 'gemini-text'}")
            print(f"Plan to Validate: {state['current_plan']}")
            print(f"Iteration: {state['iteration'] + 1}/{state['max_iterations']}")
            
            # DEBUG: Validation 전체 프롬프트 로깅
            print(f"\n[DEBUG] Validation Agent 전체 프롬프트:")
            print("=" * 100)
            print(message_content)
            print("=" * 100)
            
            llm_request = LLMRequest(
                messages=[LLMMessage(role="user", content=message_content)],
                model_id=state["game_request"].validation_model or "gemini-2.0-flash-lite",
                provider=state["game_request"].validation_provider or "gemini-text",
            )
            
            start_time = time.time()
            llm_response = await self.generate_text(llm_request)
            process_time = time.time() - start_time
            
            try:
                response_text = llm_response.response
                if '```json' in response_text:
                    start = response_text.find('```json') + 7
                    end = response_text.find('```', start)
                    response_text = response_text[start:end].strip()
                response_data = json.loads(response_text)
                validation = response_data.get("validation", False)
                alternative_plan = response_data.get("alternative_plan", None)
            except Exception as e:
                print(f"[LangGraph] Validation JSON 파싱 오류: {str(e)}")
                response_data = None
                validation = False
                alternative_plan = None
            
            # DEBUG: Validation 출력 로깅
            print(f"\n[DEBUG] Validation Agent 출력:")
            print(f"Validation Result: {validation}")
            print(f"Alternative Plan: {alternative_plan if alternative_plan else 'None'}")
            print(f"Process Time: {process_time:.2f}초")
            print(f"Tokens: {llm_response.usageMetadata.totalTokenCount}개")
            
            # DEBUG: Validation LLM 원본 응답 로깅
            print(f"\n[DEBUG] Validation Agent LLM 원본 응답:")
            print("=" * 100)
            print(llm_response.response)
            print("=" * 100)
            
            print(f"[Plan Validation] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
            
            state["total_prompt_tokens"] += llm_response.usageMetadata.promptTokenCount
            state["total_candidates_tokens"] += llm_response.usageMetadata.candidatesTokenCount
            state["total_tokens"] += llm_response.usageMetadata.totalTokenCount
            state["iteration"] += 1
            
            if validation:
                reason = response_data.get('reason', '이유 없음')
                print(f"[LangGraph] Validation 성공! - 이유: {reason}")
                state["validation_success"] = True
            else:
                reason = response_data.get('reason', '이유 없음') if response_data else 'JSON 파싱 실패'
                print(f"[LangGraph] Validation 실패 - 이유: {reason}")
                state["total_fail_count"] += 1
                if alternative_plan:
                    state["current_plan"] = alternative_plan
                    print(f"[LangGraph] 대안 Plan으로 교체")
                else:
                    print(f"[LangGraph] 대안 Plan 없음")
            
            return state
        
        def should_continue_validation(state: AgentState) -> str:
            if state["validation_success"]:
                return "script"
            elif state["iteration"] >= state["max_iterations"]:
                print(f"[LangGraph] 최대 시도 횟수 도달")
                return "script"
            else:
                return "validate"
        
        async def script_node(state: AgentState) -> AgentState:
            print("\n[LangGraph] Script 생성 노드 실행...")
            import time
            import json
            
            message_content = get_prompt_for_script() + "\n\n"
            message_content += f"## CURRENT GAME STATE\n"
            message_content += format_map_for_llm(state["game_request"].game_state, True)
            message_content += f"\n## PLAN TO EXECUTE\n{state['current_plan']}"
            
            # DEBUG: Script 입력 로깅
            print(f"\n[DEBUG] Script Agent 입력:")
            print(f"Model: {state['game_request'].script_model or 'gemini-2.0-flash-lite'}")
            print(f"Provider: {state['game_request'].script_provider or 'gemini-text'}")
            print(f"Plan to Execute: {state['current_plan']}")
            
            # DEBUG: Script 전체 프롬프트 로깅
            print(f"\n[DEBUG] Script Agent 전체 프롬프트:")
            print("=" * 100)
            print(message_content)
            print("=" * 100)
            
            llm_request = LLMRequest(
                messages=[LLMMessage(role="user", content=message_content)],
                model_id=state["game_request"].script_model or "gemini-2.0-flash-lite",
                provider=state["game_request"].script_provider or "gemini-text",
            )
            
            start_time = time.time()
            llm_response = await self.generate_text(llm_request)
            process_time = time.time() - start_time
            
            try:
                response_text = llm_response.response
                if '```json' in response_text:
                    start = response_text.find('```json') + 7
                    end = response_text.find('```', start)
                    response_text = response_text[start:end].strip()
                response_data = json.loads(response_text)
                final_script = response_data.get("script")
            except:
                final_script = "스크립트 생성 실패"
            
            # DEBUG: Script 출력 로깅
            print(f"\n[DEBUG] Script Agent 출력:")
            print(f"Generated Script: {final_script}")
            print(f"Process Time: {process_time:.2f}초")
            print(f"Tokens: {llm_response.usageMetadata.totalTokenCount}개")
            
            # DEBUG: Script LLM 원본 응답 로깅
            print(f"\n[DEBUG] Script Agent LLM 원본 응답:")
            print("=" * 100)
            print(llm_response.response)
            print("=" * 100)
            
            print(f"[Script Generation] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
            
            state["script_response"] = ScriptResponse(
                script=final_script,
                process_llm_model=llm_response.model_id,
                process_time=process_time,
                promptTokenCount=llm_response.usageMetadata.promptTokenCount,
                candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
                totalTokenCount=llm_response.usageMetadata.totalTokenCount
            )
            
            state["total_prompt_tokens"] += llm_response.usageMetadata.promptTokenCount
            state["total_candidates_tokens"] += llm_response.usageMetadata.candidatesTokenCount
            state["total_tokens"] += llm_response.usageMetadata.totalTokenCount
            
            return state
        
        # 그래프 구성
        workflow = StateGraph(AgentState)
        
        workflow.add_node("plan", plan_node)
        workflow.add_node("validate", validate_node)
        workflow.add_node("script", script_node)
        
        workflow.set_entry_point("plan")
        workflow.add_edge("plan", "validate")
        workflow.add_conditional_edges(
            "validate",
            should_continue_validation,
            {
                "validate": "validate",
                "script": "script"
            }
        )
        workflow.add_edge("script", END)
        
        app = workflow.compile()
        
        # 실행
        start_time = time.time()
        initial_state = {
            "game_request": game_request,
            "max_iterations": 3
        }
        
        print("\n[LangGraph] 워크플로우 시작...")
        final_state = await app.ainvoke(initial_state)
        
        total_process_time = time.time() - start_time
        
        print(f"\n[LangGraph] 완료 - 시간: {total_process_time:.2f}초, 토큰: {final_state['total_tokens']}개")
        
        # player_pos와 goal_pos 추출
        player_pos = None
        goal_pos = None
        for row_idx, row in enumerate(game_request.game_state.map.data[0]):
            if 2 in row:
                player_pos = (row_idx, row.index(2))
            if 3 in row:
                goal_pos = (row_idx, row.index(3))
        
        print(f"\n[LangGraph] 최종 결과 - 검증 실패 횟수: {final_state['total_fail_count']}개")
        
        return GameResponse(
            process_llm_model=final_state["script_response"].process_llm_model,
            process_time=total_process_time,
            script=final_state["script_response"].script,
            plan=final_state["current_plan"],
            promptTokenCount=final_state["total_prompt_tokens"],
            candidatesTokenCount=final_state["total_candidates_tokens"],
            totalTokenCount=final_state["total_tokens"],
            player_pos=player_pos,
            goal_pos=goal_pos,
            fail_count=final_state["total_fail_count"]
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

    async def generate_game_script(self, request: GameRequest) -> GameResponse:
        """게임 스크립트 생성 (기존 방식)"""
        import time
        import json
        from common.services.game_state_service import GameStateService
        
        print("\n[SINGLE AGENT] 시작...")
        
        # 게임 요청 검증
        GameStateService.validate_game_request(request)
        
        # DEBUG: Single Agent 입력 로깅
        print(f"\n[DEBUG] Single Agent 입력:")
        print(f"Model: {request.target_llm_model or 'gemini-2.0-flash-lite'}")
        print(f"Provider: {request.target_llm_provider or 'gemini-text'}")
        print(f"User Prompt: {request.user_prompt[:100]}...")
        
        # 체계적인 프롬프트 구성
        message_content = get_system_prompt() + "\n\n"
        message_content += get_game_api_info() + "\n\n"
        message_content += get_game_state_info() + "\n\n"
        
        # 현재 게임 상태 정보 추가
        message_content += f"""## CURRENT GAME STATE

Map Information:
- Width: {request.game_state.map.width}
- Height: {request.game_state.map.height}
- Layers: {request.game_state.map.layers}

Map Encoding:
"""
        
        for key, value in request.game_state.map.encoding.items():
            message_content += f"- {key}: {value}\n"
        
        # 맵 데이터 추가
        for layer_idx, layer in enumerate(request.game_state.map.data):
            message_content += f"\nMap Data (Layer {layer_idx}):\n"
            for row in layer:
                message_content += f"{row}\n"
        
        # 사용자 요청 추가
        message_content += f"\n## USER REQUEST\n{request.user_prompt}"
        
        print(f"Message Length: {len(message_content)} characters")
        
        # DEBUG: Single Agent 전체 프롬프트 로깅
        print(f"\n[DEBUG] Single Agent 전체 프롬프트:")
        print("=" * 100)
        print(message_content)
        print("=" * 100)
        
        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=request.target_llm_model or "gemini-2.0-flash-lite",
            provider=request.target_llm_provider or "gemini-text",
        )
        
        start_time = time.time()
        llm_response = await self.generate_text(llm_request)
        process_time = time.time() - start_time
        
        # JSON에서 실제 script 필드만 추출
        try:
            response_text = llm_response.response
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                response_text = response_text[start:end].strip()
            
            response_data = json.loads(response_text)
            final_script = response_data.get("moves", llm_response.response)
            final_plan = response_data.get("plan", llm_response.response)
        except:
            final_script = llm_response.response
            final_plan = ""
        
        # DEBUG: Single Agent 출력 로깅
        print(f"\n[DEBUG] Single Agent 출력:")
        print(f"Generated Script: {final_script}")
        print(f"Generated Plan: {final_plan}")
        print(f"Process Time: {process_time:.2f}초")
        print(f"Tokens: {llm_response.usageMetadata.totalTokenCount}개")
        
        # DEBUG: Single Agent LLM 원본 응답 로깅
        print(f"\n[DEBUG] Single Agent LLM 원본 응답:")
        print("=" * 100)
        print(llm_response.response)
        print("=" * 100)
        
        # player_pos와 goal_pos 추출
        player_pos = None
        goal_pos = None
        for row_idx, row in enumerate(request.game_state.map.data[0]):
            if 2 in row:
                player_pos = (row.index(2), row_idx)  # (x, y) 순서
            if 3 in row:
                goal_pos = (row.index(3), row_idx)  # (x, y) 순서
        
        print(f"\n[SINGLE AGENT] 완료 - 시간: {process_time:.2f}초, 토큰: {llm_response.usageMetadata.totalTokenCount}개")
        
        return GameResponse(
            process_llm_model=llm_response.model_id,
            process_time=process_time,
            script=final_script,
            plan=final_plan,
            promptTokenCount=llm_response.usageMetadata.promptTokenCount,
            candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
            totalTokenCount=llm_response.usageMetadata.totalTokenCount,
            player_pos=player_pos,
            goal_pos=goal_pos,
        )
    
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

        