from fastapi import APIRouter, HTTPException
from .service import LLMService
from .schema import (
    ChatRequest,
    LLMRequest,
    LLMResponse,
    PlanRequest,
    PlanResponse,
    PlanValRequest,
    PlanValResponse,
    ScriptRequest,
    ScriptResponse,
)
from .prompts import get_system_prompt, get_game_api_info, get_game_state_info
from .map_converter import MapConverter, format_map_for_llm
from common.schemas.game_request import GameRequest, MasModelSpecificRequest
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


@router.get("/available-models", response_model=dict[str, list[str]])
async def get_models():
    """LLM 모델 목록 조회"""
    return await llm_service.get_available_models()


@router.post("/game-script", response_model=GameResponse)
async def generate_game_script(request: MasModelSpecificRequest):
    """게임 스크립트 생성 (MAS 사용)"""
    try:
        # 게임 요청 검증
        GameStateService.validate_game_request(request)

        # GameRequest에 game_state가 있으므로 직접 사용
        # MAS 실행 (plan → validate 루프 → script)
        return await llm_service.mas_generate(request)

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



# 현재 /llm/game-script와 기능적으로 동일하나 api 호출 편의성을 위해 분리
# (기존에도 같은 기능을 헀었음. 다만 호출 방식이 GameRequest였음 - 오류 발생)

@router.post("/mas-gen", response_model=GameResponse)
async def mas_generate(request: MasModelSpecificRequest):
    """게임 스크립트 생성 (MAS 사용)"""
    try:
        # 게임 요청 검증
        GameStateService.validate_game_request(request)

        # GameRequest에 game_state가 있으므로 직접 사용
        # MAS 실행 (plan → validate 루프 → script)
        return await llm_service.mas_generate(request)

    except Exception as e:
        print(str(e))
        raise HTTPException(status_code=500, detail=str(e))
