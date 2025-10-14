import requests
import json

# Episode Generator 테스트 데이터
test_data = {
    "rule_prompt": "You are in a dungeon exploration game. Generate diverse player requests for different situations.",
    "user_prompt": "This will be ignored",  # 무시됨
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

def test_episode_generator():
    base_url = "http://localhost:8000"
    
    print("=== Episode Generator 테스트 ===")
    try:
        response = requests.post(f"{base_url}/episodes/generate", json=test_data)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 성공!")
            print(f"게임 컨텍스트: {result['game_context']}")
            print(f"생성 시간: {result['generation_time']:.3f}초")
            print(f"생성된 프롬프트 ({len(result['generated_prompts'])}개):")
            
            for i, prompt in enumerate(result['generated_prompts'], 1):
                print(f"  {i}. {prompt}")
        else:
            print(f"❌ 실패: {response.text}")
            
    except Exception as e:
        print(f"❌ 연결 오류: {e}")

if __name__ == "__main__":
    print("Episode Generator API 테스트를 시작합니다...")
    print("서버가 http://localhost:8000에서 실행 중인지 확인하세요.")
    print("-" * 50)
    test_episode_generator()