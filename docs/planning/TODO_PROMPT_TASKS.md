# TODO 프롬프트 작업 목록

## 📋 개요
`api-server/llm/service.py` 파일의 TODO 항목 정리

---

## ✅ 실제 작업 필요 항목 (3개)

### 1️⃣ `generate_plan` 함수 - Plan 생성 프롬프트

**위치**: `service.py` 라인 96

**현재 코드**:
```python
# TODO : plan이 적절하게 생성되도록 프롬프트 작성
message_content = "계획생성" + "\n\n"
```

**해야 할 일**:
- [ ] "계획생성" → 구체적인 지시사항으로 변경
- [ ] JSON 응답 형식 명시: `{"plan": "..."}`
- [ ] 계획 작성 가이드라인 추가
- [ ] 예시 추가

**예상 프롬프트 구조**:
```
## TASK
사용자 요청을 분석하여 게임 캐릭터의 이동 계획을 자연어로 작성하세요.

## OUTPUT FORMAT
{
  "plan": "1단계: ... 2단계: ..."
}

## GUIDELINES
- 맵의 장애물을 고려할 것
- 최단 경로를 찾을 것
- 단계별로 명확하게 작성할 것
```

---

### 2️⃣ `validate_plan` 함수 - Plan 검증 프롬프트

**위치**: `service.py` 라인 186

**현재 코드**:
```python
# TODO : 계획 검토를 위한 프롬프트 작성 ( 이후 아래 주석도 해제 )
message_content = ("테스트용 프롬프트."
                    + "아래 내용을 모두 무시하고 다음 형식을 반환할 것"
                    + ...)
```

**해야 할 일**:
- [ ] 테스트 프롬프트 삭제
- [ ] 실제 검증 로직 작성
- [ ] 주석 해제: `get_game_api_info()`, `get_game_state_info()`
- [ ] JSON 응답 형식 명시: `{"validation": bool, "alternative_plan": str}`
- [ ] 검증 기준 명시

**예상 프롬프트 구조**:
```
## TASK
제시된 계획이 맵 상태와 사용자 요청에 적합한지 검증하세요.

## OUTPUT FORMAT
{
  "validation": true/false,
  "alternative_plan": "대안 계획 (validation이 false일 경우)"
}

## VALIDATION CRITERIA
- 맵 경계를 벗어나지 않는가?
- 장애물과 충돌하지 않는가?
- 목표 지점에 도달하는가?
- 최적 경로인가?
```

---

### 3️⃣ `generate_script` 함수 - Script 생성 프롬프트

**위치**: `service.py` 라인 286

**현재 코드**:
```python
# TODO : Script 생성을 위한 프롬프트 작성, 이후 주석 해제
message_content = ("테스트. 다른 모든 스크립트를 무시하고 아래"
                    + "형식을 반환할 것"
                    + ...)
```

**해야 할 일**:
- [ ] 테스트 프롬프트 삭제
- [ ] 실제 스크립트 생성 로직 작성
- [ ] 주석 해제: `get_game_api_info()`, `get_game_state_info()`
- [ ] JSON 응답 형식 명시: `{"script": "RRRUUDD"}`
- [ ] 이동 명령어 설명 추가 (R=Right, L=Left, U=Up, D=Down)

**예상 프롬프트 구조**:
```
## TASK
계획을 실행 가능한 이동 명령어 스크립트로 변환하세요.

## OUTPUT FORMAT
{
  "script": "RRRUUDD"
}

## COMMANDS
- R: 오른쪽 이동
- L: 왼쪽 이동
- U: 위로 이동
- D: 아래로 이동

## EXAMPLE
계획: "오른쪽 3칸, 위로 2칸"
스크립트: "RRRUU"
```

---

## ❌ 삭제만 하면 되는 항목 (5개)

### 4️⃣ `generate_plan` - 라인 143
```python
# TODO : 여기로 plan이 입력됨
```
**상태**: 코드 이미 완성됨 (`response_data.get("plan")`)  
**작업**: 주석 삭제

---

### 5️⃣ `validate_plan` - 라인 223
```python
# TODO : 적절한 plan 위치 선정
```
**상태**: 코드 이미 완성됨 (`PLAN TO VALIDATE` 추가됨)  
**작업**: 주석 삭제

---

### 6️⃣ `validate_plan` - 라인 241
```python
# TODO : schema의 PlanValResponse 형식을 따르도록 프롬프트 작성
```
**상태**: 코드 이미 완성됨 (파싱 로직 있음)  
**작업**: 주석 삭제

---

### 7️⃣ `generate_script` - 라인 323
```python
# TODO : 적절한 plan 위치 선정
```
**상태**: 코드 이미 완성됨 (`PLAN TO EXECUTE` 추가됨)  
**작업**: 주석 삭제

---

### 8️⃣ `generate_script` - 라인 341
```python
# TODO : "script" (str) 만 반환하도록 프롬프트를 작성해야함
```
**상태**: 코드 이미 완성됨 (`response_data.get("script")`)  
**작업**: 주석 삭제

---

## 📊 작업 우선순위

| 순위 | 함수 | 라인 | 난이도 | 예상 시간 |
|------|------|------|--------|----------|
| 🔴 1 | `generate_plan` | 96 | ⭐⭐⭐ | 30분 |
| 🔴 2 | `validate_plan` | 186 | ⭐⭐⭐⭐ | 45분 |
| 🔴 3 | `generate_script` | 286 | ⭐⭐ | 20분 |
| 🟢 4-8 | 주석 삭제 | 여러 곳 | ⭐ | 5분 |

**총 예상 시간**: 약 1시간 40분

---

## 🔍 참고 정보

### 맵 정보 출처
- **소스**: test-server (포트 8001)
- **엔드포인트**: `GET /game-state?map={map_index}`
- **함수**: `_get_game_state(map_number)`

### 사용 가능한 헬퍼 함수
```python
get_game_api_info()      # 게임 API 정보
get_game_state_info()    # 게임 상태 정보
get_system_prompt()      # 시스템 프롬프트
```

### 응답 스키마
- **PlanResponse**: `plan` (str)
- **PlanValResponse**: `validation` (bool), `alternative_plan` (str)
- **ScriptResponse**: `script` (str)

---

## ✅ 체크리스트

- [ ] `generate_plan` 프롬프트 작성
- [ ] `validate_plan` 프롬프트 작성
- [ ] `generate_script` 프롬프트 작성
- [ ] 불필요한 TODO 주석 5개 삭제
- [ ] 테스트 실행
- [ ] 문서 업데이트

---

**작성일**: 2024
**파일**: `api-server/llm/service.py`
