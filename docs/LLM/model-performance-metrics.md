# 게임 AI 모델 성능 지표 측정 가이드

## 개요

이 문서는 게임 AI 모델의 성능을 객관적으로 측정하고 비교하기 위한 지표와 측정 방법을 정의합니다. 각 지표는 모델의 다양한 측면을 평가하여 종합적인 성능 분석을 가능하게 합니다.

## 🎯 핵심 성능 지표

### 1. Task Success Rate (작업 성공률)

**정의**: 플레이어가 주어진 목표(골)에 성공적으로 도달한 비율

**중요도**: ⭐⭐⭐⭐⭐ (가장 중요)

**측정 방법**:
```python
def measure_success_rate(moves, initial_state, goal_position):
    """
    게임 시뮬레이션을 통해 최종 위치가 목표와 일치하는지 확인
    """
    final_position = simulate_game(moves, initial_state)
    success = (final_position == goal_position)
    return success

# 집계 방법
success_rate = successful_episodes / total_episodes * 100
```

**저장 데이터**:
- `success`: BOOLEAN (성공/실패)
- `final_position`: JSON (최종 도달 위치)
- `goal_position`: JSON (목표 위치)

---

### 2. Path Efficiency (경로 효율성)

**정의**: 최적 경로 대비 실제 사용한 경로의 효율성

**중요도**: ⭐⭐⭐⭐

**측정 방법**:
```python
def calculate_efficiency(actual_moves, start_pos, goal_pos, game_map):
    """
    A* 알고리즘으로 최적 경로를 계산하고 실제 경로와 비교
    """
    optimal_path = a_star_pathfinding(start_pos, goal_pos, game_map)
    optimal_steps = len(optimal_path)
    actual_steps = len(actual_moves)
    
    if actual_steps == 0:
        return 0
    
    efficiency = optimal_steps / actual_steps
    return min(efficiency, 1.0)  # 1.0을 초과하지 않도록 제한
```

**해석**:
- `1.0`: 완벽한 최적 경로
- `0.5`: 최적 경로의 2배 길이
- `0.0`: 목표에 도달하지 못함

**저장 데이터**:
- `optimal_steps`: INTEGER (최적 경로 스텝 수)
- `actual_steps`: INTEGER (실제 사용 스텝 수)
- `path_efficiency`: FLOAT (효율성 점수)

---

### 3. Response Time (응답 시간)

**정의**: LLM API 호출부터 응답 수신까지의 시간

**중요도**: ⭐⭐⭐

**측정 방법**:
```python
# controller.py에서 이미 구현됨
start_time = time.time()
llm_response = await llm_service.generate_text(llm_request)
process_time = time.time() - start_time
```

**분석 기준**:
- `< 1초`: 우수
- `1-3초`: 양호
- `3-5초`: 보통
- `> 5초`: 개선 필요

**저장 데이터**:
- `response_time`: FLOAT (초 단위)

## 📊 추가 분석 지표

### 4. Syntax Accuracy (구문 정확성)

**정의**: LLM 응답의 형식적 정확성

**중요도**: ⭐⭐⭐⭐

**측정 방법**:
```python
def measure_syntax_accuracy(llm_response):
    """
    JSON 파싱 가능성과 필수 필드 존재 여부 확인
    """
    try:
        # JSON 파싱 테스트
        parsed = json.loads(llm_response)
        
        # 필수 필드 확인
        has_required_fields = 'plan' in parsed and 'moves' in parsed
        
        # 유효한 명령어 체크 (R, L, U, D만 허용)
        moves = parsed.get('moves', '')
        valid_moves = all(c in 'RLUD' for c in moves) if moves else False
        
        # 마크다운 블록 사용 여부 (금지된 형식)
        has_markdown = '```' in llm_response
        
        return {
            'json_valid': True,
            'has_required_fields': has_required_fields,
            'moves_valid': valid_moves,
            'no_markdown': not has_markdown,
            'syntax_score': calculate_syntax_score(parsed)
        }
    except json.JSONDecodeError:
        return {
            'json_valid': False,
            'has_required_fields': False,
            'moves_valid': False,
            'no_markdown': '```' not in llm_response,
            'syntax_score': 0.0
        }

