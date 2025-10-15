# Episode API 수정 작업 보고서

## 작업 개요
프롬프트 생성 API의 워크플로우를 변경하여 클라이언트가 게임 상태를 직접 전달하는 대신, 서버에서 외부 API를 호출하여 게임 상태를 가져오도록 수정했습니다.

## 수정된 파일 목록

### 1. `episode/schema.py`
- **추가**: `EpisodeGenerateRequest` 스키마
  - `target_llm_model`: 선택적 LLM 모델 지정

### 2. `episode/controller.py`
- **수정**: `generate_episode_prompts` 엔드포인트
  - 입력 파라미터: `GameRequest` → `EpisodeGenerateRequest`
  - 요청 Body에서 LLM 모델 정보만 받음

### 3. `episode/service.py`
- **추가**: 새로운 import
  - `EpisodeGenerateRequest` 스키마
  - `httpx` HTTP 클라이언트
  - `RULE_PROMPT`, `TEST_SERVER_URL` 설정

- **수정**: `generate_prompts` 메서드
  - 입력 파라미터: `GameRequest` → `EpisodeGenerateRequest`
  - 외부 API 호출: `GET localhost:8001/game_state`
  - 내부 규칙 프롬프트 사용: `RULE_PROMPT`

- **수정**: `_create_game_context` → `_create_game_context_from_data`
  - 딕셔너리 형태의 게임 상태 데이터 처리

- **수정**: `generate_scripts_from_prompts` 메서드
  - 입력 파라미터: `GameRequest` → `EpisodeGenerateScriptsRequest`
  - 프롬프트 생성 로직 제거, 받은 프롬프트 리스트만 처리

### 4. `common/config.py` (신규 생성)
- **추가**: 게임 규칙 프롬프트 정의
- **추가**: 테스트 서버 URL 설정

### 5. `requirements.txt`
- **추가**: `httpx==0.25.2` HTTP 클라이언트 의존성

## 새로운 워크플로우

### 프롬프트 생성 (`POST /episodes/generate`)
1. 클라이언트가 LLM 모델 정보만 전송
2. 서버가 `GET localhost:8001/game_state` 호출
3. 서버 내부 `RULE_PROMPT` 결합
4. LLM에게 프롬프트 10개 생성 요청
5. 생성된 프롬프트 리스트 반환

### 스크립트 생성 (`POST /episodes/generate-scripts`)
1. 클라이언트가 선택된 프롬프트 리스트 전송
2. 각 프롬프트에 대해 스크립트 생성
3. 생성된 게임 플랜 리스트 반환

## 주요 변경점
- 게임 상태를 클라이언트에서 전달받지 않고 외부 API에서 가져옴
- 규칙 프롬프트를 서버 내부에서 관리
- 프롬프트 생성과 스크립트 생성을 완전히 분리
- HTTP 클라이언트를 통한 마이크로서비스 간 통신 구현

## 기대 효과
- 클라이언트의 요청 복잡도 감소
- 게임 상태 관리의 중앙화
- 프롬프트 선택의 유연성 증대
- 마이크로서비스 아키텍처 강화