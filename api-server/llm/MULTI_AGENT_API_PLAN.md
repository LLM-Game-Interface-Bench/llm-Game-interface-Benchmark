# Multi Agent System API 설계 문서

## 개요
기존의 통합된 Script 생성 구조를 Multi Agent System으로 개선하여 3단계로 분리:
1. Plan 생성
2. Plan 검증
3. Script 생성

## API 명세

### 1. Plan 생성 API
**Endpoint**: `POST /llm/plan`

**Request**: `GameRequest`
```json
{
  "user_prompt": "string",
  "game_state": { ... },
  "target_llm_model": "string",
  "target_llm_provider": "string"
}
```

**Response**: 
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

**기능**: GameRequest를 받아 실행 계획(plan)만 생성

### 2. Plan 검증 API
**Endpoint**: `POST /llm/val-plan`

**Request**: `GameRequest` (plan 포함)
```json
{
  "user_prompt": "string",
  "game_state": { ... },
  "plan": "string",
  "target_llm_model": "string",
  "target_llm_provider": "string"
}
```

**Response**:
```json
{
  "validation": "boolean",
  "alternative": "string",
  "process_llm_model": "string",
  "process_time": "float",
  "promptTokenCount": "int",
  "candidatesTokenCount": "int",
  "totalTokenCount": "int"
}
```

**기능**: 생성된 plan이 적절한지 검토하고 대안 제시

### 3. Script 생성 API
**Endpoint**: `POST /llm/script`

**Request**: `GameRequest` (plan 포함)
```json
{
  "user_prompt": "string", 
  "game_state": { ... },
  "plan": "string",
  "target_llm_model": "string",
  "target_llm_provider": "string"
}
```

**Response**:
```json
{
  "script": ["string"],
  "process_llm_model": "string",
  "process_time": "float",
  "promptTokenCount": "int",
  "candidatesTokenCount": "int",
  "totalTokenCount": "int"
}
```

**기능**: 검증된 plan을 바탕으로 실제 명령어 배열(script) 생성

## 공통 사항

### 입력
- 모든 API는 `GameRequest`를 기본 입력으로 받음
- 2, 3번 API는 추가로 `plan` 필드 필요

### 출력
- 모든 API는 SAM API 호출 정보 포함:
  - `process_llm_model`: 사용된 모델명
  - `process_time`: 실행 시간
  - `promptTokenCount`: 프롬프트 토큰 수
  - `candidatesTokenCount`: 생성된 토큰 수  
  - `totalTokenCount`: 총 토큰 수

### Multi Agent 워크플로우
1. **Plan Agent**: 사용자 요청 분석 → 실행 계획 수립
2. **Validation Agent**: 계획 검토 → 적절성 판단 및 대안 제시
3. **Script Agent**: 검증된 계획 → 구체적 명령어 생성

## 기대 효과
- 각 단계별 전문화된 처리
- 계획 수립과 실행의 분리
- 검증 단계를 통한 품질 향상
- 디버깅 및 개선 용이성