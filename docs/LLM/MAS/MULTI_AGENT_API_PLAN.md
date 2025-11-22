# Multi Agent System API 설계 문서

## 개요
기존의 통합된 Script 생성 구조를 Multi Agent System으로 개선하여 3단계로 분리:
1. Plan 생성
2. Plan 검증
3. Script 생성

## Schema 정의

### PlanRequest
1번 API에서 사용하는 요청 스키마
```json
{
  "prompts": "string",
  "map_index": "int",
  "target_llm_provider": "string (optional)",
  "target_llm_model": "string (optional)"
}
```

### PlanValRequest
2번 API에서 사용하는 요청 스키마
```json
{
  "plan": "string",
  "map_index": "int",
  "target_llm_provider": "string (optional)",
  "target_llm_model": "string (optional)"
}
```

### ScriptGenerationRequest
3번 API에서 사용하는 요청 스키마
```json
{
  "plan": "string",
  "map_index": "int",
  "target_llm_provider": "string (optional)",
  "target_llm_model": "string (optional)"
}
```

## API 명세

### 1. Plan 생성 API
**Endpoint**: `POST /llm/plan`

**Request**: `PlanRequest`
```json
{
  "prompts": "string",
  "map_index": "int",
  "target_llm_provider": "string (optional)",
  "target_llm_model": "string (optional)"
}
```

**Response**: `PlanResponse`
```json
{
  "plan": "string",
  "process_llm_model": "string",
  "process_time": "float",
  "promptTokenCount": "int",
  "candidatesTokenCount": "int", 
  "totalTokenCount": "int"
}
```

**기능**: PlanRequest를 받아 실행 계획(plan)만 생성
**구현**: `LLMService.generate_plan()`

### 2. Plan 검증 API
**Endpoint**: `POST /llm/val-plan`

**Request**: `PlanValRequest`
```json
{
  "plan": "string",
  "map_index": "int",
  "target_llm_provider": "string (optional)",
  "target_llm_model": "string (optional)"
}
```

**Response**: `PlanValResponse`
```json
{
  "validation": "boolean",
  "alternative_plan": "string (optional)",
  "process_llm_model": "string",
  "process_time": "float",
  "promptTokenCount": "int",
  "candidatesTokenCount": "int",
  "totalTokenCount": "int"
}
```

**기능**: 생성된 plan이 적절한지 검토하고 대안 제시
**구현**: `LLMService.validate_plan()`

### 3. Script 생성 API
**Endpoint**: `POST /llm/script`

**Request**: `ScriptGenerationRequest`
```json
{
  "plan": "string",
  "map_index": "int",
  "target_llm_provider": "string (optional)",
  "target_llm_model": "string (optional)"
}
```

**Response**: `ScriptResponse` (TODO: 스키마 추가 필요)
```json
{
  "script": "string",
  "process_llm_model": "string",
  "process_time": "float",
  "promptTokenCount": "int",
  "candidatesTokenCount": "int",
  "totalTokenCount": "int"
}
```

**기능**: 검증된 plan을 바탕으로 실제 명령어 문자열(script) 생성 (RUDL 형태의 연속된 문자열)
**구현**: `LLMService.generate_script()`

## 구현 방식

### Controller 구조
- Controller는 단순히 Service 메서드 호출만 담당
- 비즈니스 로직은 모두 `LLMService`에 구현
- 기존 `generate_game_script` 메서드를 참고하여 구현

### Service 메서드
1. `LLMService.generate_plan(request: PlanRequest)` - SAM API 호출하여 계획 생성
2. `LLMService.validate_plan(request: PlanValRequest)` - SAM API 호출하여 계획 검증
3. `LLMService.generate_script(request: ScriptGenerationRequest)` - SAM API 호출하여 스크립트 생성

## 공통 사항

### 입력
- 1번 API: `PlanRequest` (prompts + map_index)
- 2번 API: `PlanValRequest` (plan + map_index)
- 3번 API: `ScriptGenerationRequest` (plan + map_index)

### 출력
- 모든 API는 SAM API 호출 정보 포함:
  - `process_llm_model`: 사용된 모델명
  - `process_time`: 실행 시간
  - `promptTokenCount`: 프롬프트 토큰 수
  - `candidatesTokenCount`: 생성된 토큰 수  
  - `totalTokenCount`: 총 토큰 수

### SAM API 호출
- 모든 Service 메서드는 `llm_service.generate_text()` 호출을 통해 텍스트 생성
- 기존 `generate_game_script` 방식과 동일한 SAM API 연동

### 프롬프트 구성
<!-- TODO: 팀원이 각 API별 system prompt 작성 중 -->
- 기존 `generate_game_script`의 프롬프트 구성 방식 활용:
  - `get_system_prompt()` - 각 API별로 다른 시스템 프롬프트:
    - Plan 생성: "계획생성"
    - Plan 검증: "계획검토" 
    - Script 생성: "스크립트생성"
  - `get_game_api_info()`
  - `get_game_state_info()`
  - 게임 상태 정보 추가
  - 사용자 요청 추가

### Multi Agent 워크플로우
1. **Plan Agent**: 사용자 요청 분석 → 실행 계획 수립
2. **Validation Agent**: 계획 검토 → 적절성 판단 및 대안 제시
3. **Script Agent**: 검증된 계획 → 구체적 명령어 생성

## 기대 효과
- 각 단계별 전문화된 처리
- 계획 수립과 실행의 분리
- 검증 단계를 통한 품질 향상
- 디버깅 및 개선 용이성