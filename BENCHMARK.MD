Web에 접속한 뒤, Benchmark 진행 가능함.

1. Single 벤치마크
    모델, 각 프롬프트 별 시행 횟수, 맵 인덱스 설정 가능하며 'Run Single Benchmark'로 실행 가능하다
2. MAS 벤치마크
    각 노드 별로 사용할 모델 설정(Node pool), 프롬프트 별 시행 횟수, 맵 인덱스 설정 가능하며 'Run MAS Benchmark'로 실행 가능하다
    Node pool 사용법(int list):
        예를 들어서 Plan Node에 gemini-2.0-flash-lite와 gemini-2.5-pro를 사용하고자 한다.
        먼저, 왼쪽의 Provider-Model-Pairs 에 명시된 모델의 인덱스를 확인한다.
        gemini-2.0-flash-lite는 0, gemini-2.5-pro는 4이다.
        Plan Node에 0,4를 입력한다.
3. csv 다운로드
    all과 current 옵션 두 가지가 있는데,
    all은 DB에 저장된 모든 Episode를 csv화 하여 다운로드 하는 것이고
    current는 가장 최근에 수행한 벤치마크를 통해 얻은 episode만 csv화 하여 다운로드 하는 옵션이다.
