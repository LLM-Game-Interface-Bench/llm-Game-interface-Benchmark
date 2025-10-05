# 게임 상태 처리 구현 계획

## 개요
Web Demo Client와 FastAPI 서버 간의 게임 상태 전달을 위한 데이터 구조 및 서비스 구현 계획

## 구현 목표
- Web Demo API 명세 v1 기반 Request/Response 모델 구현
- 게임 상태 데이터 검증 및 변환 로직 구현
- LLM 모듈과의 연동 인터페이스 구현

## 구현 계획

### 1. 데이터 모델 생성 (`common/schemas/`)

#### `game_request.py`
```python
class MapData(BaseModel):
    width: int
    height: int
    layers: int
    encoding: Dict[str, int]
    data: List[List[List[int]]]  # 3차원 배열: [layer][row][col]

class GameState(BaseModel):
    map: MapData
    api: List[str]

class GameRequest(BaseModel):
    rule_prompt: Optional[str] = None
    user_prompt: str
    game_state: GameState
    target_llm_model: Optional[str] = None
```

#### `game_response.py`
```python
class GameResponse(BaseModel):
    process_llm_model: str
    process_time: float
    script: str
```

### 2. 게임 상태 처리 서비스 (`common/services/`)

#### `game_state_service.py`
- 게임 상태 구조체 검증
- 맵 데이터 3차원 배열 검증 (layers × height × width)
- 인코딩 딕셔너리 및 API 목록 처리
- LLM 컨텍스트 생성
- 에러 처리 및 로깅

### 3. LLM 모듈 연동 (`llm/`)

#### 기존 LLM 서비스 확장
- SAM API 호출 시 게임 컨텍스트 포함
- 프롬프트 템플릿 관리
- 응답 시간 측정

#### 새 엔드포인트 추가
- `POST /llm/game-script`: 게임 스크립트 생성

### 4. 데이터베이스 연동

#### Turn 엔티티 확장
- 게임 상태 저장 필드 추가
- 프롬프트-스크립트 쌍 저장

## 구현 순서

1. **데이터 모델 생성** - Request/Response 스키마 정의
2. **게임 상태 서비스** - 데이터 검증 및 변환 로직
3. **LLM 연동 서비스** - SAM API 호출 로직 확장
4. **API 엔드포인트** - 새 엔드포인트 구현
5. **데이터베이스 연동** - 데이터 저장 로직

## 파일 구조
```
common/
├── schemas/
│   ├── game_request.py
│   └── game_response.py
└── services/
    └── game_state_service.py

llm/
├── services/
│   └── game_llm_service.py  # 새로 생성 또는 기존 확장
└── routers/
    └── game_router.py       # 새 엔드포인트
```

## 주요 고려사항

- **게임 상태 구조**: 맵 데이터(width, height, layers, encoding, 3차원 data 배열)와 API 목록 처리
- **데이터 검증**: 3차원 배열 크기 일치성 검증 (layers × height × width)
- **에러 처리**: 잘못된 맵 구조, 배열 크기 불일치, LLM API 오류 등 예외 상황 처리
- **성능**: LLM 응답 시간 측정 및 최적화
- **확장성**: 새로운 LLM 모델 및 게임 타입 추가 시 쉬운 확장 가능