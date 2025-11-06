# LangGraph 마이그레이션 PRD

## 📋 개요

현재 단순한 SAM API 호출 방식을 LangGraph 워크플로우 기반으로 전환하여 복잡한 게임 로직을 체계적으로 처리할 수 있도록 개선합니다.

## 🎯 목표

1. **워크플로우 기반 처리**: 단계별 명확한 로직 분리
2. **확장성 확보**: 새로운 게임 기능 쉽게 추가 가능
3. **디버깅 개선**: 각 단계별 상태 추적 가능
4. **SAM API 유지**: 기존 LLM API 호출 방식 그대로 사용

## 🔄 현재 vs 목표 아키텍처

### 현재 방식 (단순 호출)
```
Unity Request → FastAPI → SAM API → JSON 파싱 → Unity Response
```

### 목표 방식 (LangGraph 워크플로우)
```
Unity Request → LangGraph Workflow → Unity Response
                    ↓
    [프롬프트 준비] → [SAM API 호출] → [응답 파싱] → [출력 포맷팅]
```

## 📁 파일 구조 변경 계획

### Phase 1: 기본 구조 준비
```
llm/
├── service.py              # 기존 + LangGraph 워크플로우 추가
├── controller.py           # 기존 + LangGraph 호출로 변경
├── schema.py              # 기존 유지
├── workflows/             # 새로 생성
│   ├── __init__.py
│   ├── game_workflow.py   # 게임 전용 워크플로우
│   └── nodes/             # 워크플로우 노드들
│       ├── __init__.py
│       ├── prompt_node.py
│       ├── sam_api_node.py
│       ├── parser_node.py
│       └── formatter_node.py
└── states/                # 새로 생성
    ├── __init__.py
    └── game_state.py      # 워크플로우 상태 정의
```

## 🚀 단계별 마이그레이션 계획

### Phase 1: 기본 LangGraph 구조 생성 (1-2일)

#### 1.1 의존성 추가
```bash
# requirements.txt에 추가
langgraph==0.0.69
langchain-core==0.1.52
```

#### 1.2 상태 정의 생성
**파일**: `llm/states/game_state.py`
```python
from typing import TypedDict, Optional

class GameWorkflowState(TypedDict):
    # 입력
    user_prompt: str
    game_context: str
    model_id: str
    
    # 중간 처리
    formatted_prompt: str
    sam_response: str
    parsed_data: dict
    
    # 출력
    final_script: str
    execution_time: float
    error_message: Optional[str]
```

#### 1.3 기본 노드 구현
**파일**: `llm/workflows/nodes/prompt_node.py`
```python
from ..states.game_state import GameWorkflowState

def prepare_prompt_node(state: GameWorkflowState) -> GameWorkflowState:
    """프롬프트 구성 노드"""
    # 시스템 프롬프트 + 게임 컨텍스트 조합
    # 기존 get_system_prompt() 재사용
```

**파일**: `llm/workflows/nodes/sam_api_node.py`
```python
async def call_sam_api_node(state: GameWorkflowState) -> GameWorkflowState:
    """SAM API 호출 노드"""
    # 기존 generate_text() 로직 재사용
    # requests.post() 방식 유지
```

### Phase 2: 워크플로우 구성 (2-3일)

#### 2.1 메인 워크플로우 생성
**파일**: `llm/workflows/game_workflow.py`
```python
from langgraph.graph import StateGraph, END
from .nodes.prompt_node import prepare_prompt_node
from .nodes.sam_api_node import call_sam_api_node
from .nodes.parser_node import parse_response_node
from .nodes.formatter_node import format_output_node

def create_game_workflow():
    workflow = StateGraph(GameWorkflowState)
    
    # 노드 추가
    workflow.add_node("prepare_prompt", prepare_prompt_node)
    workflow.add_node("call_sam_api", call_sam_api_node)
    workflow.add_node("parse_response", parse_response_node)
    workflow.add_node("format_output", format_output_node)
    
    # 플로우 연결
    workflow.set_entry_point("prepare_prompt")
    workflow.add_edge("prepare_prompt", "call_sam_api")
    workflow.add_edge("call_sam_api", "parse_response")
    workflow.add_edge("parse_response", "format_output")
    workflow.add_edge("format_output", END)
    
    return workflow.compile()
```

