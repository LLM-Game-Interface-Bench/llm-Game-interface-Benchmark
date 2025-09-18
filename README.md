# 마이크로서비스 아키텍처 프로젝트

## 서비스 구성
- **api-server** (포트 8000): 사용자 관리 API
- **test-server** (포트 8001): 테스트 에피소드 생성 서버  
- **nginx** (포트 80): 리버스 프록시

## 폴더 구조
```
fastAPIServer/
├── api-server/          # 메인 API 서버
├── test-server/         # 테스트 에피소드 서버
├── nginx/              # Nginx 설정
└── docker-compose.yml  # 전체 서비스 관리
```

## 실행 방법

### Docker Compose로 전체 실행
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

## 접속 주소
- **Nginx**: http://localhost
- **API 서버**: http://localhost/api/ 또는 http://localhost:8000
- **테스트 서버**: http://localhost/test/ 또는 http://localhost:8001
- **API 문서**: 
  - http://localhost:8000/docs (API 서버)
  - http://localhost:8001/docs (테스트 서버)