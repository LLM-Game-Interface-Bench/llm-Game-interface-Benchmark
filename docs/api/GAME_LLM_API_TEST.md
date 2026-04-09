# 게임 LLM API 테스트 가이드

## 개요
Web Demo Client에서 게임 상태를 LLM에 전달하여 게임 스크립트를 생성하는 새로운 엔드포인트 `/llm/game-script`의 테스트 방법을 안내합니다.

## 새 엔드포인트

### `POST /llm/game-script`
게임 상태 정보를 LLM에 전달하여 게임 스크립트를 생성합니다.

**요청 형식:**
```json
{
    "rule_prompt": "게임 규칙 설명 (선택사항)",
    "user_prompt": "사용자 요청 (필수)",
    "game_state": {
        "map": {
            "width": 5,
            "height": 5,
            "layers": 2,
            "encoding": {
                "empty": 0,
                "player": 1,
                "wall": 2,
                "upstair": 3,
                "downstair": 4,
                "goal": 5
            },
            "data": [
                [
                    [0, 2, 2, 2, 0],
                    [2, 0, 0, 0, 2],
                    [2, 1, 0, 3, 2],
                    [2, 0, 0, 3, 2],
                    [0, 2, 2, 2, 0]
                ],
                [
                    [0, 0, 0, 2, 0],
                    [0, 0, 2, 5, 2],
                    [0, 0, 2, 4, 2],
                    [0, 0, 2, 4, 2],
                    [0, 0, 0, 2, 0]
                ]
            ]
        },
        "api": [
            "Game.player:MoveDown()",
            "Game.player:MoveUp()",
            "Game.player:MoveLeft()",
            "Game.player:MoveRight()"
        ]
    },
    "target_llm_model": "gemini-2.0-flash-lite"
}
```

**응답 형식:**
```json
{
    "process_llm_model": "gemini-2.0-flash-lite",
    "process_time": 1.234,
    "script": "Game.player:MoveDown()\nGame.player:MoveRight()\nGame.player:MoveUp()"
}
```

## 테스트 방법

### 1. 서버 실행
```bash
# Docker Compose 사용 (권장)
docker-compose up --build

# 또는 개별 실행
cd api-server
uvicorn main:app --reload --port 8000
```

### 2. 자동 테스트 스크립트 실행
```bash
cd api-server
python test_game_llm.py
```

### 3. Swagger UI 사용
브라우저에서 `http://localhost:8000/docs` 접속 후 `/llm/game-script` 엔드포인트 테스트

### 4. curl 명령어 사용
```bash
curl -X POST http://localhost:8000/llm/game-script \
  -H "Content-Type: application/json" \
  -d '{
    "rule_prompt": "You are a game AI. Generate movement commands based on the game state.",
    "user_prompt": "Move the player to the goal",
    "game_state": {
      "map": {
        "width": 5,
        "height": 5,
        "layers": 2,
        "encoding": {"empty": 0, "player": 1, "wall": 2, "upstair": 3, "downstair": 4, "goal": 5},
        "data": [
          [[0,2,2,2,0],[2,0,0,0,2],[2,1,0,3,2],[2,0,0,3,2],[0,2,2,2,0]],
          [[0,0,0,2,0],[0,0,2,5,2],[0,0,2,4,2],[0,0,2,4,2],[0,0,0,2,0]]
        ]
      },
      "api": ["Game.player:MoveDown()", "Game.player:MoveUp()", "Game.player:MoveLeft()", "Game.player:MoveRight()"]
    },
    "target_llm_model": "gemini-2.0-flash-lite"
  }'
```

## 주요 특징

- **데이터 검증**: 3차원 배열 크기 일치성 자동 검증
- **LLM 통합**: SAM API를 통한 실제 LLM 처리
- **성능 측정**: LLM 응답 시간 자동 측정
- **에러 처리**: 상세한 오류 메시지 제공

## 문제 해결

### 연결 오류
- 서버가 실행 중인지 확인: `http://localhost:8000`
- Docker 컨테이너 상태 확인: `docker-compose ps`

### LLM API 오류
- 환경변수 확인: `SOONSOON_API_ADDRESS`, `SOONSOON_API_KEY`
- LLM 헬스 체크: `GET /llm/health`

### 데이터 형식 오류
- 3차원 배열 크기 확인: `layers × height × width`
- 필수 필드 확인: `user_prompt`, `game_state`

## 로그 확인

테스트 실행 시 서버 콘솔에서 실제 SAM API로 전송되는 데이터를 확인할 수 있습니다:

```
=== SAM API로 전송되는 데이터 ===
요청 데이터: {
  "messages": [
    {
      "role": "user",
      "content": "게임 규칙...\n\nMap Information:\n- Width: 5\n..."
    }
  ],
  "model_id": "gemini-2.0-flash-lite",
  "provider": "gemini-text"
}
```