#### 2.2 서비스 레이어 통합
**파일**: `llm/service.py` 수정
```python
class LLMService:
    def __init__(self):
        # 기존 초기화 유지
        self.workflow = None
    
    def get_workflow(self):
        """워크플로우 지연 로딩"""
        if self.workflow is None:
            from .workflows.game_workflow import create_game_workflow
            self.workflow = create_game_workflow()
        return self.workflow
    
    async def process_with_langgraph(self, user_prompt: str, game_context: str) -> dict:
        """LangGraph 워크플로우 실행"""
        workflow = self.get_workflow()
        
        initial_state = GameWorkflowState(
            user_prompt=user_prompt,
            game_context=game_context,
            model_id="gemini-2.0-flash-lite",
            # 나머지 필드들 초기화
        )
        
        result = await workflow.ainvoke(initial_state)
        return result
```

### Phase 3: 컨트롤러 연동 (1일)

#### 3.1 컨트롤러 수정
**파일**: `llm/controller.py` 수정
```python
@router.post("/game-script", response_model=GameResponse)
async def generate_game_script(request: GameRequest):
    try:
        # 기존 프롬프트 구성 로직 유지
        message_content = build_game_context(request)
        
        # LangGraph 워크플로우 호출
        start_time = time.time()
        result = await llm_service.process_with_langgraph(
            user_prompt=request.user_prompt,
            game_context=message_content
        )
        process_time = time.time() - start_time
        
        # 응답 구성
        return GameResponse(
            process_llm_model=result.get("model_id"),
            process_time=process_time,
            script=result.get("final_script"),
            usageMetadata=result.get("usage_metadata")
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

### Phase 4: 고도화 및 확장 (3-4일)

#### 4.1 에러 처리 강화
```python
# 각 노드에서 에러 발생 시 처리 로직
def handle_error_node(state: GameWorkflowState) -> GameWorkflowState:
    """에러 처리 노드"""
    return {
        **state,
        "error_message": "처리 중 오류 발생",
        "final_script": "기본 스크립트"
    }

# 조건부 라우팅 추가
def should_retry(state: GameWorkflowState) -> str:
    """재시도 여부 판단"""
    if state.get("error_message"):
        return "handle_error"
    return "format_output"
```

#### 4.2 로깅 및 모니터링
```python
# 각 노드에서 실행 시간 및 상태 로깅
import logging

def log_node_execution(node_name: str, state: GameWorkflowState):
    logging.info(f"Node {node_name} executed", extra={
        "user_prompt": state["user_prompt"],
        "execution_time": time.time() - state.get("start_time", 0)
    })
```

#### 4.3 캐싱 시스템
```python
# 프롬프트 캐싱으로 성능 개선
from functools import lru_cache

@lru_cache(maxsize=100)
def get_cached_prompt(game_state_hash: str) -> str:
    """게임 상태 기반 프롬프트 캐싱"""
    pass
```

## 🔧 구현 세부사항

### 노드별 구현 가이드

#### 1. Prompt Node
```python
def prepare_prompt_node(state: GameWorkflowState) -> GameWorkflowState:
    """
    역할: 시스템 프롬프트 + 게임 컨텍스트 조합
    입력: user_prompt, game_context
    출력: formatted_prompt
    """
    system_prompt = get_system_prompt()
    api_info = get_game_api_info()
    
    formatted_prompt = f"{system_prompt}\n\n{api_info}\n\n{state['game_context']}"
    
    return {
        **state,
        "formatted_prompt": formatted_prompt
    }
```

#### 2. SAM API Node
```python
async def call_sam_api_node(state: GameWorkflowState) -> GameWorkflowState:
    """
    역할: SAM API 호출 (기존 방식 유지)
    입력: formatted_prompt, model_id
    출력: sam_response
    """
    # 기존 LLMService.generate_text() 로직 재사용
    llm_request = LLMRequest(
        messages=[LLMMessage(role="user", content=state["formatted_prompt"])],
        model_id=state["model_id"],
        provider="gemini-text"
    )
    
    # requests.post() 호출
    response = await call_sam_api(llm_request)
    
    return {
        **state,
        "sam_response": response.response,
        "usage_metadata": response.usageMetadata
    }
