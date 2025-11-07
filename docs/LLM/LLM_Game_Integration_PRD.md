# LLM Game Integration PRD - 함수 호출 흐름 중심

## 개요

FastAPI 마이크로서비스에서 LLM을 게임과 연동하기 위한 구현 가이드입니다. 기존 SAM API 연동을 유지하면서 게임 인터페이스를 추가합니다.

## 핵심 호출 흐름

### 메인 시나리오: 게임 명령 실행
```
사용자 → POST /llm/game/execute → execute_game_command()
    ↓
GameLLMService.execute_game_command()
    ↓
PromptManager.get_system_prompt() + _build_game_prompt()
    ↓
LLMService.generate_text() (기존 SAM API)
    ↓
safe_json_parse() + 검증
    ↓
GameResponse 반환
```

## 구현할 파일 구조

```
llm/
├── controller.py          # 기존 + 게임 엔드포인트 추가
├── service.py            # 기존 유지
├── schema.py             # 기존 + 게임 스키마 추가
├── game/
│   ├── __init__.py
│   ├── game_service.py   # 핵심 게임 로직
│   ├── game_schema.py    # 게임 데이터 모델
│   └── prompt_manager.py # 프롬프트 관리
├── episode/
│   ├── __init__.py
│   ├── episode_service.py # 게임 세션 관리
│   └── episode_schema.py  # 에피소드 데이터 모델
└── utils/
    ├── __init__.py
    ├── json_parser.py     # JSON 파싱 유틸
    └── logger.py          # 로깅 유틸
```

## 중요 함수 구현

### 1. API 엔드포인트 (controller.py 확장)

```python
# 기존 엔드포인트 유지: /chat, /generate, /health

@router.post("/game/execute", response_model=GameResponse)
async def execute_game_command(request: GameRequest):
    """게임 명령 실행 - 가장 중요한 엔드포인트"""
    try:
        game_service = GameLLMService()
        return await game_service.execute_game_command(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/episodes", response_model=EpisodeResponse)
async def create_episode(request: EpisodeCreateRequest):
    """새 게임 세션 시작"""
    episode_service = EpisodeService()
    return await episode_service.create_episode(request)

@router.get("/episodes/{episode_id}")
async def get_episode(episode_id: str):
    """게임 세션 조회"""
    episode_service = EpisodeService()
    return await episode_service.get_episode(episode_id)
```

### 2. 게임 서비스 (game/game_service.py)

```python
from ..service import LLMService
from ..schema import LLMRequest, LLMMessage
from .prompt_manager import PromptManager
from ..utils.json_parser import safe_json_parse
import time

class GameLLMService:
    def __init__(self):
        self.llm_service = LLMService()  # 기존 서비스 재사용
        self.prompt_manager = PromptManager()
    
    async def execute_game_command(self, request: GameRequest) -> GameResponse:
        """핵심 함수: 사용자 명령을 게임 스크립트로 변환"""
        start_time = time.time()
        
        # 1. 프롬프트 구성
        messages = self._build_game_prompt(
            request.user_prompt,
            request.game_state,
            request.game_api_info
        )
        
        # 2. LLM 호출 (기존 서비스 사용)
        llm_request = LLMRequest(messages=messages)
        llm_response = await self.llm_service.generate_text(llm_request)
        
        # 3. JSON 파싱 및 검증
        try:
            parsed = safe_json_parse(llm_response.response)
            if "plan" not in parsed or "script" not in parsed:
                raise ValueError("응답에 plan 또는 script가 없습니다")
        except Exception as e:
            raise Exception(f"LLM 응답 파싱 실패: {str(e)}")
        
        # 4. 응답 구성
        return GameResponse(
            plan=parsed["plan"],
            script=parsed["script"],
            execution_time=time.time() - start_time,
            model_used=llm_response.model_id
        )
    
    def _build_game_prompt(self, user_prompt: str, game_state: GameState, 
                          game_api_info: dict) -> List[LLMMessage]:
        """게임용 프롬프트 구성"""
        system_prompt = self.prompt_manager.get_system_prompt()
        game_state_text = self.prompt_manager.format_game_state(game_state)
        api_info_text = self.prompt_manager.format_api_info(game_api_info)
        
        user_content = f"""
게임 상태:
{game_state_text}

사용 가능한 명령어:
{api_info_text}

사용자 요청: {user_prompt}
"""
        
        return [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_content)
        ]
```

### 3. 프롬프트 관리 (game/prompt_manager.py)

```python
class PromptManager:
    def get_system_prompt(self) -> str:
        """게임 에이전트 시스템 프롬프트"""
        return """
당신은 게임 플레이어입니다. 사용자의 자연어 명령을 게임 API 명령어로 변환하세요.

규칙:
1. 응답은 반드시 JSON 형태여야 합니다
2. "plan": 계획 설명, "script": 명령어 배열
3. 명령어는 한 줄에 하나씩, 순서대로 실행됩니다
4. 다른 설명이나 마크다운은 포함하지 마세요

예시:
{"plan": "북쪽으로 이동 후 문 열기", "script": ["move_north()", "open_door()"]}
"""
    
    def format_game_state(self, game_state: GameState) -> str:
        """게임 상태를 텍스트로 변환"""
        return f"""
플레이어 위치: {game_state.player_position}
맵 정보: {game_state.map_layout}
목표: {game_state.objectives}
"""
    
    def format_api_info(self, api_info: dict) -> str:
        """API 정보를 텍스트로 변환"""
        commands = api_info.get("commands", [])
        return "\n".join([f"- {cmd}" for cmd in commands])
```

