from fastapi import FastAPI
import random
import json

app = FastAPI(title="Test Episode Server", version="1.0.0")

# 샘플 테스트 에피소드 데이터
episodes = [
    {"id": 1, "title": "로그인 테스트", "description": "사용자 로그인 기능 테스트"},
    {"id": 2, "title": "회원가입 테스트", "description": "신규 사용자 등록 테스트"},
    {"id": 3, "title": "데이터 조회 테스트", "description": "API 데이터 조회 기능 테스트"},
]

@app.get("/")
def read_root():
    return {"message": "Test Episode Server is running!"}

@app.get("/episodes/")
def get_episodes():
    return {"episodes": episodes}

@app.get("/episodes/{episode_id}")
def get_episode(episode_id: int):
    episode = next((ep for ep in episodes if ep["id"] == episode_id), None)
    if episode:
        return episode
    return {"error": "Episode not found"}

@app.get("/episodes/random")
def get_random_episode():
    return random.choice(episodes)