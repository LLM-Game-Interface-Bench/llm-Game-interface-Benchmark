from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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

#CORS 옵션 서버 응답에 추가
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_router)
app.include_router(turn_router)
app.include_router(episode_router)
app.include_router(test_router)
app.include_router(llm_router)

#CORS middleware로 하여금 모든 preflight request(options 메소드)에 대해서
#허용된 메소드에 대한 정보를 응답에 넣어서 브라우저로 전달하게 함
#@app.options("/{path:path}")
#async def options_handler():
#    return {}

@app.get("/")
def read_root():
    return {"message": "FastAPI Server is running!"}
