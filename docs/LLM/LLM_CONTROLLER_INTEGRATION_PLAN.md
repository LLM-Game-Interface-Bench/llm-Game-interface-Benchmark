# LLM Controller `/game-script` 통합 계획

## 현재 상황 분석

### 기존 LLM Controller의 `/game-script` 엔드포인트
동료가 이미 완벽한 게임 스크립트 생성 API를 구현해놨습니다:

#### 주요 특징
1. **완전한 프롬프트 시스템**: `get_system_prompt()` + `get_game_api_info()` + `get_game_state_info()`
2. **게임 상태 통합**: 맵 정보, 인코딩, 데이터, API 명령어 모두 포함
3. **구조화된 응답 처리**: JSON 파싱 → script 필드 추출
4. **검증 로직**: `GameStateService.validate_game_request()`

#### API 명세
```http
POST /llm/game-script
Content-Type: application/json

{
    "rule_prompt": "optional rule prompt",
    "user_prompt": "Move to the goal",
    "game_state": {
        "map": {
            "width": 41,
            "height": 21,
            "layers": 1,
            "encoding": {"Empty": 0, "Wall": 1, "Player": 2, "Goal": 3},
            "data": [[[...]]]
        },
        "api": ["Game.Player:MoveUp()", "Game.Player:MoveDown()", ...]
    },
    "target_llm_model": "gemini-2.0-flash-lite"
}
```

**응답:**
```json
{
    "process_llm_model": "gemini-2.0-flash-lite",
    "process_time": 1.234,
    "script": "Game.Player:MoveRight();\nGame.Player:MoveDown();"
}
```

## Episode Service 리팩토링 계획

### 1. 기존 복잡한 로직 제거
현재 Episode Service의 모든 프롬프트 구성 로직을 제거하고 LLM Controller 활용

### 2. 새로운 Episode Service 구조

#### 2.1 스키마 수정 (`episode/schema.py`)

```python
# 기존 스키마 유지하되 내부 로직만 변경
class EpisodeGenerateRequest(BaseModel):
    target_llm_model: Optional[str] = None

class EpisodeGenerateScriptsRequest(BaseModel):
    prompts: List[str]
    target_llm_model: Optional[str] = None

# GamePlan 스키마 확장
class GamePlan(BaseModel):
    prompt: str
    script: str
    process_time: float
    process_model_id: str
    # 추가 필드
    plan: Optional[str] = None  # LLM이 생성한 계획 설명
```

#### 2.2 서비스 로직 대폭 간소화 (`episode/service.py`)

```python
from common.schemas.game_request import GameRequest
from common.schemas.game_response import GameResponse
import httpx

class EpisodeService:
    async def generate_prompts(self, request: EpisodeGenerateRequest) -> EpisodeGenerateResponse:
        """8001 포트에서 게임 상태를 가져와 프롬프트 10개 생성"""
        try:
            # 게임 상태 가져오기
            game_state = await self._get_game_state()
            
            # 프롬프트 생성을 위한 특별한 요청
            prompt_generation_request = GameRequest(
                user_prompt="Based on this game situation, generate 10 different natural language commands that a player might use to navigate and complete objectives. Each command should be a simple, actionable instruction. Return only the commands, one per line, without numbers or formatting.",
                game_state=game_state,
                target_llm_model=request.target_llm_model
            )
            
            # LLM Controller 호출
            response = await self._call_llm_game_script(prompt_generation_request)
            
            # 응답에서 프롬프트 리스트 추출
            generated_prompts = self._parse_prompts_from_script(response.script)
            
            return EpisodeGenerateResponse(generated_prompts=generated_prompts)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"프롬프트 생성 실패: {str(e)}")

    async def generate_scripts_from_prompts(self, request: EpisodeGenerateScriptsRequest) -> EpisodeGenerateScriptsResponse:
        """각 프롬프트에 대해 LLM Controller의 /game-script 호출"""
        start_time = time.time()
        
        try:
            game_state = await self._get_game_state()
            game_plans = []
            
            for prompt in request.prompts:
                script_start_time = time.time()
                
                # GameRequest 생성
                game_request = GameRequest(
                    user_prompt=prompt,
                    game_state=game_state,
                    target_llm_model=request.target_llm_model
                )
                
                # LLM Controller 호출
                response = await self._call_llm_game_script(game_request)
                
                script_process_time = time.time() - script_start_time
                
                game_plan = GamePlan(
                    prompt=prompt,
                    script=response.script,
                    process_time=script_process_time,
                    process_model_id=response.process_llm_model
                )
                game_plans.append(game_plan)
            
            total_generation_time = time.time() - start_time
            
            return EpisodeGenerateScriptsResponse(
                game_plans=game_plans,
                total_generation_time=total_generation_time,
                game_context="Generated using LLM game-script endpoint"
            )
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"스크립트 생성 실패: {str(e)}")

    async def _get_game_state(self) -> GameState:
        """8001 포트에서 게임 상태 가져오기"""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{TEST_SERVER_URL}/game_state")
            response.raise_for_status()
            game_data = response.json()["game_state"]
            
            # GameState 객체로 변환
            from common.schemas.game_request import GameState, MapData
            
            map_data = MapData(**game_data["map"])
            return GameState(map=map_data, api=game_data["api"])

    async def _call_llm_game_script(self, game_request: GameRequest) -> GameResponse:
        """LLM Controller의 /game-script 엔드포인트 호출"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8000/llm/game-script",  # 내부 호출
                json=game_request.model_dump(),
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return GameResponse(**response.json())

    def _parse_prompts_from_script(self, script: str) -> List[str]:
        """스크립트에서 프롬프트 리스트 추출 (간단한 파싱)"""
        if not script:
            return ["Move to the goal", "Explore the area", "Find the exit"]
        
        # 줄바꿈으로 분리하고 정리
        lines = [line.strip() for line in script.split('\n') if line.strip()]
        
        # 최대 10개까지만
        return lines[:10] if lines else ["Move to the goal"]
```