```

#### 3. Parser Node
```python
def parse_response_node(state: GameWorkflowState) -> GameWorkflowState:
    """
    역할: JSON 파싱 및 데이터 추출
    입력: sam_response
    출력: parsed_data
    """
    try:
        # 기존 _process_game_response() 로직 재사용
        response_text = state["sam_response"]
        
        # JSON 코드 블록 제거
        if '```json' in response_text:
            start = response_text.find('```json') + 7
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()
        
        parsed_data = json.loads(response_text)
        
        return {
            **state,
            "parsed_data": parsed_data
        }
    except Exception as e:
        return {
            **state,
            "error_message": f"파싱 실패: {str(e)}",
            "parsed_data": {}
        }
```

#### 4. Formatter Node
```python
def format_output_node(state: GameWorkflowState) -> GameWorkflowState:
    """
    역할: Unity 호환 형식으로 최종 변환
    입력: parsed_data
    출력: final_script
    """
    parsed_data = state["parsed_data"]
    
    # moves 필드가 있으면 script로 변환
    if "moves" in parsed_data:
        final_script = parsed_data["moves"]  # 또는 Lua 변환 로직
    else:
        final_script = parsed_data.get("script", "")
    
    return {
        **state,
        "final_script": final_script
    }
```

## 📊 마이그레이션 체크리스트

### Phase 1 완료 기준
- [ ] `requirements.txt`에 LangGraph 의존성 추가
- [ ] `GameWorkflowState` 정의 완료
- [ ] 4개 기본 노드 구현 완료
- [ ] 단위 테스트 작성

### Phase 2 완료 기준
- [ ] 워크플로우 그래프 구성 완료
- [ ] `LLMService`에 워크플로우 통합
- [ ] 기존 기능과 동일한 결과 출력 확인
- [ ] 통합 테스트 통과

### Phase 3 완료 기준
- [ ] 컨트롤러에서 LangGraph 호출 적용
- [ ] API 응답 형식 기존과 동일 확인
- [ ] 성능 테스트 (기존 대비 2배 이내)

### Phase 4 완료 기준
- [ ] 에러 처리 로직 추가
- [ ] 로깅 시스템 구축
- [ ] 캐싱 시스템 적용
- [ ] 문서화 완료

## 🚨 주의사항

### 기존 기능 보존
- **SAM API 호출 방식 유지**: `requests.post()` 그대로 사용
- **응답 형식 동일**: Unity에서 기대하는 형식 유지
- **기존 엔드포인트 유지**: `/llm/game-script` 변경 없음

### 성능 고려사항
- **워크플로우 오버헤드**: 기존 대비 10-20% 성능 저하 예상
- **메모리 사용량**: 상태 관리로 인한 메모리 증가
- **초기화 시간**: 워크플로우 컴파일 시간 고려

### 롤백 계획
- **기존 코드 백업**: 각 Phase별 브랜치 생성
- **점진적 적용**: 새 엔드포인트로 먼저 테스트
- **A/B 테스트**: 기존 방식과 병행 운영

## 📈 기대 효과

### 단기 효과 (1-2주)
- **코드 구조화**: 각 단계별 명확한 역할 분리
- **디버깅 개선**: 워크플로우 상태 추적 가능
- **테스트 용이성**: 노드별 단위 테스트 가능

### 중장기 효과 (1-3개월)
- **확장성**: 새로운 게임 로직 쉽게 추가
- **유지보수성**: 모듈화된 구조로 수정 용이
- **모니터링**: 각 단계별 성능 측정 가능

## 🎯 성공 지표

- **기능 동일성**: 기존 API와 100% 동일한 결과
- **성능**: 응답 시간 기존 대비 150% 이내
- **안정성**: 에러율 기존과 동일 수준
- **확장성**: 새 기능 추가 시간 50% 단축

이 PRD를 따라 단계적으로 진행하면 안전하고 체계적으로 LangGraph를 도입할 수 있습니다.