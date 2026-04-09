# RAG (Retrieval-Augmented Generation) 모듈

## 개요
Episode 데이터를 활용한 검색 증강 생성 시스템입니다.

## 주요 기능
- Episode 데이터 벡터화
- 유사한 Episode 검색
- RAG 프롬프트 생성

## 파일 구조
```
rag/
├── __init__.py              # 모듈 초기화
├── embedding_service.py     # 텍스트 → 벡터 변환
├── episode_rag_service.py   # Episode RAG 검색
└── README.md               # 이 파일
```

## 사용법

### 1. 임베딩 서비스
```python
from rag.embedding_service import EmbeddingService

embedding_service = EmbeddingService()
vector = embedding_service.encode_text("안녕하세요")
```

### 2. Episode RAG 서비스
```python
from rag.episode_rag_service import EpisodeRAGService

rag_service = EpisodeRAGService()
similar_episodes = rag_service.search_similar_episodes("골에 도달해줘")
prompt = rag_service.create_rag_prompt("골에 도달해줘", similar_episodes)
```

## 의존성
- sentence-transformers (임베딩 생성용)
- numpy (벡터 연산용)

## 주의사항
- 현재 개발 중인 모듈입니다
- 기존 코드와 독립적으로 동작합니다
- 필요시에만 import하여 사용하세요

## 향후 계획
- [ ] 실제 데이터베이스 연동
- [ ] 벡터 검색 최적화
- [ ] 성능 모니터링 추가