### 3. API 엔드포인트 (변경 없음)

#### 3.1 프롬프트 생성
```http
POST /episodes/generate
{
    "target_llm_model": "gemini-2.0-flash-lite"
}
```

#### 3.2 스크립트 생성
```http
POST /episodes/generate-scripts
{
    "prompts": ["Move to the goal", "Find the upstairs"],
    "target_llm_model": "gemini-2.0-flash-lite"
}
```

### 4. 통합의 장점

#### 4.1 코드 중복 제거
- Episode Service의 복잡한 프롬프트 구성 로직 제거
- LLM Controller의 검증된 로직 재사용

#### 4.2 일관성 보장
- 모든 게임 스크립트 생성이 동일한 프롬프트 시스템 사용
- 동일한 응답 처리 파이프라인

#### 4.3 유지보수성
- 게임 로직 변경 시 LLM Controller만 수정
- 프롬프트 개선이 모든 기능에 자동 적용

#### 4.4 성능
- 최적화된 프롬프트 캐싱 활용
- 구조화된 응답 처리

### 5. 마이그레이션 단계

#### Phase 1: 내부 호출 구조 구현
1. `_call_llm_game_script()` 메서드 구현
2. `_get_game_state()` 메서드 GameState 객체 반환하도록 수정
3. 기존 복잡한 프롬프트 로직 제거

#### Phase 2: 응답 처리 개선
1. LLM Controller 응답 파싱 로직 추가
2. 에러 핸들링 개선
3. 로깅 추가

#### Phase 3: 최적화
1. 불필요한 의존성 제거
2. 성능 모니터링
3. 테스트 케이스 추가

## 핵심 변경사항 요약

### Before (현재)
```python
# Episode Service에서 직접 프롬프트 구성
message_content = f"{RULE_PROMPT}\n\n"
message_content += "Map Information: ..."
# 복잡한 프롬프트 구성 로직 (50+ 줄)
```

### After (변경 후)
```python
# LLM Controller 활용
game_request = GameRequest(user_prompt=prompt, game_state=game_state)
response = await self._call_llm_game_script(game_request)
# 간단한 응답 처리 (5줄)
```

## 결론

기존 LLM Controller의 `/game-script` 엔드포인트는 이미 완벽한 게임 스크립트 생성 시스템입니다. Episode Service를 이 검증된 시스템을 활용하도록 리팩토링하면:

1. **코드 복잡도 대폭 감소** (200+ 줄 → 50줄)
2. **일관성 보장** (동일한 프롬프트 시스템)
3. **유지보수성 향상** (중앙화된 게임 로직)
4. **성능 개선** (최적화된 프롬프트 처리)

이는 마이크로서비스 아키텍처의 모범 사례로, 각 서비스가 자신의 전문 영역에 집중하면서 서로 협력하는 구조입니다.