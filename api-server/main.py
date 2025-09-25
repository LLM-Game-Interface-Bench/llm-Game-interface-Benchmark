from fastapi import FastAPI

from config.database import engine
from entities import BaseEntity
from controllers import user_controller, turn_controller, episode_controller, test_controller

# 모든 엔티티를 import하여 테이블 생성
from entities import User, Turn, Episode

BaseEntity.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Server", version="1.0.0")

app.include_router(user_controller.router)
app.include_router(turn_controller.router)
app.include_router(episode_controller.router)
app.include_router(test_controller.router)

@app.get("/")
def read_root():
    return {"message": "FastAPI Server is running!"}