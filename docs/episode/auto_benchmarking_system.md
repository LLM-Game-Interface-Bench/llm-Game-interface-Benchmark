# Multi Agent System 자동 벤치마킹 시스템

## 개요
기존의 싱글 에이전트 방식에서 Multi Agent System(MAS)을 활용한 자동 벤치마킹 시스템으로 전환하여, 다양한 모델 조합에 대한 성능 데이터를 자동으로 수집하는 시스템

## 시스템 구조

### 기존 방식 (Before)
```
POST /episodes/generate-scripts
└── generate_scripts_from_prompts() 
    └── 싱글 에이전트로 에피소드 생성
    └── PostgreDB에 Episode 저장
```

### 새로운 방식 (After)
```
POST /episodes/auto
├── 입력: AutoBenchmarkRequest (스키마)
├── 모델 조합 생성 (user_prompts × plan × validation × script models)
├── 각 조합별로 반복 실행:
│   ├── POST /llm/mas-gen 호출 (MasModelSpecification)
│   ├── GameResponse 수신
│   ├── Episode Generator (8001포트) 실행
│   └── _execute_script로 에피소드 DB 저장
└── 자동 반복 실행
```

## 데이터 플로우

### 1. 입력 스키마 (AutoBenchmarkRequest)
```
- user_prompts: List[str] - 지시사항 리스트
- plan_models: List[str] - Plan 모델 리스트
- validation_models: List[str] - Validation 모델 리스트  
- script_models: List[str] - Script 모델 리스트
- execution_count: int - 각 조합별 실행 횟수
```

### 2. 총 실행 횟수 계산
```
총 실행 횟수 = len(user_prompts) × len(plan_models) × len(validation_models) × len(script_models) × execution_count
```

### 3. MAS 호출 및 실행
```
For each user_prompt in user_prompts:
    For each plan_model in plan_models:
        For each validation_model in validation_models:
            For each script_model in script_models:
                For i in range(execution_count):
                    1. POST /llm/mas-gen 호출
                       - Input: MasModelSpecification
                       - Output: GameResponse
                    
                    2. GameResponse.script 추출
                    
                    3. _execute_script 실행
                       - Episode Generator (8001포트) 활용
                       - 기존 generate_scripts_from_prompts와 동일한 로직
                    
                    4. Episode DB 저장
                       - target_llm_model = plan_model (임시)
```

### 4. 데이터 저장
- 기존 Episode 스키마 유지
- Plan Model을 target_llm_model로 임시 저장
- 향후 단계별 모델 정보 추가 예정

## 핵심 변경사항

1. **엔드포인트 추가**: `POST /episodes/auto`
2. **스키마 추가**: `AutoBenchmarkRequest`
3. **MAS 연동**: `/llm/mas-gen` 활용
4. **자동화**: 모든 조합별 반복 실행
5. **벤치마킹**: 다양한 모델 조합 성능 데이터 수집

## 기대 효과
- 다양한 MAS 모델 조합에 대한 자동 성능 평가
- 대량의 벤치마킹 데이터 수집
- 모델별 성능 비교 분석 가능