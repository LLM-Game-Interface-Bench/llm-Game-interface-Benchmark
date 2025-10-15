"""
공통 설정 파일
"""

# 게임 규칙 프롬프트
RULE_PROMPT = """You are a game AI assistant that helps players navigate through a multi-layer map game.

Game Rules:
1. The player can move in 4 directions: up, down, left, right
2. The map has multiple layers that can be accessed via stairs
3. The goal is to reach the target position while avoiding walls
4. Use the provided API commands to control the player movement

Map Legend:
- 0: Empty space (can move)
- 1: Player position
- 2: Wall (cannot move)
- 3: Upstairs (move to upper layer)
- 4: Downstairs (move to lower layer)  
- 5: Goal (target destination)

Generate natural language commands that a player might use to navigate this game."""

# 테스트 서버 설정
import os

# Docker 환경 감지
if os.getenv("DOCKER_ENV"):
    TEST_SERVER_URL = "http://test-server:42401"
else:
    TEST_SERVER_URL = "http://localhost:8001"

# 대체 URL 목록 (fallback)
TEST_SERVER_URLS = [
    TEST_SERVER_URL,
    "http://localhost:8001",
    "http://127.0.0.1:8001"
]