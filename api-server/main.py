from fastapi import FastAPI

from common.database import engine
from common.base_entity import BaseEntity
from user.controller import router as user_router
from turn.controller import router as turn_router
from episode.controller import router as episode_router
from test.controller import router as test_router
from llm.controller import router as llm_router


# 모든 엔티티를 import하여 테이블 생성
from user.entity import User
from turn.entity import Turn
from episode.entity import Episode

BaseEntity.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Server", version="1.0.0")

app.include_router(user_router)
app.include_router(turn_router)
app.include_router(episode_router)
app.include_router(test_router)
app.include_router(llm_router)


@app.get("/")
def read_root():
    return {"message": "FastAPI Server is running!"}