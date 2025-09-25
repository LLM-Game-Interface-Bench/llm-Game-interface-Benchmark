# Spring 스타일 엔티티 단위 구조 리팩토링 계획

## 현재 구조 (기능 단위)
```
api-server/
├── entities/          # 모든 엔티티
├── services/          # 모든 서비스
├── controllers/       # 모든 컨트롤러
├── schemas/           # 모든 스키마
└── config/            # 설정
```

## 목표 구조 (엔티티 단위 - Spring 스타일)
```
api-server/
├── user/              # User 도메인
│   ├── __init__.py
│   ├── entity.py      # User 엔티티
│   ├── schema.py      # User 스키마
│   ├── service.py     # UserService
│   └── controller.py  # UserController
├── turn/              # Turn 도메인
│   ├── __init__.py
│   ├── entity.py      # Turn 엔티티
│   ├── schema.py      # Turn 스키마
│   ├── service.py     # TurnService
│   └── controller.py  # TurnController
├── episode/           # Episode 도메인
│   ├── __init__.py
│   ├── entity.py      # Episode 엔티티
│   ├── schema.py      # Episode 스키마
│   ├── service.py     # EpisodeService
│   └── controller.py  # EpisodeController
├── test/              # Test 도메인
│   ├── __init__.py
│   └── controller.py  # TestController
├── common/            # 공통 요소
│   ├── __init__.py
│   ├── base_entity.py # BaseEntity
│   └── database.py    # 데이터베이스 설정
└── main.py
```

## 리팩토링 단계

### 1단계: 새 폴더 구조 생성
- `user/`, `turn/`, `episode/`, `test/`, `common/` 폴더 생성
- 각 도메인 폴더에 `__init__.py` 생성

### 2단계: 공통 요소 이동
- `entities/base.py` → `common/base_entity.py`
- `config/database.py` → `common/database.py`

### 3단계: User 도메인 구성
- `entities/user.py` → `user/entity.py`
- `schemas/user.py` → `user/schema.py`
- `services/user_service.py` → `user/service.py`
- `controllers/user_controller.py` → `user/controller.py`

### 4단계: Turn 도메인 구성
- `entities/turn.py` → `turn/entity.py`
- `schemas/turn.py` → `turn/schema.py`
- `services/turn_service.py` → `turn/service.py`
- `controllers/turn_controller.py` → `turn/controller.py`

### 5단계: Episode 도메인 구성
- `entities/episode.py` → `episode/entity.py`
- `schemas/episode.py` → `episode/schema.py`
- `services/episode_service.py` → `episode/service.py`
- `controllers/episode_controller.py` → `episode/controller.py`

### 6단계: Test 도메인 구성
- `controllers/test_controller.py` → `test/controller.py`

### 7단계: Import 경로 수정
- 모든 파일의 import 경로를 새 구조에 맞게 수정
- `main.py`에서 각 도메인의 컨트롤러 import 수정

### 8단계: 기존 폴더 정리
- `entities/`, `services/`, `controllers/`, `schemas/`, `config/` 폴더 삭제

## 장점
1. **도메인 응집성**: 관련된 모든 코드가 한 곳에 모임
2. **유지보수성**: 특정 엔티티 수정 시 해당 폴더만 확인
3. **확장성**: 새 도메인 추가 시 독립적인 폴더 생성
4. **Spring 스타일**: 익숙한 구조로 개발 효율성 증대

## 예상 소요 시간
- 전체 리팩토링: 약 30분
- 테스트 및 검증: 약 10분