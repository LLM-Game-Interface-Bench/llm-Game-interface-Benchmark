import requests
import json

# 게임 요청 테스트 데이터
test_data = {
    "rule_prompt": "You are a game AI. Generate movement commands based on the game state and user request. Available commands are listed in the API section.",
    "user_prompt": "Move the player to the goal",
    "game_state": {
        "map": {
            "width": 5,
            "height": 5,
            "layers": 2,
            "encoding": {
                "empty": 0,
                "player": 1,
                "wall": 2,
                "upstair": 3,
                "downstair": 4,
                "goal": 5
            },
            "data": [
                [
                    [0, 2, 2, 2, 0],
                    [2, 0, 0, 0, 2],
                    [2, 1, 0, 3, 2],
                    [2, 0, 0, 3, 2],
                    [0, 2, 2, 2, 0]
                ],
                [
                    [0, 0, 0, 2, 0],
                    [0, 0, 2, 5, 2],
                    [0, 0, 2, 4, 2],
                    [0, 0, 2, 4, 2],
                    [0, 0, 0, 2, 0]
                ]
            ]
        },
        "api": [
            "Game.player:MoveDown()",
            "Game.player:MoveUp()",
            "Game.player:MoveLeft()",
            "Game.player:MoveRight()"
        ]
    },
    "target_llm_model": "gemini-2.0-flash-lite"
}

def test_game_llm():
    base_url = "http://localhost:8000"
    
    print("=== 게임 LLM 스크립트 생성 테스트 ===")
    try:
        response = requests.post(f"{base_url}/llm/game-script", json=test_data)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 성공!")
            print(f"모델: {result['process_llm_model']}")
            print(f"처리 시간: {result['process_time']:.3f}초")
            print(f"생성된 스크립트:\n{result['script']}")
        else:
            print(f"❌ 실패: {response.text}")
            
    except Exception as e:
        print(f"❌ 연결 오류: {e}")

if __name__ == "__main__":
    print("게임 LLM API 테스트를 시작합니다...")
    print("서버가 http://localhost:8000에서 실행 중인지 확인하세요.")
    print("-" * 50)
    test_game_llm()