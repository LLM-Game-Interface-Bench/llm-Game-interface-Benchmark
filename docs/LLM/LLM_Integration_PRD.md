# LLM Integration PRD - FastAPI 마이크로서비스

## 개요

FastAPI 기반 마이크로서비스에서 LLM(Large Language Model) 통합을 위한 제품 요구사항 문서입니다. 현재 구현된 기본 LLM 서비스를 확장하여 게임 인터페이스 및 고급 기능을 지원합니다.

## 현재 구현 상태

### 기존 구조
```
llm/
├── __init__.py
├── controller.py      # 기본 API 엔드포인트
├── service.py         # SOONSOON API 클라이언트
├── schema.py          # 기본 요청/응답 모델
└── LLM_SIMPLE_PLAN.md
```

### 구현된 기능
- ✅ SOONSOON API 연동
- ✅ 간단한 채팅 (`/llm/chat`)
- ✅ 텍스트 생성 (`/llm/generate`)
- ✅ 헬스체크 (`/llm/health`)

## 추가 구현 요구사항

### 1. 게임 인터페이스 모듈

#### 1.1 새로운 파일 구조
```
llm/
├── __init__.py
├── controller.py
├── service.py
├── schema.py
├── game/                    # 새로 추가
│   ├── __init__.py
│   ├── game_service.py      # 게임 LLM 서비스
│   ├── game_schema.py       # 게임 관련 스키마
│   ├── prompt_manager.py    # 시스템 프롬프트 관리
│   └── state_processor.py   # 게임 상태 처리
├── episode/                 # 새로 추가
│   ├── __init__.py
│   ├── episode_service.py   # 에피소드 기록 서비스
│   └── episode_schema.py    # 에피소드 스키마
└── utils/                   # 새로 추가
    ├── __init__.py
    ├── json_parser.py       # JSON 파싱 유틸
    └── logger.py            # 로깅 유틸
```

#### 1.2 게임 스키마 (`game/game_schema.py`)
```python
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

class GameState(BaseModel):
    player_position: Dict[str, float]
    map_layout: Dict[str, Any]
    objectives: List[Dict[str, Any]]
    game_objects: List[Dict[str, Any]]

class GameCommand(BaseModel):
    command: str
    parameters: Optional[Dict[str, Any]] = None

class GameScript(BaseModel):
    plan: str
    script: List[str]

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

#### 1.3 에피소드 스키마 (`episode/episode_schema.py`)
```python
from pydantic import BaseModel
from typing import List, Dict, Any
from datetime import datetime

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

### 2. 새로운 API 엔드포인트

#### 2.1 게임 관련 엔드포인트
```python
# controller.py에 추가
@router.post("/game/execute", response_model=GameResponse)
async def execute_game_command(request: GameRequest):
    """게임 명령 실행"""

@router.post("/game/ascii-state")
async def format_game_state_ascii(game_state: GameState):
    """게임 상태를 ASCII로 변환"""

@router.get("/game/prompts")
async def get_system_prompts():
    """시스템 프롬프트 조회"""
```

#### 2.2 에피소드 관리 엔드포인트
```python
@router.post("/episodes", response_model=EpisodeResponse)
async def create_episode(request: EpisodeCreateRequest):
    """새 에피소드 생성"""

@router.get("/episodes/{episode_id}")
async def get_episode(episode_id: str):
    """에피소드 조회"""

@router.post("/episodes/{episode_id}/turns")
async def add_turn(episode_id: str, turn: Turn):
    """에피소드에 턴 추가"""

@router.get("/episodes/{episode_id}/export")
async def export_episode(episode_id: str):
    """에피소드 JSON 내보내기"""
```

### 3. 핵심 서비스 구현

#### 3.1 게임 서비스 (`game/game_service.py`)
```python
class GameLLMService:
    def __init__(self):
        self.llm_service = LLMService()
        self.prompt_manager = PromptManager()
    
    async def execute_game_command(self, request: GameRequest) -> GameResponse:
        """게임 명령 실행"""
        
    async def format_game_state_ascii(self, game_state: GameState) -> str:
        """게임 상태를 ASCII로 변환"""
        
    def _build_game_prompt(self, user_prompt: str, game_state: GameState, 
                          game_api_info: Dict) -> List[LLMMessage]:
        """게임용 프롬프트 구성"""
```

#### 3.2 프롬프트 매니저 (`game/prompt_manager.py`)
```python
class PromptManager:
    def get_system_prompt(self) -> str:
        """게임 에이전트 시스템 프롬프트"""
        
    def get_game_api_info_template(self) -> str:
        """게임 API 정보 템플릿"""
        
    def get_game_state_template(self) -> str:
        """게임 상태 정보 템플릿"""
```

