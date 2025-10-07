import requests
import os
from typing import Dict, Any
from .schema import LLMRequest, LLMResponse, LLMMessage, ChatRequest
from .prompts import get_system_prompt, get_game_api_info, get_game_state_info


class LLMService:
    def __init__(self):
        self.base_url = os.getenv("SOONSOON_API_ADDRESS")
        self.api_key = os.getenv("SOONSOON_API_KEY")
        self.headers = {"X-API-Key": self.api_key, "Content-Type": "application/json"}

    async def game_chat(self, message: str, game_state: dict = None) -> LLMResponse:

        # 기존 시스템 프롬프트 가져오기
        system_prompt = get_system_prompt()

        # 게임 API 정보 추가
        api_info = get_game_api_info()
        state_info = get_game_state_info()

        # 전체 프롬프트 구성
        full_system_prompt = f"{system_prompt}\n\n{api_info}\n\n{state_info}"

        # 사용자 메시지에 게임 상태 포함
        user_message = message
        if game_state:
            user_message = f"현재 게임 상태: {game_state}\n\n명령: {message}"

        # LLM 요청 생성
        llm_request = LLMRequest(
            messages=[
                LLMMessage(role="system", content=full_system_prompt),
                LLMMessage(role="user", content=user_message),
            ],
            model_id="gemini-2.0-flash-lite",
            provider="gemini-text",
        )

        return await self.generate_text(llm_request)

    async def generate_text(self, request: LLMRequest) -> LLMResponse:
        try:
            response = requests.post(
                f"{self.base_url}/generate/text",
                headers=self.headers,
                json=request.model_dump(),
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

    async def health_check(self) -> Dict[str, Any]:
        try:
            test_request = ChatRequest(message="안녕하세요")
            await self.simple_chat(test_request)
            return {"status": "healthy", "api_url": self.base_url}
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}