def calculate_syntax_score(parsed_json):
    """
    구문 정확성 종합 점수 계산 (0.0 ~ 1.0)
    """
    score = 0.0
    
    # JSON 파싱 성공: +0.3
    score += 0.3
    
    # 필수 필드 존재: +0.3
    if 'plan' in parsed_json and 'moves' in parsed_json:
        score += 0.3
    
    # 유효한 moves: +0.2
    moves = parsed_json.get('moves', '')
    if moves and all(c in 'RLUD' for c in moves):
        score += 0.2
    
    # plan 필드 내용 존재: +0.2
    if parsed_json.get('plan', '').strip():
        score += 0.2
    
    return score
```

**저장 데이터**:
- `json_valid`: BOOLEAN
- `has_required_fields`: BOOLEAN
- `moves_valid`: BOOLEAN
- `no_markdown`: BOOLEAN
- `syntax_score`: FLOAT (0.0 ~ 1.0)

---

### 5. Layer Transition Success (레이어 전환 성공률)

**정의**: 멀티레이어 맵에서 계단을 통한 층간 이동 성공률

**중요도**: ⭐⭐⭐

**측정 방법**:
```python
def measure_layer_transition_success(moves, game_state):
    """
    레이어 전환이 필요한 경우 성공적으로 수행했는지 확인
    """
    player_layer = find_player_layer(game_state)
    goal_layer = find_goal_layer(game_state)
    
    # 같은 레이어면 전환 불필요
    if player_layer == goal_layer:
        return {'transition_needed': False, 'success': True}
    
    # 시뮬레이션으로 레이어 전환 추적
    simulation_result = simulate_with_layer_tracking(moves, game_state)
    
    return {
        'transition_needed': True,
        'success': simulation_result['final_layer'] == goal_layer,
        'transitions_made': simulation_result['layer_changes'],
        'correct_stair_usage': simulation_result['used_correct_stairs']
    }

def find_player_layer(game_state):
    """게임 상태에서 플레이어가 위치한 레이어 찾기"""
    for layer_idx, layer in enumerate(game_state['map']['data']):
        for row in layer:
            if 1 in row:  # player encoding = 1
                return layer_idx
    return 0

def find_goal_layer(game_state):
    """게임 상태에서 목표가 위치한 레이어 찾기"""
    for layer_idx, layer in enumerate(game_state['map']['data']):
        for row in layer:
            if 5 in row:  # goal encoding = 5
                return layer_idx
    return 0
```

**저장 데이터**:
- `transition_needed`: BOOLEAN
- `layer_transition_success`: BOOLEAN
- `transitions_made`: INTEGER
- `correct_stair_usage`: BOOLEAN

---

### 6. Cost Efficiency (비용 효율성)

**정의**: 토큰 사용량 대비 성능 효율성

**중요도**: ⭐⭐⭐

**측정 방법**:
```python
def calculate_cost_efficiency(llm_response, success):
    """
    토큰 사용량과 비용을 기반으로 효율성 계산
    """
    usage_metadata = llm_response.usageMetadata or {}
    input_tokens = usage_metadata.get('inputTokens', 0)
    output_tokens = usage_metadata.get('outputTokens', 0)
    total_tokens = input_tokens + output_tokens
    
    # 모델별 토큰 비용 (USD per 1K tokens)
    model_costs = {
        'gemini-2.0-flash-lite': 0.0001,
        'gpt-4': 0.03,
        'claude-3': 0.015
    }
    
    cost_per_token = model_costs.get(llm_response.model_id, 0.001)
    total_cost = (total_tokens / 1000) * cost_per_token
    
    # 성공 시에만 효율성 계산
    if success and total_cost > 0:
        efficiency = 1 / total_cost  # 비용이 낮을수록 효율성 높음
    else:
        efficiency = 0
    
    return {
        'input_tokens': input_tokens,
        'output_tokens': output_tokens,
        'total_tokens': total_tokens,
        'total_cost': total_cost,
        'cost_efficiency': efficiency
    }
