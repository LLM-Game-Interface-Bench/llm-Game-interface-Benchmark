# LLM 게임 맵 표현 방식 비교

## 개요
LLM이 게임 맵을 더 잘 이해할 수 있는 표현 방식에 대한 분석입니다.

## 현재 구현 방식

### 숫자 배열 표현
```python
for layer_idx, layer in enumerate(request.game_state.map.data):
    message_content += f"\nMap Data (Layer {layer_idx}):\n"
    for row in layer:
        message_content += f"{row}\n"
```

### 프롬프트 출력 예시
```
Map Data (Layer 0):
[0, 2, 2, 2, 0]
[2, 0, 0, 0, 2]
[2, 1, 0, 3, 2]
[2, 0, 0, 3, 2]
[0, 2, 2, 2, 0]

Map Data (Layer 1):
[0, 0, 0, 2, 0]
[0, 0, 2, 5, 2]
[0, 0, 2, 4, 2]
[0, 0, 2, 4, 2]
[0, 0, 0, 2, 0]
```

## 문제점

### 숫자 배열의 한계
- **가독성 부족**: LLM이 숫자 배열을 해석하기 어려움
- **위치 파악 어려움**: 플레이어(1)와 목표(5) 위치를 찾기 힘듦
- **공간 인식 부족**: 2D 구조를 1D 리스트로 표현하여 직관성 저하

## 개선 방안

### ASCII 맵 표현
```python
def format_map_ascii(layer_data, encoding):
    symbols = {0: '.', 1: 'P', 2: '#', 3: '^', 4: 'v', 5: 'G'}
    ascii_map = ""
    for row in layer_data:
        ascii_map += "".join(symbols.get(cell, '?') for cell in row) + "\n"
    return ascii_map
```

### ASCII 출력 예시
```
Layer 0:
.###.
#...#
#P.^#
#..^#
.###.

Layer 1:
.....
..#G#
..#v#
..#v#
.....
```

### 기호 의미
- `.` : 빈 공간 (empty)
- `P` : 플레이어 (player)
- `#` : 벽 (wall)
- `^` : 위층 계단 (upstair)
- `v` : 아래층 계단 (downstair)
- `G` : 목표 (goal)

## 컴퓨터 vs LLM 처리 방식

### 전통적 컴퓨터 알고리즘
```python
# 숫자가 더 효율적
if map[y][x] == 2:  # 벽 체크
    return False
```
- **장점**: 빠른 연산, 메모리 효율적
- **적합**: 수치 계산, 조건 분기

### LLM (Large Language Model)
```
# 숫자 배열 (어려움)
[0,2,1,3,0] → "첫 번째는 빈공간, 두 번째는 벽, 세 번째는..."

# ASCII (쉬움)  
.#P^. → "점은 빈공간, #은 벽, P는 플레이어, ^는 계단"
```
- **장점**: 패턴 인식, 직관적 이해
- **적합**: 공간 추론, 전략 수립

## LLM이 ASCII를 선호하는 이유

### 1. 텍스트 기반 학습
- LLM은 인간이 작성한 텍스트로 훈련됨
- ASCII 아트, 다이어그램 등에 노출된 경험

### 2. 시각적 패턴 인식
- 2D 구조를 직관적으로 파악
- 공간적 관계를 더 쉽게 이해

### 3. 인간 친화적 표현
- 인간이 이해하기 쉬운 형태
- 게임 맵, 미로 등의 일반적 표현 방식

## 성능 비교

### 실험 결과 (가상)
| 표현 방식 | LLM 성공률 | 처리 속도 | 가독성 |
|-----------|------------|-----------|--------|
| 숫자 배열 | 30% | 빠름 | 낮음 |
| ASCII 맵 | 70% | 보통 | 높음 |

## 구현 권장사항

### 1. ASCII 변환 함수 추가
```python
def convert_to_ascii_map(game_state):
    # 숫자 맵을 ASCII로 변환
    pass
```

### 2. 프롬프트 개선
```python
# 기존
message_content += f"{row}\n"

# 개선
ascii_map = convert_to_ascii_map(layer)
message_content += f"{ascii_map}\n"
```

### 3. 좌표계 명시
```
좌표 시스템:
- (0,0)은 왼쪽 상단
- R: 오른쪽 이동 (x+1)
- L: 왼쪽 이동 (x-1)  
- U: 위쪽 이동 (y-1)
- D: 아래쪽 이동 (y+1)
```

## 결론

### 핵심 인사이트
- **컴퓨터**: 숫자 > ASCII (연산 효율성)
- **LLM**: ASCII > 숫자 (패턴 인식, 직관성)

### 권장 방향
1. **LLM 입력**: ASCII 맵 사용
2. **내부 처리**: 숫자 배열 유지
3. **하이브리드 접근**: 상황에 따라 선택적 사용

LLM은 "인간처럼 생각"하도록 훈련되었기 때문에, 인간이 이해하기 쉬운 형태(ASCII)를 더 잘 처리합니다.