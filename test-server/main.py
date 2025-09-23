from fastapi import FastAPI
from pydantic import BaseModel
import random
import json
import logging

logging.basicConfig(level=logging.INFO)

class Episode(BaseModel):
    id: int
    title: str
    description: str

app = FastAPI(title="Test Episode Server", version="1.0.0")

# 샘플 테스트 에피소드 데이터
episodes = [
    {"id": 1, "title": "Login Test", "description": "User login functionality test"},
    {"id": 2, "title": "Signup Test", "description": "New user registration test"},
    {"id": 3, "title": "Data Query Test", "description": "API data retrieval test"},
]

@app.get("/")
def read_root():
    return {"message": "Test Episode Server is running!"}

@app.get("/test")
def simple_test():
    return {"status": "ok", "data": "simple response"}

@app.get("/episodes/")
def get_episodes():
    return {"episodes": episodes}

@app.get("/episodes/random")
def get_random_episode():
    logging.info("Random episode requested")
    episode = random.choice(episodes)
    logging.info(f"Returning episode: {episode}")
    return episode

@app.get("/episodes/{episode_id}")
def get_episode(episode_id: int):
    episode = next((ep for ep in episodes if ep["id"] == episode_id), None)
    if episode:
        return episode
    return {"error": "Episode not found"}

