FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 환경변수 기본값 설정
ENV DATABASE_URL=sqlite:///./fastapi.db

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]