```

**저장 데이터**:
- `input_tokens`: INTEGER
- `output_tokens`: INTEGER
- `total_tokens`: INTEGER
- `total_cost`: DECIMAL
- `cost_efficiency`: FLOAT

## 🔍 세부 분석 지표

### 7. Error Pattern Analysis (오류 패턴 분석)

**정의**: 게임 플레이 중 발생하는 다양한 오류 패턴 분석

**중요도**: ⭐⭐

**측정 방법**:
```python
def analyze_error_patterns(moves, game_state):
    """
    상세한 게임 시뮬레이션을 통한 오류 패턴 분석
    """
    simulation = detailed_simulation_with_error_tracking(moves, game_state)
    
    return {
        'wall_collisions': count_wall_collisions(simulation),
        'invalid_moves': count_invalid_moves(simulation),
        'stuck_loops': detect_movement_loops(moves),
        'unnecessary_moves': count_redundant_moves(moves, simulation),
        'backtracking': detect_backtracking(moves),
        'timeout_risk': len(moves) > 100  # 너무 긴 경로
    }

def count_wall_collisions(simulation):
    """벽 충돌 횟수 계산"""
    return sum(1 for step in simulation['steps'] if step['collision'])

def detect_movement_loops(moves):
    """반복적인 움직임 패턴 감지 (예: RLRL...)"""
    loop_count = 0
    for i in range(len(moves) - 3):
        # 2글자 패턴이 연속으로 반복되는지 확인
        if moves[i:i+2] == moves[i+2:i+4]:
            loop_count += 1
    return loop_count

def detect_backtracking(moves):
    """되돌아가는 움직임 감지 (예: RL, UD)"""
    opposite_moves = {'R': 'L', 'L': 'R', 'U': 'D', 'D': 'U'}
    backtrack_count = 0
    
    for i in range(len(moves) - 1):
        if moves[i+1] == opposite_moves.get(moves[i]):
            backtrack_count += 1
    
    return backtrack_count

def count_redundant_moves(moves, simulation):
    """불필요한 움직임 계산"""
    visited_positions = set()
    redundant_count = 0
    
    for step in simulation['steps']:
        pos = (step['position']['x'], step['position']['y'], step['layer'])
        if pos in visited_positions:
            redundant_count += 1
        visited_positions.add(pos)
    
    return redundant_count
```

**저장 데이터**:
- `wall_collisions`: INTEGER
- `invalid_moves`: INTEGER
- `stuck_loops`: INTEGER
- `unnecessary_moves`: INTEGER
- `backtracking`: INTEGER
- `timeout_risk`: BOOLEAN

## 📋 데이터베이스 스키마

### episode_metrics 테이블
```sql
CREATE TABLE episode_metrics (
    -- 기본 정보
    id SERIAL PRIMARY KEY,
    episode_id UUID NOT NULL,
    model_name VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 핵심 지표
    success BOOLEAN NOT NULL,
    final_position JSON,
    goal_position JSON,
    optimal_steps INTEGER,
    actual_steps INTEGER,
    path_efficiency FLOAT,
    response_time FLOAT NOT NULL,
    
    -- 구문 정확성
    json_valid BOOLEAN NOT NULL,
    has_required_fields BOOLEAN NOT NULL,
    moves_valid BOOLEAN NOT NULL,
    no_markdown BOOLEAN NOT NULL,
    syntax_score FLOAT,
    
    -- 레이어 전환
    transition_needed BOOLEAN,
    layer_transition_success BOOLEAN,
    transitions_made INTEGER,
    correct_stair_usage BOOLEAN,
    
    -- 비용 효율성
    input_tokens INTEGER,
    output_tokens INTEGER,
    total_tokens INTEGER,
    total_cost DECIMAL(10,6),
    cost_efficiency FLOAT,
    
    -- 오류 패턴
    wall_collisions INTEGER,
    invalid_moves INTEGER,
    stuck_loops INTEGER,
    unnecessary_moves INTEGER,
    backtracking INTEGER,
    timeout_risk BOOLEAN,
    
    -- 원본 데이터
    raw_request JSON,
    raw_response JSON
);

