# 개괄

Web Demo Client의 REST API 명세.

Web Demo는 백엔드단의 FastAPI 서버와 다음과 같이 통신한다

1. Web Demo에서 사용자 프롬프트를 입력받는다
2. Web Demo는 현재 게임 상태와 사용자가 입력한 프롬프트를 FastAPI 서버로 전달한다
3. FastAPI 서버는 LLM 모델에 프롬프트를 전달하여 스크립트를 받는다.
4. FastAPI 서버는 프롬프트와 스크립트 쌍을 DB에 저장한다
5. FastAPI 서버는 스크립트를 Web Demo에 전달한다

2와 5에서 Web Demo의 통신이 일어난다. 2에서 Request를 보내고, 5에서 Response를 받는다.

Request에는 다음 정보가 필요하다.

- 사용자가 입력한 프롬프트
- 현재 게임 상태

이외에도 아래 정보가 필요할 수 있다.

- 규칙 프롬프트: 대화 context를 사용할 수 없어 사전에 규칙을 입력할 수 없을 때
- 선택된 llm 모델: 대화 context를 사용할 수 없어 사전에 llm을 선택할 수 없을 때
- 게임 조작 API: 규칙 프롬프트에 포함될 수 있음


Response에는 다음 정보가 필요하다.

- 생성된 스크립트
- LLM 처리 시간

# API 명세 v1

## Request 명세

```json
{
    "rule_prompt": "rule prompt example",
    "user_prompt": "natural language prompt example",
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
    "target_llm_model": "Gemini"
}
```

## Response 명세

```json
{
    "process_llm_model": "Gemini",
    "process_time": 1.234,
    "script": "Game.player:MoveDown()\nGame.player:MoveRight()\nGame.player:MoveRight()\nGame.player:MoveRight()\nGame.player:MoveDown()"
}
```

# API 명세 v2

## Request 명세

`game_state`의 내용은 FastAPI 서버에서 처리되는 게 아니라 LLM 모델이 사용하기 위해 전달하므로 FastAPI 서버에서 별도의 파싱이 불필요하며, 게임마다 `game_state` 내용의 구조가 다양할 수 있다는 지적.
따라서 string으로 그대로 전달하도록 변경.

```json
{
    "rule_prompt": "rule prompt example",
    "user_prompt": "natural language prompt example",
    "game_state": "json format string",
    "target_llm_model": "Gemini"
}
```

## Response 명세

v1과 동일