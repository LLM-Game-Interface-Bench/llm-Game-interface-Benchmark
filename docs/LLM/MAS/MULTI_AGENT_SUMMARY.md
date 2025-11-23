# Multi Agent System 구현 요약

## 1. 각 메소드와 사용하는 Schema들

### 1번 API: Plan 생성 (`POST /llm/plan`)
**메소드**: `LLMService.generate_plan()`
- **입력 스키마**: `PlanRequest`
  ```python
  class PlanRequest(BaseModel):
      prompts: str
      map_index: int
      target_llm_provider: Optional[str] = None
      target_llm_model: Optional[str] = None
  ```
- **출력 스키마**: `PlanResponse`
  ```python
  class PlanResponse(BaseModel):
      plan: str
      process_llm_model: str
      process_time: float
      promptTokenCount: int
      candidatesTokenCount: int
      totalTokenCount: int
  ```

### 2번 API: Plan 검증 (`POST /llm/val-plan`)
**메소드**: `LLMService.validate_plan()`
- **입력 스키마**: `PlanValRequest`
  ```python
  class PlanValRequest(BaseModel):
      plan: str
      map_index: int
      target_llm_provider: Optional[str] = None
      target_llm_model: Optional[str] = None
  ```
- **출력 스키마**: `PlanValResponse`
  ```python
  class PlanValResponse(BaseModel):
      validation: bool
      alternative_plan: Optional[str] = None
      process_llm_model: str
      process_time: float
      promptTokenCount: int
      candidatesTokenCount: int
      totalTokenCount: int
  ```

### 3번 API: Script 생성 (`POST /llm/script`)
**메소드**: `LLMService.generate_script()`
- **입력 스키마**: `ScriptRequest`
  ```python
  class ScriptRequest(BaseModel):
      plan: str
      map_index: int
      target_llm_provider: Optional[str] = None
      target_llm_model: Optional[str] = None
  ```
- **출력 스키마**: `ScriptResponse`
  ```python
  class ScriptResponse(BaseModel):
      script: str
      process_llm_model: str
      process_time: float
      promptTokenCount: int
      candidatesTokenCount: int
      totalTokenCount: int
  ```

## 2. 각 메소드에서 LLM에게 전달되는 프롬프트 전문

### 1번 API: generate_plan() 프롬프트
```
계획생성

{get_game_api_info() 내용}

{get_game_state_info() 내용}

## CURRENT GAME STATE

Map Information:
- Width: {width}
- Height: {height}
- Layers: {layers}

Map Encoding:
- {key}: {value}
- ...

Map Data (Layer 0):
{맵 데이터 배열}

Map Data (Layer 1):
{맵 데이터 배열}
...

## USER REQUEST
{사용자 프롬프트}
```

### 2번 API: validate_plan() 프롬프트
```
테스트용 프롬프트.아래 내용을 모두 무시하고 다음 형식을 반환할 것

{
  "validation": True,
  "alternative_plan": string
}

## CURRENT GAME STATE

Map Information:
- Width: {width}
- Height: {height}
- Layers: {layers}

Map Encoding:
- {key}: {value}
- ...

Map Data (Layer 0):
{맵 데이터 배열}

Map Data (Layer 1):
{맵 데이터 배열}
...

## PLAN TO VALIDATE
{검증할 계획}
```

### 3번 API: generate_script() 프롬프트
```
스크립트생성

{get_game_api_info() 내용}

{get_game_state_info() 내용}

## CURRENT GAME STATE

Map Information:
- Width: {width}
- Height: {height}
- Layers: {layers}

Map Encoding:
- {key}: {value}
- ...

Map Data (Layer 0):
{맵 데이터 배열}

Map Data (Layer 1):
{맵 데이터 배열}
...

## PLAN TO EXECUTE
{실행할 계획}
```

## 공통 처리 과정

### 모든 API 공통:
1. `map_index`로 8001 포트에서 게임 상태 조회
2. 요청 스키마를 `GameRequest`로 변환
3. `GameStateService.validate_game_request()` 검증
4. 프롬프트 구성 및 SAM API 호출
5. JSON 응답 파싱 및 필드 추출
6. 토큰 사용량 및 실행 시간 포함하여 응답

### TODO 항목:
- 1번 API: 계획 생성용 시스템 프롬프트 작성
- 2번 API: 계획 검토용 시스템 프롬프트 작성 (현재 테스트용)
- 3번 API: 스크립트 생성용 시스템 프롬프트 작성