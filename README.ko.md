<h1 align="center">LLM Game Interface &amp; Benchmark</h1>

<p align="center">
  <b>LLM은 정말 게임을 할 수 있을까?</b><br/>
  자연어 명령 → 이동 스크립트 → 실제 Unity 시뮬레이터에서 실행 → 채점.<br/>
  모델 25종, 342회, 같은 잣대.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square" alt="LangGraph"/>
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL"/>
  <img src="https://img.shields.io/badge/Unity-000000?style=flat-square&logo=unity&logoColor=white" alt="Unity"/>
  <img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker"/>
  <img src="https://img.shields.io/badge/Nginx-009639?style=flat-square&logo=nginx&logoColor=white" alt="Nginx"/>
  <img src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="GitHub Actions"/>
</p>

<p align="center">
  <a href="README.md">English</a> · <b>한국어</b>
</p>

---

## 개요

LLM이 Unity 게임 환경에서 자연어 명령을 받아 이동 스크립트를 생성하고, 실제 게임 시뮬레이터에서 실행해 성능을 벤치마크하는 시스템입니다. 모든 모델을 같은 맵, 같은 지시사항으로 돌려 같은 기준에서 비교합니다.

| | |
| --- | --- |
| **모델** | 25종 — Gemini, Claude(Bedrock), Nova, GPT·o 시리즈(Azure), Grok, DeepSeek |
| **실행 횟수** | 342회 — MAS 288 + 단일 에이전트 54 |
| **MAS 조합** | 3(시행) × 3(지시사항) × 3(맵) × 32(모델 조합) |
| **규모** | 약 172만 토큰, 전체 1회에 약 8시간 |
| **파이프라인** | Plan → Validate → Script(멀티 에이전트) 후 Unity에서 실행 |

## 화면

### 프로젝트 결과
<img width="1854" alt="벤치마크 결과" src="https://github.com/user-attachments/assets/a3881f10-75b5-4ab4-a9f4-f17ef88d865c" />

### LLM 벤치마크 시뮬레이터
<img width="1844" alt="벤치마크 시뮬레이터" src="https://github.com/user-attachments/assets/b59f1c70-8999-48a1-8d5a-7585f0f5a3f0" />


---

## 아키텍처

```
사용자 (Unity WebGL / Nginx)
    ↓
api-server (FastAPI, 8000)  ← 메인 서버: LLM 호출, 에피소드 관리, 점수 계산
    ↓                ↓
SoonSoon API      test-server (Unity 빌드, 8001)
(LLM 프록시)       ← 게임 시뮬레이터: 스크립트 실행 후 결과 반환
    ↓
Gemini / AWS Bedrock / Azure OpenAI
```

## 서비스 구성

| 서비스 | 포트 | 설명 |
| --- | --- | --- |
| api-server | 8000 | 메인 API 서버 (에피소드, LLM 관리) |
| test-server | 8001 | Unity 게임 시뮬레이터 서버 |
| postgres-server | 5432 | PostgreSQL 데이터베이스 |
| nginx | 80 | 리버스 프록시 + WebGL 정적 파일 |

## 폴더 구조

```
llm-Game-interface-Benchmark/
├── api-server/             # 메인 API 서버 (FastAPI)
│   ├── episode/            # 에피소드 생성, 벤치마크, 점수 계산
│   ├── llm/                # LLM 호출, MAS(Multi-Agent System)
│   ├── rag/                # RAG 서비스 (실험적)
│   ├── common/             # DB 설정, 공통 스키마
│   └── alembic/            # DB 마이그레이션
├── test-server/            # Unity 게임 시뮬레이터 (빌드 바이너리)
├── episode-generator/      # 에피소드 일괄 생성 CLI 도구
├── nginx/                  # Nginx 설정 + Unity WebGL 빌드
├── docs/                   # 설계 문서
└── .github/workflows/      # CI/CD (GitHub Actions → Azure VM)
```

---

## 시작하기

### 사전 요구사항

- Docker & Docker Compose
- `.env` 파일 (아래 참고)

### 환경변수 설정

```bash
cp .env.example .env
```

```env
SOONSOON_API_KEY=<LLM 프록시 서버 API 키>
SOONSOON_API_ADDRESS=<LLM 프록시 서버 주소>
```

> `SOONSOON_API_KEY`와 `SOONSOON_API_ADDRESS`는 프로젝트 관리자에게 문의하세요.

### 실행

```bash
# 전체 서비스 빌드 및 실행
docker-compose up --build

# 백그라운드 실행
docker-compose up --build -d

# 종료
docker-compose down
```

### 접속 확인

| 주소 | 설명 |
| --- | --- |
| http://localhost | Unity WebGL 게임 (Nginx) |
| http://localhost:8000/docs | API 서버 Swagger 문서 |
| http://localhost:8001/docs | 테스트 서버 Swagger 문서 |

---

## 개발 환경 (로컬 직접 실행)

Docker 없이 api-server만 개발할 경우:

```bash
cd api-server
pip install -r requirements.txt

# DB 마이그레이션
alembic upgrade head

# 서버 실행
uvicorn main:app --reload --port 8000
```

> PostgreSQL이 로컬에 실행 중이어야 합니다. `DATABASE_URL`을 `.env`에 설정하세요.
> ```env
> DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db
> ```

---

## 주요 API

### 벤치마크 실행

```bash
# 단일 에이전트 벤치마크
POST /episodes/auto-benchmark-single

# MAS(Multi-Agent System) 벤치마크
POST /episodes/auto-benchmark
```

### LLM 호출

```bash
# 단일 에이전트 게임 스크립트 생성
POST /llm/game-script

# MAS 게임 스크립트 생성 (Plan → Validate → Script)
POST /llm/mas-gen

# 사용 가능한 모델 조회
GET /llm/models
```

자세한 API 명세는 서버 실행 후 http://localhost:8000/docs 에서 확인하세요.

---

## 에피소드 일괄 생성 (CLI)

```bash
cd episode-generator

# prompts.csv의 프롬프트로 에피소드 생성
python episode-generator.py --action generate \
  --llm-provider gemini-text \
  --llm-model gemini-2.0-flash \
  --prompts-file prompts.csv \
  --output-file episodes.csv

# 기존 에피소드 조회 후 CSV 저장
python episode-generator.py --action get
```

## DB 초기화

```bash
python reset_db.py
```

---

## 기술 스택

| 분류 | 기술 |
| --- | --- |
| Backend | FastAPI, Python, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| LLM Orchestration | LangGraph (MAS 워크플로우) |
| Game Simulator | Unity (Linux headless 빌드) |
| Proxy | Nginx |
| Container | Docker, Docker Compose |
| CI/CD | GitHub Actions → Azure VM |
