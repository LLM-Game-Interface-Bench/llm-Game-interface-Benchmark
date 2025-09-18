from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import requests
import os

import models
import schemas
from database import SessionLocal, engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Server", version="1.0.0")

@app.get("/")
def read_root():
    return {"message": "FastAPI Server is running!"}

@app.post("/users/", response_model=schemas.User)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    db_user = models.User(name=user.name, email=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.get("/users/", response_model=List[schemas.User])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    users = db.query(models.User).offset(skip).limit(limit).all()
    return users

@app.get("/users/{user_id}", response_model=schemas.User)
def read_user(user_id: int, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user

@app.get("/test-episode")
def get_test_episode():
    """테스트 서버에서 랜덤 에피소드 가져오기"""
    test_server_url = "http://test-server:8001" if os.getenv("DOCKER_ENV") else "http://localhost:8001"
    try:
        response = requests.get(f"{test_server_url}/episodes/random")
        return response.json()
    except Exception as e:
        return {"error": f"테스트 서버 연결 실패: {str(e)}"}