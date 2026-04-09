# Episode API 프롬프트/스크립트 분리 작업 보고서

## 작업 개요
Episode API의 워크플로우를 프롬프트 생성과 스크립트 생성으로 완전히 분리하여, 클라이언트가 중간에 프롬프트를 선택할 수 있도록 개선했습니다.

## 기존 워크플로우 (변경 전)
```
클라이언트 → [GameRequest] → 서버 → 프롬프트 생성 + 스크립트 생성 → 클라이언트
```
- 한 번의 요청으로 프롬프트 생성부터 스크립트 생성까지 일괄 처리
- 클라이언트가 중간 과정에 개입할 수 없음

## 새로운 워크플로우 (변경 후)
```
1단계: 클라이언트 → [EpisodeGenerateRequest] → 서버 → 프롬프트 10개 생성 → 클라이언트
2단계: 클라이언트 → [EpisodeGenerateScriptsRequest] → 서버 → 선택된 프롬프트들로 스크립트 생성 → 클라이언트
```
- 프롬프트 생성과 스크립트 생성을 별도 API로 분리
- 클라이언트가 생성된 프롬프트 중 원하는 것들을 선택 가능

## 수정된 파일 및 내용

### 1. `episode/schema.py`
#### 추가된 스키마
- **`EpisodeGenerateRequest`**: 프롬프트 생성 요청
  ```python
  class EpisodeGenerateRequest(BaseModel):
      target_llm_model: Optional[str] = None
  ```

- **`EpisodeGenerateScriptsRequest`**: 스크립트 생성 요청
  ```python
  class EpisodeGenerateScriptsRequest(BaseModel):
      prompts: List[str]
      target_llm_model: Optional[str] = None
  ```

#### 수정된 스키마
- **`EpisodeGenerateResponse`**: 불필요한 속성 제거
  ```python
  # 변경 전
  class EpisodeGenerateResponse(BaseModel):
      generated_prompts: List[str]
      game_context: str
      generation_time: float
  
  # 변경 후
  class EpisodeGenerateResponse(BaseModel):
      generated_prompts: List[str]
  ```

### 2. `episode/controller.py`
#### 수정된 엔드포인트
- **`generate_episode_prompts`**: 입력 타입 변경
  ```python
  # 변경 전
  async def generate_episode_prompts(request: GameRequest, ...)
  
  # 변경 후
  async def generate_episode_prompts(request: EpisodeGenerateRequest, ...)
  ```

- **`generate_episode_scripts`**: 입력 타입 변경
  ```python
  # 변경 전
  async def generate_episode_scripts(request: GameRequest, ...)
  
  # 변경 후
  async def generate_episode_scripts(request: EpisodeGenerateScriptsRequest, ...)
  ```

### 3. `episode/service.py`
#### 주요 변경사항
- **외부 API 연동**: 8001 포트에서 게임 상태 가져오기
  ```python
  async with httpx.AsyncClient() as client:
      response = await client.get(f"{TEST_SERVER_URL}/game_state")
      game_data = response.json()
  ```

- **프롬프트 생성 로직 분리**: `generate_prompts` 메서드 독립화
- **스크립트 생성 로직 간소화**: 받은 프롬프트 리스트만 처리
- **불필요한 코드 제거**: `game_context` 관련 로직 삭제

### 4. `common/config.py` (신규)
#### 설정 중앙화
- **규칙 프롬프트**: 서버 내부에서 관리
  ```python
  RULE_PROMPT = """You are a game AI assistant..."""
  ```

- **테스트 서버 URL**: Docker/로컬 환경 자동 감지
  ```python
  TEST_SERVER_URL = "http://test-server:42401" if os.getenv("DOCKER_ENV") else "http://localhost:8001"
  ```

### 5. `requirements.txt`
- **HTTP 클라이언트 추가**: `httpx==0.25.2`

## API 엔드포인트 변경사항

### 프롬프트 생성 API
```http
POST /episodes/generate
Content-Type: application/json

{
    "target_llm_model": "gemini-2.0-flash-lite"
}
```

**응답:**
```json
{
    "generated_prompts": [
        "Move to the goal",
        "Explore the upper area",
        "Find the exit",
        ...
    ]
}
```

### 스크립트 생성 API
```http
POST /episodes/generate-scripts
Content-Type: application/json

{
    "prompts": [
        "Move to the goal",
        "Explore the upper area"
    ],
    "target_llm_model": "gemini-2.0-flash-lite"
}
```

**응답:**
```json
{
    "game_plans": [
        {
            "prompt": "Move to the goal",
            "script": "Game.Player:MoveRight()\nGame.Player:MoveDown()",
            "process_time": 1.234,
            "process_model_id": "gemini-2.0-flash-lite"
        }
    ],
    "total_generation_time": 2.456,
    "game_context": "Generated from provided prompts"
}
```

## 주요 개선사항

### 1. 유연성 증대
- 클라이언트가 생성된 프롬프트 중 원하는 것만 선택 가능
- 프롬프트 수정/편집 후 스크립트 생성 가능

### 2. 성능 최적화
- 필요한 프롬프트에 대해서만 스크립트 생성
- 불필요한 LLM 호출 감소

### 3. 사용자 경험 개선
- 프롬프트 미리보기 가능
- 단계별 진행으로 투명성 증대

### 4. 아키텍처 개선
- 마이크로서비스 간 통신 구현
- 설정 중앙화로 유지보수성 향상
- Docker 환경 자동 감지

## 기대 효과
- **개발 효율성**: 프롬프트 테스트와 스크립트 생성을 독립적으로 수행
- **사용자 만족도**: 더 세밀한 제어 가능
- **리소스 절약**: 선택적 스크립트 생성으로 LLM 비용 절감
- **확장성**: 각 단계별 독립적인 확장 가능