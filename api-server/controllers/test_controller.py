from fastapi import APIRouter
import requests
import os

router = APIRouter(prefix="/test", tags=["test"])

@router.get("/simple")
def get_test_simple():
    """간단한 테스트 서버 연결 테스트"""
    test_server_url = "http://test-server:8001" if os.getenv("DOCKER_ENV") else "http://localhost:8001"
    try:
        response = requests.get(f"{test_server_url}/test")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"테스트 서버 연결 실패: {str(e)}"}

@router.get("/episode")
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