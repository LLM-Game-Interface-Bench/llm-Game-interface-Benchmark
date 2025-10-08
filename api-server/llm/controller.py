from fastapi import APIRouter, HTTPException
from .service import LLMService
from .schema import ChatRequest, LLMRequest, LLMResponse, GameChatRequest

router = APIRouter(prefix="/llm", tags=["llm"])

@router.post("/chat", response_model=LLMResponse)
async def chat(request: ChatRequest):
    """간단한 채팅 테스트"""
    try:
        llm_service = LLMService()
        return await llm_service.simple_chat(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate", response_model=LLMResponse) 
async def generate(request: LLMRequest):
    """전체 LLM 요청 처리"""
    try:
        llm_service = LLMService()
        return await llm_service.generate_text(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/chat/game", response_model=LLMResponse)
async def game_chat_endpoint(request: GameChatRequest):
    """게임용 채팅 - Lua 스크립트 생성"""
    try:
        llm_service = LLMService()
        return await llm_service.game_chat(request.message, request.game_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """LLM API 상태 확인"""
    llm_service = LLMService()
    return await llm_service.health_check()