-- 인덱스 생성
CREATE INDEX idx_episode_metrics_model ON episode_metrics(model_name);
CREATE INDEX idx_episode_metrics_created_at ON episode_metrics(created_at);
CREATE INDEX idx_episode_metrics_success ON episode_metrics(success);
```

## 📈 성능 분석 쿼리 예시

### 모델별 종합 성능 비교
```sql
SELECT 
    model_name,
    COUNT(*) as total_episodes,
    AVG(CASE WHEN success THEN 1.0 ELSE 0.0 END) * 100 as success_rate,
    AVG(path_efficiency) as avg_efficiency,
    AVG(response_time) as avg_response_time,
    AVG(syntax_score) as avg_syntax_score,
    AVG(total_cost) as avg_cost
FROM episode_metrics 
WHERE created_at >= NOW() - INTERVAL '7 days'
GROUP BY model_name
ORDER BY success_rate DESC;
```

### 시간대별 성능 트렌드
```sql
SELECT 
    DATE_TRUNC('hour', created_at) as hour,
    model_name,
    AVG(CASE WHEN success THEN 1.0 ELSE 0.0 END) * 100 as success_rate,
    AVG(response_time) as avg_response_time
FROM episode_metrics 
WHERE created_at >= NOW() - INTERVAL '24 hours'
GROUP BY hour, model_name
ORDER BY hour, model_name;
```

### 오류 패턴 분석
```sql
SELECT 
    model_name,
    AVG(wall_collisions) as avg_wall_collisions,
    AVG(stuck_loops) as avg_stuck_loops,
    AVG(backtracking) as avg_backtracking,
    SUM(CASE WHEN timeout_risk THEN 1 ELSE 0 END) as timeout_episodes
FROM episode_metrics 
WHERE success = false
GROUP BY model_name;
```

## 🎯 성능 평가 기준

### 종합 점수 계산
```python
def calculate_overall_score(metrics):
    """
    각 지표를 가중평균하여 종합 점수 계산 (0-100점)
    """
    weights = {
        'success_rate': 0.4,      # 40% - 가장 중요
        'path_efficiency': 0.2,   # 20%
        'syntax_score': 0.15,     # 15%
        'response_time_score': 0.1, # 10%
        'cost_efficiency_score': 0.1, # 10%
        'error_penalty': -0.05    # 5% 감점
    }
    
    # 응답 시간 점수 (5초 기준으로 정규화)
    response_time_score = max(0, 1 - metrics['response_time'] / 5.0)
    
    # 비용 효율성 점수 (로그 스케일)
    cost_efficiency_score = min(1.0, math.log10(metrics['cost_efficiency'] + 1))
    
    # 오류 패널티
    error_penalty = (metrics['wall_collisions'] + metrics['stuck_loops']) / 10.0
    
    overall_score = (
        metrics['success_rate'] * weights['success_rate'] +
        metrics['path_efficiency'] * weights['path_efficiency'] +
        metrics['syntax_score'] * weights['syntax_score'] +
        response_time_score * weights['response_time_score'] +
        cost_efficiency_score * weights['cost_efficiency_score'] -
        error_penalty * abs(weights['error_penalty'])
    ) * 100
    
    return max(0, min(100, overall_score))
```

### 등급 분류
- **S급 (90-100점)**: 우수한 성능, 프로덕션 사용 권장
- **A급 (80-89점)**: 양호한 성능, 일부 개선 필요
- **B급 (70-79점)**: 보통 성능, 상당한 개선 필요
- **C급 (60-69점)**: 미흡한 성능, 대폭 개선 필요
- **D급 (0-59점)**: 불량한 성능, 사용 비권장

## 🔄 구현 단계

### Phase 1: 기본 지표 구현
1. Task Success Rate
2. Response Time
3. Syntax Accuracy

### Phase 2: 고급 지표 추가
1. Path Efficiency (A* 알고리즘 구현)
2. Layer Transition Success
3. Cost Efficiency

### Phase 3: 분석 및 시각화
1. Error Pattern Analysis
2. 대시보드 구축
3. 자동 리포트 생성

이 가이드를 통해 체계적이고 객관적인 모델 성능 평가가 가능합니다.