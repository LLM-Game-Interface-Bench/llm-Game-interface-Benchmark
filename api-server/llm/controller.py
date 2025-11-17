from fastapi import APIRouter, HTTPException
from .service import LLMService
from .schema import ChatRequest, LLMRequest, LLMResponse, PlanRequest, PlanResponse, PlanValRequest, PlanValResponse, ScriptRequest, ScriptResponse
from .prompts import get_system_prompt, get_game_api_info, get_game_state_info
from common.schemas.game_request import GameRequest
from common.schemas.game_response import GameResponse
from common.services.game_state_service import GameStateService

router = APIRouter(prefix="/llm", tags=["llm"])

# 전역 LLMService 인스턴스 (한 번만 생성)
llm_service = LLMService()


@router.post("/chat", response_model=LLMResponse)
async def chat(request: ChatRequest):
    """간단한 채팅 테스트"""
    try:
        return await llm_service.simple_chat(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate", response_model=LLMResponse)
async def generate(request: LLMRequest):
    """전체 LLM 요청 처리"""
    try:
        return await llm_service.generate_text(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """LLM API 상태 확인"""
    # llm_service = LLMService()
    return await llm_service.health_check()

@router.post("/game-script", response_model=GameResponse)
async def generate_game_script(request: GameRequest):
    """게임 스크립트 생성"""
    import time
    import json

    try:
        # 게임 요청 검증
        GameStateService.validate_game_request(request)

        # LLM 서비스 호출
        # 이미 위에서 객체 생성 했음(전역으로)
        # llm_service = LLMService()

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
        # 일단 layer는 하나만 사용하므로 임의로 data[0]의 정보만 사용
            for row_idx,row in enumerate(request.game_state.map.data[0]):
                message_content += f"{row}\n"
                if(2 in row):
                    start_point=(row_idx,row.index(2))
                if(3 in row):
                    end_point=(row_idx, row.index(3))

        # # 사용 가능한 명령어 추가
        # message_content += (
        #     f"\nAvailable Commands: {', '.join(request.game_state.api)}\n"
        # )

        # 사용자 요청 추가
        message_content += f"\n## USER REQUEST\n{request.user_prompt}"

        from .schema import LLMMessage, LLMRequest

        llm_request = LLMRequest(
            messages=[LLMMessage(role="user", content=message_content)],
            model_id=request.target_llm_model or "gemini-2.0-flash-lite",
            provider=request.target_llm_provider or"gemini-text",
        )

        # LLM 호출 전 요청 데이터 로깅
        print("=== SAM API로 전송되는 데이터 ===")
        print(
            f"요청 데이터: {json.dumps(llm_request.model_dump(), indent=2, ensure_ascii=False)}"
        )
        print("=" * 50)

        start_time = time.time()
        llm_response = await llm_service.generate_text(llm_request)
        process_time = time.time() - start_time

        # 응답 처리 (게임 전용 로직 적용)
        # processed_response = llm_service._process_game_response(llm_response.response)

        # JSON에서 실제 script 필드만 추출
        try:
            # 마크다운 코드 블록 제거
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

        # 게임 응답 생성
        return GameResponse(
            process_llm_model=llm_response.model_id,
            process_time=process_time,
            script=final_script,
            plan = final_plan,
            promptTokenCount=llm_response.usageMetadata.promptTokenCount,
            candidatesTokenCount=llm_response.usageMetadata.candidatesTokenCount,
            totalTokenCount=llm_response.usageMetadata.totalTokenCount,
            player_pos=start_point,
            goal_pos=end_point
        )
    except Exception as e:
        print(str(e))
        raise HTTPException(status_code=500, detail=str(e))



        # MAS를 위한 API들


@router.post("/plan", response_model=PlanResponse)
async def generate_plan(request: PlanRequest):
    """Plan 생성 API"""
    try:
        return await llm_service.generate_plan(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/val-plan", response_model=PlanValResponse)
async def validate_plan(request: PlanValRequest):
    """Plan 검증 API"""
    try:
        return await llm_service.validate_plan(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/script", response_model=ScriptResponse)
async def generate_script(request: ScriptRequest):
    """Script 생성 API"""
    try:
        return await llm_service.generate_script(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mas-gen", response_model=GameResponse)
async def mas_generate(request: PlanRequest):
    """Multi Agent System 순차 실행 API"""
    try:
        return await llm_service.mas_generate(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))