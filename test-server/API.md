서버 단에서 구동 가능하도록 Linux-server로 빌드한 Unity 서버.

HTTP Listener를 구동하고 있어 RESTful Request를 받을 수 있다.
포트는 8001이며, 사용 가능한 api는 아래와 같다.

- GET `/game-state`
- POST `/simulate`

# GET `/game-state`

특정 맵의 정보, 사용 가능한 조작 인터페이스를 가져오는 API로 `map` 파라미터를 통해 원하는 맵을 선택할 수 있다.
현재 3가지 맵 (0, 1, 2)가 사용 가능하다.

Request Example (`http://{hostURL}:8001/game-state?map=0`)

Response Example
```json
{
    "rule_prompt": null,
    "user_prompt": null,
    "game_state": {
        "map": {
            "width": 7,
            "height": 7,
            "layers": 1,
            "encoding": {
                "Empty": 0,
                "Wall": 1,
                "Player": 2,
                "Goal": 3
            },
            "data": [
                [
                    [0,0,0,0,0,0,0],
                    [1,1,1,1,1,1,0],
                    [1,0,0,0,0,1,0],
                    [1,0,0,0,0,1,0],
                    [1,0,0,0,0,1,0],
                    [1,2,0,1,3,1,0],
                    [1,1,1,1,1,1,0]
                ]
            ]
        },
        "api": ["U","D","L","R"]
    },
    "target_llm_model": null
}

```

# POST `/simulate`

선택한 맵과 스크립트를 입력하면 스크립트에 따른 동작 시뮬레이션 후 결과 (마지막 좌표)를 반환한다.
시뮬레이션은 맵의 초기 상태부터 시작하며, 결과는 좌상단을 (0, 0)으로 기준 삼아 계산된다.
맵은 마찬가지로 3가지 (0, 1, 2)를 사용할 수 있으며, 스크립트는 게임 조작 API (U, D, R, L)의 나열로 구성된다.

Request Example (`http://{hostURL}:8001/simulate`)
```json
{
    "script": "UUUUUUUUDDRLRLLRLRDDDDUUUUUUU",
    "map_index": 0
}
```

Response Example
```json
{
    "x": 2,
    "y": 2
}
```