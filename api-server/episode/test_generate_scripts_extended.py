import asyncio
import httpx
import json
from typing import List

async def test_generate_scripts_extended():
    """generate_scripts_from_prompts 확장 기능 테스트"""
    
    # 테스트 데이터
    test_request = {
        "prompts": [
            "Move to the goal",
            "Explore the area", 
            "Find the exit"
        ],
        "target_llm_model": "gemini-2.5-flash"
    }
    
    print("=== generate_scripts_from_prompts 확장 기능 테스트 ===")
    print(f"테스트 프롬프트: {test_request['prompts']}")
    print(f"모델: {test_request['target_llm_model']}")
    print()
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            # API 호출
            response = await client.post(
                "http://localhost:8000/episodes/generate-scripts",
                json=test_request,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"응답 상태 코드: {response.status_code}")
            
            if response.status_code == 200:
                episodes = response.json()
                print(f"생성된 Episode 수: {len(episodes)}")
                print()
                
                for i, episode in enumerate(episodes):
                    print(f"--- Episode {i+1} ---")
                    if episode is None:
                        print("❌ 통신 실패로 null 반환")
                    else:
                        print(f"✅ 프롬프트: {episode.get('user_prompt', 'N/A')}")
                        print(f"   모델: {episode.get('model', 'N/A')}")
                        print(f"   생성 시간: {episode.get('generation_time', 0):.2f}초")
                        print(f"   최종 위치: {episode.get('last_position', 'N/A')}")
                        print(f"   스크립트 길이: {len(episode.get('scripts', ''))}")
                    print()
            else:
                print(f"❌ 오류 발생: {response.text}")
                
    except Exception as e:
        print(f"❌ 테스트 실행 중 오류: {str(e)}")

async def test_8001_simulate_endpoint():
    """8001번 포트 /simulate 엔드포인트 직접 테스트"""
    
    print("=== 8001번 포트 /simulate 엔드포인트 테스트 ===")
    
    test_script = "move_forward()\nturn_right()\nmove_forward()"
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "http://localhost:8001/simulate",
                json={"script": test_script},
                headers={"Content-Type": "application/json"}
            )
            
            print(f"응답 상태 코드: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ 응답: {result}")
                
                if isinstance(result, dict) and "x" in result and "y" in result:
                    print(f"✅ 올바른 형식: x={result['x']}, y={result['y']}")
                else:
                    print("❌ 잘못된 응답 형식")
            else:
                print(f"❌ 오류: {response.text}")
                
    except Exception as e:
        print(f"❌ 8001 포트 연결 실패: {str(e)}")

async def main():
    """전체 테스트 실행"""
    print("🚀 테스트 시작\n")
    
    # 8001번 포트 테스트
    await test_8001_simulate_endpoint()
    print("\n" + "="*50 + "\n")
    
    # 확장된 기능 테스트
    await test_generate_scripts_extended()
    
    print("✅ 테스트 완료")

if __name__ == "__main__":
    asyncio.run(main())