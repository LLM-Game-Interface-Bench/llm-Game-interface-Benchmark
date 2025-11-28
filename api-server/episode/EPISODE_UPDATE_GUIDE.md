# Episode Entity 업데이트 가이드

## 개요
Episode Entity가 멀티에이전트 시스템(MAS)과 싱글 에이전트 시스템을 모두 지원하도록 업데이트되었습니다.

## Entity 필드 변경사항

### 새로 추가된 필드
- `multi_agent_system`: Boolean - 멀티에이전트 시스템 사용 여부
- `plan_model`: String - 계획 생성 모델명
- `validation_model`: String - 검증 모델명 (멀티에이전트만 사용)
- `script_model`: String - 스크립트 생성 모델명 (멀티에이전트만 사용)

### 제거된 필드
- `single_model`: 제거됨 (plan_model로 통합)
- `model`: 제거됨 (plan_model로 대체)

### 기존 필드
- `user_prompt`: 사용자 프롬프트
- `plan`: 생성된 계획
- `token`: 사용된 토큰 수
- `generation_time`: 생성 시간
- `game_state`: 게임 상태 정보
- `scripts`: 생성된 스크립트
- `last_position`: 최종 위치
- `success`: 성공 점수
- `distance_score`: 거리 효율성 점수
- `token_score`: 토큰 효율성 점수
- `time_score`: 시간 효율성 점수
- `score`: 종합 점수
- `map_index`: 맵 인덱스

## 필드 의미

### multi_agent_system
- `true`: 멀티에이전트 시스템 사용
  - plan_model, validation_model, script_model 모두 활용
  - 계획 → 검증 → 스크립트 생성의 3단계 프로세스
- `false`: 싱글 에이전트 시스템 사용
  - plan_model만 사용
  - validation_model, script_model은 null
  - 단일 모델로 직접 스크립트 생성

### plan_model
- 계획 생성을 담당하는 LLM 모델명
- 멀티에이전트: 첫 번째 단계 (계획 생성)
- 싱글 에이전트: 유일한 모델 (전체 프로세스)

### validation_model
- 계획 검증을 담당하는 LLM 모델명
- 멀티에이전트에서만 사용
- 싱글 에이전트에서는 null

### script_model
- 스크립트 생성을 담당하는 LLM 모델명
- 멀티에이전트에서만 사용
- 싱글 에이전트에서는 null

## API 변경사항

### 새로운 엔드포인트

#### POST /episodes/auto/mas
- **목적**: 멀티에이전트 시스템 자동 벤치마킹
- **동작**: plan_model, validation_model, script_model을 순차적으로 사용
- **Episode 저장**: `multi_agent_system = true`

#### POST /episodes/auto/single
- **목적**: 싱글 에이전트 시스템 자동 벤치마킹
- **동작**: plan_model만 사용하여 직접 스크립트 생성
- **Episode 저장**: `multi_agent_system = false`

### 요청 형식
두 API 모두 동일한 `AutoBenchmarkRequest` 형식을 사용합니다:

```json
{
  "user_prompts": ["프롬프트1", "프롬프트2"],
  "plan_models": ["gpt-4", "claude-3"],
  "plan_providers": ["openai", "anthropic"],
  "validation_models": ["gpt-3.5", "claude-2"],
  "validation_providers": ["openai", "anthropic"],
  "script_models": ["gpt-4", "gemini-pro"],
  "script_providers": ["openai", "google"],
  "execution_count": 1,
  "map_index": 1
}
```

### 처리 방식 차이

#### MAS (/auto/mas)
- 모든 모델 조합을 사용
- `plan_models × validation_models × script_models` 조합 생성
- 3단계 프로세스: 계획 → 검증 → 스크립트

#### Single (/auto/single)
- plan_models만 사용
- validation_models, script_models는 무시
- 1단계 프로세스: 직접 스크립트 생성

## 데이터베이스 마이그레이션
기존 데이터와 호환되지 않으므로 볼륨 삭제 후 재시작이 필요합니다:

```bash
docker-compose down -v
docker-compose up --build
```

## 사용 예시

### 멀티에이전트 벤치마킹
```bash
curl -X POST "http://localhost:8000/episodes/auto/mas" \
  -H "Content-Type: application/json" \
  -d '{
    "user_prompts": ["Move to the goal"],
    "plan_models": ["gpt-4"],
    "plan_providers": ["openai"],
    "validation_models": ["gpt-3.5"],
    "validation_providers": ["openai"],
    "script_models": ["gpt-4"],
    "script_providers": ["openai"],
    "execution_count": 1,
    "map_index": 1
  }'
```

### 싱글 에이전트 벤치마킹
```bash
curl -X POST "http://localhost:8000/episodes/auto/single" \
  -H "Content-Type: application/json" \
  -d '{
    "user_prompts": ["Move to the goal"],
    "plan_models": ["gpt-4"],
    "plan_providers": ["openai"],
    "validation_models": ["ignored"],
    "validation_providers": ["ignored"],
    "script_models": ["ignored"],
    "script_providers": ["ignored"],
    "execution_count": 1,
    "map_index": 1
  }'
```

## 진행률 시각화

벤치마킹 실행 중 실시간으로 진행 상황을 모니터링할 수 있습니다:

### 진행률 바 표시
```
============================================================
[MAS BENCHMARK] [████████████████████▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒] 40.0% (8/20)
Prompt: Move to the goal and avoid obstacles...
Models - Plan: gpt-4/openai, Val: gpt-3.5/openai, Script: gpt-4/openai
============================================================
✅ Episode created successfully with ID: 123
📊 Success Rate: 80.0% (4/5)
⏳ Remaining: 15 executions
```

### 시각화 구성 요소
- **진행률 바**: `█` (완료) + `▒` (남은 부분)
- **퍼센트**: 실시간 진행률 표시
- **카운터**: 현재/전체 실행 수
- **성공률**: 실시간 Episode 생성 성공률
- **남은 작업**: 남은 실행 수 표시
- **상태 아이콘**: ✅ 성공, ❌ 실패, ⏳ 대기, 📊 통계

### 진행률 바 예시
- **0%**: `[▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒]`
- **25%**: `[████████████▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒]`
- **50%**: `[█████████████████████████▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒]`
- **75%**: `[█████████████████████████████████████▒▒▒▒▒▒▒▒▒▒▒▒▒]`
- **100%**: `[██████████████████████████████████████████████████]`

## 주의사항
- 싱글 에이전트 API에서는 validation_models, script_models가 무시됩니다
- 두 API 모두 동일한 요청 형식을 사용하지만 내부 처리 방식이 다릅니다
- Episode 조회 시 `multi_agent_system` 필드로 어떤 방식으로 생성되었는지 확인할 수 있습니다
- 벤치마킹은 시간이 오래 걸릴 수 있으므로 진행률 바를 통해 상황을 모니터링하세요