# LLM 연동 계획 (간단한 구조)

## 구조 설계

### llm 폴더 (독립적인 LLM 도메인)
```
llm/
├── __init__.py
├── schema.py          # LLM 요청/응답 스키마
├── service.py         # LLM API 클라이언트 + 서비스 로직
└── controller.py      # LLM 테스트 엔드포인트
```

## 파일별 상세 계획

### llm/schema.py
```python
from pydantic import BaseModel
from typing import List, Optional

class LLMMessage(BaseModel):
    role: str  # "user", "assistant", "system"
    content: str

class LLMRequest(BaseModel):
    messages: List[LLMMessage]
    model_id: str = "gemini-2.0-flash-lite"
    provider: str = "gemini-text"

class UsageMetadata(BaseModel):
    promptTokenCount: int
    candidatesTokenCount: int
    totalTokenCount: int

class LLMResponse(BaseModel):
    response: str
    model_id: str
    provider: str
    usageMetadata: UsageMetadata

# 테스트용 간단한 스키마
class ChatRequest(BaseModel):
    message: str
    model_id: Optional[str] = "gemini-2.0-flash-lite"
    provider: Optional[str] = "gemini-text"
```

### llm/service.py
```python
import requests
import os
from typing import Dict, Any
from .schema import LLMRequest, LLMResponse, LLMMessage, ChatRequest

class LLMService:
    def __init__(self):
        self.base_url = "https://api.soonsoon.ai"
        self.api_key = os.getenv("SOONSOON_API_KEY")
        self.headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    async def generate_text(self, request: LLMRequest) -> LLMResponse:
        # API 호출 로직
        # 에러 처리
        # 응답 파싱
    
    async def simple_chat(self, chat_request: ChatRequest) -> LLMResponse:
        # 간단한 채팅 (ChatRequest -> LLMRequest 변환)
    
    async def health_check(self) -> Dict[str, Any]:
        # LLM API 상태 확인
```

### llm/controller.py
```python
from fastapi import APIRouter, HTTPException
from .service import LLMService
from .schema import ChatRequest, LLMRequest, LLMResponse

router = APIRouter(prefix="/llm", tags=["llm"])

@router.post("/chat", response_model=LLMResponse)
async def chat(request: ChatRequest):
    # 간단한 채팅 테스트

@router.post("/generate", response_model=LLMResponse) 
async def generate(request: LLMRequest):
    # 전체 LLM 요청 처리

@router.get("/health")
async def health_check():
    # LLM API 상태 확인
```

## 환경 변수 추가
```
# .env 파일에 추가
SOONSOON_API_KEY=your_api_key_here
```

## main.py 수정
```python
# main.py에 LLM 라우터 추가
from llm.controller import router as llm_router

app.include_router(llm_router)
```

## 주요 특징
1. **단순함**: 하나의 도메인 폴더에 모든 LLM 로직 집중
2. **독립성**: 다른 도메인과 분리된 독립적인 LLM 모듈
3. **확장 용이**: 필요시 쉽게 기능 추가 가능
4. **Spring 스타일 유지**: 기존 도메인 구조와 일관성 유지

## 구현 순서
1. llm 폴더 생성 및 __init__.py
2. llm/schema.py - 스키마 정의
3. llm/service.py - API 클라이언트 + 서비스
4. llm/controller.py - 엔드포인트
5. main.py에 라우터 추가
6. .env에 API 키 추가

## 테스트 시나리오
- `/llm/chat` - 간단한 메시지 전송
- `/llm/generate` - 복잡한 대화 처리  
- `/llm/health` - API 상태 확인