#### 3.3 에피소드 서비스 (`episode/episode_service.py`)
```python
class EpisodeService:
    def __init__(self):
        self.episodes: Dict[str, Episode] = {}
    
    async def create_episode(self, request: EpisodeCreateRequest) -> str:
        """새 에피소드 생성"""
        
    async def add_turn(self, episode_id: str, turn: Turn):
        """에피소드에 턴 추가"""
        
    async def get_episode(self, episode_id: str) -> Episode:
        """에피소드 조회"""
        
    async def export_episode(self, episode_id: str) -> Dict:
        """에피소드 JSON 내보내기"""
```

### 4. 유틸리티 모듈

#### 4.1 JSON 파서 (`utils/json_parser.py`)
```python
def preprocess_json(response: str) -> str:
    """LLM 응답에서 JSON 추출 및 전처리"""
    
def safe_json_parse(json_str: str) -> Dict:
    """안전한 JSON 파싱"""
```

#### 4.2 로거 (`utils/logger.py`)
```python
def setup_llm_logger() -> logging.Logger:
    """LLM 전용 로거 설정"""
    
def log_llm_request(request: Dict, response: Dict):
    """LLM 요청/응답 로깅"""
```

### 5. 환경 변수 확장

```env
# 기존
SOONSOON_API_KEY=your_api_key
SOONSOON_API_ADDRESS=https://api.soonsoon.ai

# 추가
LLM_DEFAULT_MODEL=gemini-2.0-flash-lite
LLM_TIMEOUT=30
LLM_MAX_RETRIES=3
EPISODE_STORAGE_PATH=./episodes
LLM_LOG_LEVEL=INFO
```

### 6. 데이터베이스 확장 (선택사항)

#### 6.1 에피소드 엔티티 확장
```python
# episode/entity.py 수정
class Episode(BaseEntity):
    # 기존 필드들...
    llm_model_used = Column(String)
    total_turns = Column(Integer, default=0)
    status = Column(String, default="active")  # active, completed, failed
```

#### 6.2 LLM 로그 엔티티 추가
```python
class LLMLog(BaseEntity):
    __tablename__ = "llm_logs"
    
    request_data = Column(JSON)
    response_data = Column(JSON)
    model_used = Column(String)
    execution_time = Column(Float)
    token_usage = Column(JSON)
    episode_id = Column(Integer, ForeignKey("episodes.id"))
```

## 구현 우선순위

### Phase 1 (필수)
1. 게임 스키마 정의
2. 기본 게임 서비스 구현
3. 프롬프트 매니저 구현
4. 게임 API 엔드포인트 추가

### Phase 2 (권장)
1. 에피소드 관리 시스템
2. ASCII 게임 상태 변환
3. JSON 파싱 유틸리티
4. 로깅 시스템

### Phase 3 (선택)
1. 데이터베이스 확장
2. 에피소드 내보내기/가져오기
3. 성능 모니터링
4. 캐싱 시스템

## 기술 요구사항

### 필수 의존성
```txt
# requirements.txt에 추가
aiofiles==23.2.1      # 파일 I/O
uuid==1.30             # 에피소드 ID 생성
```

### API 호환성
- 기존 LLM API 엔드포인트 유지
- SOONSOON API 연동 방식 유지
- FastAPI 표준 패턴 준수

### 성능 목표
- LLM 응답 시간: < 5초
- 에피소드 저장: < 100ms
- 동시 요청 처리: 10개

## 테스트 시나리오

### 기본 테스트
```bash
# 게임 명령 실행
POST /llm/game/execute
{
  "user_prompt": "move to the red door",
  "game_state": {...},
  "game_api_info": {...}
}

# 에피소드 생성
POST /llm/episodes
{
  "user_prompt": "complete the maze",
  "initial_game_state": {...}
}
```

### 통합 테스트
1. 에피소드 생성 → 게임 명령 실행 → 턴 추가 → 에피소드 내보내기
2. 다양한 게임 상태에서의 LLM 응답 검증
3. 에러 상황 처리 (API 실패, JSON 파싱 오류 등)

## 마이그레이션 가이드

### 기존 코드 영향도
- **영향 없음**: 기존 `/llm/chat`, `/llm/generate`, `/llm/health` 엔드포인트
- **확장**: `service.py`에 게임 관련 메서드 추가
- **새로 추가**: 게임 및 에피소드 관련 모든 기능

### 배포 전략
1. 새로운 모듈들을 단계적으로 추가
2. 기존 API 테스트 후 새 API 배포
3. 환경 변수 업데이트
4. 데이터베이스 마이그레이션 (필요시)

---

이 PRD는 현재 LLM 모듈을 게임 인터페이스로 확장하기 위한 로드맵을 제시합니다. 단계적 구현을 통해 기존 시스템의 안정성을 유지하면서 새로운 기능을 추가할 수 있습니다.