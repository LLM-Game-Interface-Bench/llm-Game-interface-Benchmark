# LLM Game Interface & Benchmark Simulator


## Project Result
<img width="1854" height="879" alt="image" src="https://github.com/user-attachments/assets/a3881f10-75b5-4ab4-a9f4-f17ef88d865c" />

## LLM Model Benchmark simulator
<img width="1844" height="874" alt="image" src="https://github.com/user-attachments/assets/b59f1c70-8999-48a1-8d5a-7585f0f5a3f0" />


## 서비스 구성
- **api-server** (포트 8000): 메인 API 서버 (사용자, 에피소드, 턴, LLM 관리)
- **test-server** (포트 8001): 테스트 에피소드 생성 서버
- **postgres-server** (포트 5432): PostgreSQL 데이터베이스
- **nginx** (포트 80): 리버스 프록시

## 폴더 구조
```
llm-Game-interface-Benchmark/
├── api-server/              # 메인 API 서버
│   ├── user/               # 사용자 관리 모듈
│   ├── episode/            # 에피소드 관리 모듈
│   ├── turn/               # 턴 관리 모듈
│   ├── llm/                # LLM 서비스 모듈
│   ├── test/               # 테스트 연동 모듈
│   ├── common/             # 공통 모듈 (DB, 엔티티)
│   └── alembic/            # DB 마이그레이션
├── test-server/            # 테스트 에피소드 서버
├── episode-generator/      # 에피소드 생성기
├── postgres-server/        # PostgreSQL 설정
├── nginx/                  # Nginx 설정
├── docs/                   # 프로젝트 문서
│   ├── api/                # API 명세 및 테스트 가이드
│   ├── benchmark/          # 벤치마크 결과 및 계획
│   ├── episode/            # 에피소드 관련 설계 문서
│   ├── LLM/                # LLM 통합 설계 문서
│   │   └── MAS/            # 멀티 에이전트 시스템 문서
│   ├── planning/           # 개발 계획 및 TODO
│   └── rag/                # RAG 모듈 문서
├── .github/workflows/      # CI/CD 설정
├── docker-compose.yml      # 전체 서비스 관리
└── .env.example           # 환경변수 템플릿
```

## 환경 설정

### 환경 변수 설정
```
개인적으로 공유한 .env 파일을 최상위 폴더에 붙여넣기:
```

## 실행 방법

### Docker Compose로 전체 실행 (권장)
```bash
docker-compose up --build
```

### 개별 서비스 실행
```bash
# API 서버
cd api-server
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 테스트 서버
cd test-server
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

## API 엔드포인트

### API 서버 (포트 8000)
#### 사용자 관리 (`/users`)
- `POST /users/` - 사용자 생성
- `GET /users/` - 사용자 목록 조회
- `GET /users/{user_id}` - 특정 사용자 조회

#### 에피소드 관리 (`/episodes`)
- `POST /episodes/` - 에피소드 생성
- `GET /episodes/` - 에피소드 목록 조회
- `GET /episodes/{episode_id}` - 특정 에피소드 조회

#### 턴 관리 (`/turns`)
- `POST /turns/` - 턴 생성
- `GET /turns/` - 턴 목록 조회
- `GET /turns/{turn_id}` - 특정 턴 조회

#### LLM 서비스 (`/llm`)
- `POST /llm/chat` - 간단한 채팅
- `POST /llm/generate` - 텍스트 생성
- `GET /llm/health` - LLM API 상태 확인

#### 테스트 연동 (`/test`)
- `GET /test/simple` - 테스트 서버 연결 테스트
- `GET /test/episode` - 랜덤 테스트 에피소드 조회

### 테스트 서버 (포트 8001)
- `GET /` - 서버 상태 확인
- `GET /test` - 간단한 테스트 응답
- `GET /episodes/` - 모든 테스트 에피소드 조회
- `GET /episodes/random` - 랜덤 테스트 에피소드 조회
- `GET /episodes/{episode_id}` - 특정 테스트 에피소드 조회

## 접속 주소
- **Nginx**: http://localhost
- **API 서버**: http://localhost:8000
- **테스트 서버**: http://localhost:8001
- **PostgreSQL**: localhost:5432
- **API 문서**:
  - http://localhost:8000/docs (API 서버)
  - http://localhost:8001/docs (테스트 서버)

## 기술 스택
- **Backend**: FastAPI, Python
- **Database**: PostgreSQL, SQLAlchemy, Alembic
- **Proxy**: Nginx
- **Container**: Docker, Docker Compose
- **CI/CD**: GitHub Actions
