# Episode Generator 구현 계획

## 개요
RAG 시스템 구현을 위한 Episode Generator 컴포넌트 개발 계획. 콜드 스타트 방지를 위해 게임 상황별 다양한 프롬프트를 미리 생성하여 DB에 적재하는 기능을 제공합니다.

## 목표
1. 게임 상태 기반 다양한 프롬프트 자동 생성
2. 생성된 프롬프트를 Episode DB에 저장
3. 향후 RAG 시스템에서 활용할 수 있는 데이터 축적

## 구현 계획

### 1. 새로운 엔드포인트 추가
**위치**: `episode/controller.py`
**엔드포인트**: `POST /episodes/generate`

### 2. 요청/응답 스키마
**요청**: Web Demo API v1 형식 (GameRequest 재사용)
- `user_prompt`는 무시하고 게임 상태만 활용
- `rule_prompt`, `game_state`, `target_llm_model` 사용

**응답**: 생성된 프롬프트 리스트
```json
{
  "generated_prompts": [
    "Move to the nearest item",
    "Find the exit door",
    "Avoid the enemies",
    ...
  ],
  "game_context": "5x5 map with player at (2,1)",
  "generation_time": 2.345
}
```

### 3. 구현 단계

#### 3.1 LLM 프롬프트 생성 로직
**위치**: `episode/service.py`에 새 메서드 추가
- 기존 `llm/service.py`의 `LLMService` 재사용
- 게임 상태 분석하여 상황별 프롬프트 10개 생성 요청

#### 3.2 LLM 요청 메시지 구성
```
게임 상황: [맵 정보, 플레이어 위치, 사용 가능한 명령어]

이 게임 상황에서 플레이어가 할 법한 자연어 요청 10개를 생성해주세요.
각 요청은 한 줄씩 번호 없이 출력해주세요.

예시:
Move to the goal
Explore the upper area
Go to the stairs
...
```

#### 3.3 응답 파싱 및 정리
- LLM 응답에서 프롬프트 리스트 추출
- 빈 줄, 번호 제거 등 정리 작업
- 10개 프롬프트 리스트로 반환

### 4. 파일 구조
```
episode/
├── controller.py     # POST /episodes/generate 엔드포인트 추가
├── service.py        # EpisodeService에 generate_prompts() 메서드 추가
└── schema.py         # 응답 스키마 추가 (EpisodeGenerateResponse)
```

### 5. 의존성
- `common.schemas.game_request.GameRequest` (기존 재사용)
- `llm.service.LLMService` (기존 재사용)
- `llm.schema.LLMMessage, LLMRequest` (기존 재사용)

### 6. 구현 순서
1. **응답 스키마 생성** (`episode/schema.py`)
2. **서비스 로직 구현** (`episode/service.py`)
3. **컨트롤러 엔드포인트 추가** (`episode/controller.py`)
4. **테스트 스크립트 작성**

## 주요 고려사항

### LLM 프롬프트 설계
- 게임 상황을 명확히 전달
- 10개의 다양한 프롬프트 생성 요청
- 번호나 불필요한 텍스트 없이 순수 프롬프트만 반환 요청

### 에러 처리
- LLM API 호출 실패
- 응답 파싱 오류
- 프롬프트 개수 부족 시 처리

### 성능 최적화
- LLM 응답 시간 측정
- 게임 상태 요약으로 토큰 수 최적화

## 구현 완료 사항

### 1. 프롬프트 생성 API
**엔드포인트**: `POST /episodes/generate`
- 게임 상태 기반 프롬프트 10개 생성
- 응답: `EpisodeGenerateResponse`

### 2. 스크립트 생성 API (신규 추가)
**엔드포인트**: `POST /episodes/generate-scripts`
- 프롬프트 10개 생성 → 각각 게임 스크립트 생성
- 응답: `EpisodeGenerateScriptsResponse`

```json
{
  "game_plans": [
    {
      "prompt": "Move to the goal",
      "script": "generated lua script...",
      "process_time": 1.23,
      "model_id": "gemini-2.0-flash-lite"
    }
  ],
  "total_generation_time": 15.67,
  "game_context": "5x5 map with player at (2,1)"
}
```

### 3. 구현된 파일들
- `episode/schema.py`: `GamePlan`, `EpisodeGenerateScriptsResponse` 추가
- `episode/service.py`: `generate_scripts_from_prompts()` 메서드 추가
- `episode/controller.py`: `/generate-scripts` 엔드포인트 추가

## 향후 확장 계획
1. 생성된 프롬프트를 실제 Episode DB에 저장
2. RAG 시스템과 연동
3. 프롬프트 품질 평가 및 필터링
4. 배치 처리 최적화