### 4. 에피소드 서비스 (episode/episode_service.py)

```python
import uuid
from typing import Dict
from .episode_schema import Episode, Turn, EpisodeCreateRequest

class EpisodeService:
    def __init__(self):
        self.episodes: Dict[str, Episode] = {}
    
    async def create_episode(self, request: EpisodeCreateRequest) -> str:
        """새 게임 세션 생성"""
        episode_id = str(uuid.uuid4())
        episode = Episode(
            user_prompt=request.user_prompt,
            initial_game_state=request.initial_game_state,
            turns=[],
            execution_time=-1,
            provider="gemini-text"
        )
        self.episodes[episode_id] = episode
        return episode_id
    
    async def add_turn(self, episode_id: str, turn: Turn):
        """턴 추가"""
        if episode_id in self.episodes:
            self.episodes[episode_id].turns.append(turn)
    
    async def get_episode(self, episode_id: str) -> Episode:
        """에피소드 조회"""
        if episode_id not in self.episodes:
            raise Exception("에피소드를 찾을 수 없습니다")
        return self.episodes[episode_id]
```

### 5. JSON 파서 (utils/json_parser.py)

```python
import json
import re

def preprocess_json(response: str) -> str:
    """LLM 응답에서 JSON 추출"""
    # ```json {...} ``` 형태에서 JSON만 추출
    json_match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
    if json_match:
        return json_match.group(1)
    
    # { ... } 형태 직접 추출
    json_match = re.search(r'\{.*\}', response, re.DOTALL)
    if json_match:
        return json_match.group(0)
    
    return response

def safe_json_parse(json_str: str) -> dict:
    """안전한 JSON 파싱"""
    try:
        cleaned = preprocess_json(json_str)
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise Exception(f"JSON 파싱 실패: {str(e)}")
```

## 데이터 모델 (스키마)

### game/game_schema.py
```python
from pydantic import BaseModel
from typing import List, Dict, Any

class GameState(BaseModel):
    player_position: Dict[str, float]
    map_layout: Dict[str, Any]
    objectives: List[Dict[str, Any]]
    game_objects: List[Dict[str, Any]]

class GameRequest(BaseModel):
    user_prompt: str
    game_state: GameState
    game_api_info: Dict[str, Any]

class GameResponse(BaseModel):
    plan: str
    script: List[str]
    execution_time: float
    model_used: str
```

### episode/episode_schema.py
```python
from pydantic import BaseModel
from typing import List, Dict, Any

class Turn(BaseModel):
    turn_no: int = 0
    plan: str = ""
    script: List[str] = []
    game_state: Dict[str, Any] = {}
    created_at: str = ""

class Episode(BaseModel):
    user_prompt: str = ""
    initial_game_state: Dict[str, Any] = {}
    turns: List[Turn] = []
    execution_time: float = -1
    provider: str = ""

class EpisodeCreateRequest(BaseModel):
    user_prompt: str
    initial_game_state: Dict[str, Any]

class EpisodeResponse(BaseModel):
    episode_id: str
    status: str
    message: str
```

## 실제 사용 예시

### 요청 예시
```json
POST /llm/game/execute
{
  "user_prompt": "빨간 문으로 가줘",
  "game_state": {
    "player_position": {"x": 1, "y": 1},
    "map_layout": {"width": 10, "height": 10},
    "objectives": [{"type": "door", "color": "red", "position": {"x": 5, "y": 3}}],
    "game_objects": []
  },
  "game_api_info": {
    "commands": ["move_north()", "move_south()", "move_east()", "move_west()", "open_door()"]
  }
}
```

### 응답 예시
```json
{
  "plan": "동쪽으로 4칸, 북쪽으로 2칸 이동하여 빨간 문에 도달",
  "script": ["move_east()", "move_east()", "move_east()", "move_east()", "move_north()", "move_north()"],
  "execution_time": 1.2,
  "model_used": "gemini-2.0-flash-lite"
}
```

## 구현 순서

### Phase 1: 핵심 기능
1. `game_schema.py` - 데이터 모델 정의
2. `prompt_manager.py` - 프롬프트 관리
3. `json_parser.py` - JSON 파싱 유틸
4. `game_service.py` - 핵심 게임 로직
5. `controller.py` - API 엔드포인트 추가

### Phase 2: 에피소드 관리
1. `episode_schema.py` - 에피소드 모델
2. `episode_service.py` - 에피소드 관리
3. 에피소드 관련 API 엔드포인트

### Phase 3: 고도화
1. 로깅 시스템
2. 에러 처리 강화
3. 성능 최적화

## 주요 특징

- **기존 코드 보존**: LLMService, schema.py 기존 기능 유지
- **SAM API 재사용**: 기존 SOONSOON API 연동 그대로 사용
- **모듈화 설계**: 각 기능별로 독립적인 모듈
- **확장 가능**: 새로운 게임 타입 쉽게 추가 가능

## 성능 목표

- LLM 응답 시간: < 3초
- JSON 파싱: < 10ms
- 에피소드 저장: < 50ms
- 동시 요청 처리: 5개

이 PRD를 따라 구현하면 기존 시스템을 건드리지 않고 게임 기능을 안전하게 추가할 수 있습니다.