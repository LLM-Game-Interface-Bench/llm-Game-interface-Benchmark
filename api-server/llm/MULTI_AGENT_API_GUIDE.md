# Multi Agent System API 사용 가이드

## 개요
Multi Agent System을 통해 게임 스크립트 생성을 3단계로 분리하여 처리합니다:
1. **Plan 생성** → 2. **Plan 검증** → 3. **Script 생성** → 4. **Script 실행**

## API 목록

### 1. Plan 생성 API
**Endpoint**: `POST /llm/plan`

사용자 요청을 분석하여 실행 계획을 생성합니다.

#### 요청 (PlanRequest)
```json
{
  "prompts": "오른쪽으로 이동해줘",
  "map_index": 1,
  "target_llm_provider": "gemini-text",
  "target_llm_model": "gemini-2.0-flash-lite"
}
```

#### 응답 (PlanResponse)
```json
{
  "plan": "오른쪽으로 3칸 이동 후 위로 2칸 이동하여 목표 지점에 도달",
  "process_llm_model": "gemini-2.0-flash-lite",
  "process_time": 2.34,
  "promptTokenCount": 850,
  "candidatesTokenCount": 120,
  "totalTokenCount": 970
}
```

#### 사용 예시
```bash
curl -X POST "http://localhost:8000/llm/plan" \
  -H "Content-Type: application/json" \
  -d '{
    "prompts": "목표 지점까지 최단 경로로 이동해줘",
    "map_index": 1,
    "target_llm_model": "gemini-2.0-flash-lite"
  }'
```

---

### 2. Plan 검증 API
**Endpoint**: `POST /llm/val-plan`

생성된 계획이 적절한지 검토하고 대안을 제시합니다.

#### 요청 (PlanValRequest)
```json
{
  "plan": "오른쪽으로 3칸 이동 후 위로 2칸 이동하여 목표 지점에 도달",
  "map_index": 1,
  "target_llm_provider": "gemini-text",
  "target_llm_model": "gemini-2.0-flash-lite"
}
```

#### 응답 (PlanValResponse)
```json
{
  "validation": true,
  "alternative_plan": null,
  "process_llm_model": "gemini-2.0-flash-lite",
  "process_time": 1.87,
  "promptTokenCount": 720,
  "candidatesTokenCount": 95,
  "totalTokenCount": 815
}
```

#### 사용 예시
```bash
curl -X POST "http://localhost:8000/llm/val-plan" \
  -H "Content-Type: application/json" \
  -d '{
    "plan": "오른쪽으로 5칸 이동 후 위로 3칸 이동",
    "map_index": 1,
    "target_llm_model": "gemini-2.0-flash-lite"
  }'
```

---

### 3. Script 생성 API
**Endpoint**: `POST /llm/script`

검증된 계획을 바탕으로 실제 실행 가능한 스크립트를 생성합니다.

#### 요청 (ScriptRequest)
```json
{
  "plan": "오른쪽으로 3칸 이동 후 위로 2칸 이동하여 목표 지점에 도달",
  "map_index": 1,
  "target_llm_provider": "gemini-text",
  "target_llm_model": "gemini-2.0-flash-lite"
}
```

#### 응답 (ScriptResponse)
```json
{
  "script": "RRRUUU",
  "process_llm_model": "gemini-2.0-flash-lite",
  "process_time": 2.12,
  "promptTokenCount": 680,
  "candidatesTokenCount": 85,
  "totalTokenCount": 765
}
```

#### 사용 예시
```bash
curl -X POST "http://localhost:8000/llm/script" \
  -H "Content-Type: application/json" \
  -d '{
    "plan": "오른쪽으로 3칸 이동 후 위로 2칸 이동",
    "map_index": 1,
    "target_llm_model": "gemini-2.0-flash-lite"
  }'
```

---

### 4. Multi Agent 통합 실행 API (권장)
**Endpoint**: `POST /llm/mas-gen`

1~3단계를 순차적으로 자동 실행하고 스크립트까지 실행하여 최종 결과를 반환합니다.

