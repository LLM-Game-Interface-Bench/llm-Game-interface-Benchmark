말씀하신 FastAPI API 명세를 보기 쉽게 정리해 드리겠습니다. 각 API 엔드포인트의 목적, 요청 및 응답 형식을 명확하게 구분하여 문서화했습니다.

-----

### **FastAPI API 명세**

-----

### **1. GET /api/connection-test**

  * **설명**: 서버와의 연결 상태를 확인하기 위한 API입니다.
  * **요청**: 없음
  * **응답 (Response Body)**:
    ```json
    "hello!"
    ```

### **2. POST /api/sam/test**

  * **설명**: SAM(회사 내 LLM 서버)으로 프롬프트가 정상적으로 전달되는지 테스트하기 위한 API입니다.
  * **요청 (Request Body)**:
      * `prompt` (`str`): 테스트를 위한 문자열 프롬프트.
    <!-- end list -->
    ```json
    {
      "prompt": "안녕하세요."
    }
    ```
  * **응답 (Response Body)**:
      * `prompt` (`str`): 요청에 포함된 프롬프트가 그대로 반환됩니다.
    <!-- end list -->
    ```json
    {
      "prompt": "안녕하세요."
    }
    ```

-----

### **3. POST /api/sam/gen**

  * **설명**: 최종 가공된 프롬프트를 기준으로 SAM에게 텍스트 생성을 요청하는 핵심 API입니다.
  * **요청 (Request Body)**:
      * `gameAPI` (`str[]`): 사용 가능한 게임 API 메서드 목록.
      * `current_state` (`object`): 현재 게임 상태에 대한 상세 정보.
          * `map` (`object`): 맵 레이아웃, 너비, 높이 등.
          * `player_location` (`object`): 플레이어의 현재 위치 (`x`, `y` 좌표).
      * `prompt` (`str`): LLM에 전달할 최종 가공된 프롬프트.
    <!-- end list -->
    ```json
    {
      "gameAPI": [
        "method1",
        "method2"
      ],
      "current_state": {
        "map": {
          "layout": "...",
          "width": 10,
          "height": 10
        },
        "player_location": {
          "x": 5,
          "y": 5
        }
      },
      "prompt": "플레이어는 현재 위치에서 북쪽으로 이동하라."
    }
    ```
  * **응답 (Response Body)**:
      * `response` (`str`): LLM이 생성한 결과 텍스트(행동 코드).
      * `model_id` (`str`): 응답을 생성하는 데 사용된 모델의 ID.
      * `provider` (`str`): 사용된 LLM 제공자.
      * `usageMetadata` (`object`):
          * `promptTokenCount` (`int`): 프롬프트에 사용된 토큰 수.
          * `candidatesTokenCount` (`int`): 생성된 응답에 사용된 토큰 수.
          * `totalTokenCount` (`int`): 총 토큰 수.
    <!-- end list -->
    ```json
    {
      "response": "move_north()",
      "model_id": "gemini-2.0-flash-lite",
      "provider": "gemini-text",
      "usageMetadata": {
        "promptTokenCount": 50,
        "candidatesTokenCount": 20,
        "totalTokenCount": 70
      }
    }
    ```

-----

### **4. POST /api/episodeGen**

  * **설명**: 콜드 스타트(cold start) 문제를 해결하기 위해 초기 에피소드 데이터를 생성하는 API입니다.
  * **요청 (Request Body)**:
      * `case` (`int`): 생성할 에피소드 데이터의 개수.
    <!-- end list -->
    ```json
    {
      "case": 10
    }
    ```
  * **응답 (Response Body)**:
      * `episodeList` (`array`): 생성된 에피소드 객체 목록.
          * `episode` (`object`):
              * `episode_id` (`UUID`): 에피소드 고유 식별자.
              * `user_prompt` (`TEXT`): 사용자가 입력한 원본 프롬프트.
              * `prompt_embedding` (`VECTOR(1024)`): 프롬프트의 임베딩 벡터.
              * `provider` (`TEXT`): LLM 제공자.
              * `plan` (`TEXT`): LLM이 생성한 행동 계획.
              * `initial_game_state` (`JSONB`): 에피소드 시작 시점의 게임 상태.
              * `started_at` (`TIMESTAMPTZ`): 에피소드 시작 시각.
              * `ended_at` (`TIMESTAMOTZ`): 에피소드 종료 시각.
              * `execution_time` (`FLOAT`): 에피소드 실행 시간.
              * `turns_len` (`INT`): 에피소드 내 턴 수.
              * `instruction_following` (`NUMERIC`): 지시사항 이행 점수.
              * `efficiency` (`NUMERIC`): 효율성 점수.
              * `score` (`NUMERIC`): 최종 점수.
    <!-- end list -->
    ```json
    {
      "episodeList": [
        {
          "episode": {
            "episode_id": "...",
            "user_prompt": "북쪽으로 이동해 몬스터를 처치해줘.",
            "prompt_embedding": [...],
            "provider": "gemini-text",
            "plan": "move_north() then attack()",
            "initial_game_state": { "player": {...} },
            "started_at": "...",
            "ended_at": "...",
            "execution_time": 10.5,
            "turns_len": 5,
            "instruction_following": 0.95,
            "efficiency": 0.8,
            "score": 0.85
          }
        },
        ...
      ]
    }
    ```