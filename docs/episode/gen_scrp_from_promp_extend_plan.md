# generate_scripts_from_prompts 기능 확장 정리

## 현재 상태
- 입력받은 프롬프트로 계획과 스크립트를 생성
- 생성된 결과를 사용자에게 반환하는 것으로 종료

## 확장할 기능

### 1. 스크립트 실행 요청
- 생성된 각 스크립트를 8001번 포트(test-server)의 `POST /simulate` 엔드포인트로 전송
- 유니티 서버가 해당 스크립트를 실제 실행하도록 요청

### 2. 실행 결과 수신
- 유니티 서버로부터 실행 결과인 `last_position` 데이터 수신
- `last_position`은 `{"x": 1, "y": 2}` 형태의 JSON 데이터

### 3. 데이터 조합 및 에피소드 생성
함수 내에서 유지중인 데이터들과 실행 결과를 조합:
- `script_process_time` (스크립트 처리 시간)
- `scripts` (생성된 스크립트)
- `user_prompt` (사용자 입력 프롬프트)
- `game_state` (게임 상태)
- `last_position` (실행 결과로 받은 최종 위치)

### 4. Episode Entity 형식으로 변환
각 프롬프트마다 Episode 엔티티 생성:
```python
Episode {
    user_prompt: str,
    plan: str,           # 미구현 - 빈 값
    token: int,          # 미구현 - 빈 값  
    generation_time: float,  # script_process_time 사용
    model: str,
    game_state: JSON,
    scripts: str,
    last_position: JSON,     # 8001 포트에서 받은 결과
    shortest_path: int,      # 미구현 - 빈 값
    score: int              # 미구현 - 빈 값
}
```

### 5. 최종 반환
- 각 프롬프트마다 생성된 Episode들을 리스트 형태로 반환
- `List[Episode | null]` 형식 (통신 실패 시 해당 인덱스는 `null`)

## 처리 흐름
1. 프롬프트와 모델 입력 받기
2. 각 프롬프트에 대해:
   - 스크립트 생성
   - `POST http://localhost:8001/simulate`로 스크립트 전송
   - `{"x": int, "y": int}` 형태의 `last_position` 결과 수신
   - **통신 실패 시**: 해당 인덱스에 `null` 삽입
   - Episode 엔티티 생성 (성공 시) 또는 `null` 삽입 (실패 시)
3. 모든 Episode를 리스트로 수집 (성공한 Episode와 `null` 포함)
4. 최종 리스트 반환

## API 통신 상세
- **요청**: `POST http://localhost:8001/simulate`
- **요청 본문**: 생성된 스크립트 데이터
- **응답**: `{"x": 1, "y": 2}` 형태의 최종 위치 좌표
- **에러 처리**: 통신 실패, 타임아웃, 잘못된 응답 형식 등의 경우 해당 리스트 인덱스에 `null` 삽입

## 주요 변경점
- **기존**: 스크립트 생성 → 반환
- **확장**: 스크립트 생성 → `POST /simulate` 실행 요청 → 좌표 결과 수신 → Episode 생성 → 리스트 반환