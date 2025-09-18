import requests
import os

# 컨테이너 내부에서는 서비스 이름으로 통신
TEST_SERVER_URL = "http://test-server:8001" if os.getenv("DOCKER_ENV") else "http://localhost:8001"

def get_test_episode():
    try:
        response = requests.get(f"{TEST_SERVER_URL}/episodes/random")
        return response.json()
    except Exception as e:
        return {"error": str(e)}