#### 요청 (PlanRequest)
```json
{
  "prompts": "오른쪽으로 이동해줘",
  "map_index": 1,
  "target_llm_provider": "gemini-text",
  "target_llm_model": "gemini-2.0-flash-lite"
}
```

#### 응답 (GameResponse)
```json
{
  "process_llm_model": "gemini-2.0-flash-lite",
  "process_time": 6.45,
  "script": "RRRUUU",
  "plan": "오른쪽으로 3칸 이동 후 위로 2칸 이동하여 목표 지점에 도달",
  "promptTokenCount": 2250,
  "candidatesTokenCount": 300,
  "totalTokenCount": 2550
}
```

#### 사용 예시
```bash
curl -X POST "http://localhost:8000/llm/mas-gen" \
  -H "Content-Type: application/json" \
  -d '{
    "prompts": "목표 지점까지 안전하게 이동해줘",
    "map_index": 1,
    "target_llm_model": "gemini-2.0-flash-lite"
  }'
```

#### 실행 로그 예시
```
[MAS] 1단계: Plan 생성 시작...
[Plan Generation] 완료 - 시간: 2.34초, 토큰: 970개
[MAS] Plan 생성 완료: 오른쪽으로 3칸 이동 후 위로 2칸 이동...

[MAS] 2단계: Plan 검증 시작...
[Plan Validation] 완료 - 시간: 1.87초, 토큰: 815개
[MAS] Plan 검증 완료: validation=True
[MAS] 원본 Plan 채택: 오른쪽으로 3칸 이동...

[MAS] 3단계: Script 생성 시작...
[Script Generation] 완료 - 시간: 2.12초, 토큰: 765개
[MAS] Script 생성 완료: RRRUUU...

[MAS] 4단계: 스크립트 실행 시작...
[MAS] 스크립트 실행 완료: {'x': 18, 'y': 7}
[MAS] 전체 처리 완료: 6.45초

[MAS Final] 최종 결과 - 전체 시간: 6.45초, 총 토큰: 2550개
```

## 공통 파라미터

### 필수 파라미터
- `map_index`: 게임 맵 인덱스 (정수)
- `prompts` 또는 `plan`: 사용자 입력 또는 계획 (문자열)

### 선택적 파라미터
- `target_llm_provider`: LLM 제공자 (기본값: "gemini-text")
- `target_llm_model`: LLM 모델명 (기본값: "gemini-2.0-flash-lite")

### 응답 공통 필드
- `process_llm_model`: 사용된 LLM 모델명
- `process_time`: 처리 시간 (초)
- `promptTokenCount`: 프롬프트 토큰 수
- `candidatesTokenCount`: 생성된 토큰 수
- `totalTokenCount`: 총 토큰 수

## 사용 권장사항

### 개별 API 사용
- **디버깅**: 각 단계별로 결과를 확인하고 싶을 때
- **커스터마이징**: 특정 단계만 다른 모델로 실행하고 싶을 때
- **테스트**: 각 Agent의 성능을 개별적으로 평가하고 싶을 때

### 통합 API 사용 (권장)
- **일반적인 사용**: 전체 워크플로우를 한 번에 실행
- **프로덕션**: 안정적이고 완전한 결과가 필요할 때
- **성능 측정**: 전체 시스템의 성능을 측정하고 싶을 때

## 에러 처리

### 타임아웃
- 각 단계별로 60초 타임아웃 설정
- 타임아웃 발생 시 HTTP 500 에러 반환

### 일반적인 에러
- `400`: 잘못된 요청 파라미터
- `500`: 서버 내부 오류 (LLM API 호출 실패, 타임아웃 등)

### 에러 응답 예시
```json
{
  "detail": "Plan 생성 타임아웃 (60초)"
}
```

## 개발자 노트

### TODO 항목
- [ ] Plan 생성용 시스템 프롬프트 최적화
- [ ] Plan 검증용 시스템 프롬프트 작성 (현재 테스트용)
- [ ] Script 생성용 시스템 프롬프트 최적화

### 성능 최적화
- 프롬프트 캐싱으로 초기화 시간 단축
- 비동기 처리로 응답 시간 최적화
- 실시간 로그 출력으로 진행 상황 모니터링