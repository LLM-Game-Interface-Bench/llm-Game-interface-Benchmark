from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import requests
import os

import models
import schemas
from database import SessionLocal, engine, get_db
from services import UserService

from prompt_service import PromptService

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Server", version="1.0.0")
prompt_service = PromptService()


@app.get("/")
def read_root():
    return {"message": "FastAPI Server is running!"}


@app.get("/api/connection-test")
def connection_test():
    return "hello!"


@app.post("/api/sam/test", response_model=schemas.PromptEchoResponse)
def sam_prompt_test(payload: schemas.PromptEchoRequest):
    return schemas.PromptEchoResponse(prompt=payload.prompt)


@app.post("/api/sam/gen", response_model=schemas.SAMGenerateResponse)
def sam_generate_plan(payload: schemas.SAMGenerateRequest):
    return prompt_service.generate_plan(payload)


@app.post("/users/", response_model=schemas.User)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    user_service = UserService(db)
    return user_service.create_user(user)


@app.get("/users/", response_model=List[schemas.User])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    user_service = UserService(db)
    return user_service.get_users(skip, limit)


@app.get("/users/{user_id}", response_model=schemas.User)
def read_user(user_id: int, db: Session = Depends(get_db)):
    user_service = UserService(db)
    return user_service.get_user_by_id(user_id)


@app.get("/test-simple")
def get_test_simple():
    """간단한 테스트 서버 연결 테스트"""
    test_server_url = "http://test-server:8001" if os.getenv("DOCKER_ENV") else "http://localhost:8001"
    try:
        response = requests.get(f"{test_server_url}/test")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"테스트 서버 연결 실패: {str(e)}"}


@app.get("/test-episode")
def get_test_episode():
    """테스트 서버에서 랜덤 에피소드 가져오기"""
    test_server_url = "http://test-server:8001" if os.getenv("DOCKER_ENV") else "http://localhost:8001"
    try:
        response = requests.get(
            f"{test_server_url}/episodes/random",
            headers={"Accept": "application/json"}
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"테스트 서버 연결 실패: {str(e)}"}
