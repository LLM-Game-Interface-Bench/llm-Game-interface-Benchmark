"""
Episode Generator 테스트 스크립트
"""
import asyncio
import json
import requests
from datetime import datetime

# API 기본 URL
BASE_URL = "http://localhost:8000"

# 테스트용 게임 요청 데이터
TEST_GAME_REQUEST = {
    "rule_prompt": "You are controlling a character in a 2D grid-based game. Generate movement commands to achieve the user's goal.",
    "game_state": {
        "map": {
            "width": 5,
            "height": 5,
            "layers": 1,
            "encoding": {
                "empty": 0,
                "player": 1,
                "wall": 2,
                "goal": 3
            },
            "data": [
                [
                    [2, 2, 2, 2, 2],
                    [2, 1, 0, 0, 2],
                    [2, 0, 2, 0, 2],
                    [2, 0, 0, 3, 2],
                    [2, 2, 2, 2, 2]
                ]
            ]
        },
        "api": [
            "move_up()",
            "move_down()",
            "move_left()",
            "move_right()"
        ]
    },
    "user_prompt": "Move to the goal",
    "target_llm_model": "gemini-2.0-flash-lite"
}

def test_generate_prompts():
    """프롬프트 10개 생성 테스트"""
    try:
        response = requests.post(
            f"{BASE_URL}/episodes/generate",
            json=TEST_GAME_REQUEST,
            headers={"Content-Type": "application/json"},
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 성공! 생성된 프롬프트 개수: {len(data['generated_prompts'])}")
            print(f"게임 컨텍스트: {data['game_context']}")
            print(f"생성 시간: {data['generation_time']:.2f}초")
            print("\n생성된 프롬프트:")
            for i, prompt in enumerate(data['generated_prompts'], 1):
                print(f"{i}. {prompt}")
            return True
        else:
            print(f"❌ 실패: {response.status_code}")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"❌ 오류: {e}")
        return False

def test_generate_scripts():
    """프롬프트 10개 생성 후 스크립트 10개 생성 테스트"""
    print("\n=== 스크립트 생성 테스트 ===")
    print("단계: 1) 프롬프트 10개 생성 → 2) 각 프롬프트로 스크립트 생성")
    print("각 스크립트 전체를 출력합니다...")
    
    try:
        response = requests.post(
            f"{BASE_URL}/episodes/generate-scripts",
            json=TEST_GAME_REQUEST,
            headers={"Content-Type": "application/json"},
            timeout=120  # 2분 타임아웃
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ 성공! 생성된 게임 계획 개수: {len(data['game_plans'])}")
            print(f"게임 컨텍스트: {data['game_context']}")
            print(f"총 생성 시간: {data['total_generation_time']:.2f}초")
            
            print("\n생성된 게임 계획:")
            for i, plan in enumerate(data['game_plans'], 1):
                print(f"\n{'='*60}")
                print(f"{i}. 프롬프트: {plan['prompt']}")
                print(f"   모델: {plan['process_model_id']}")
                print(f"   처리 시간: {plan['process_time']:.2f}초")
                print(f"\n   전체 스크립트:")
                print(f"   {'-'*50}")
                print(f"   {plan['script']}")
                print(f"   {'-'*50}")
            
            print(f"\n{'='*60}")
            # 각 단계별 시간 분석
            avg_script_time = sum(plan['process_time'] for plan in data['game_plans']) / len(data['game_plans'])
            print(f"\n통계:")
            print(f"- 평균 스크립트 생성 시간: {avg_script_time:.2f}초")
            print(f"- 총 시간: {data['total_generation_time']:.2f}초")
            
            return True
        else:
            print(f"\n❌ 실패: {response.status_code}")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"❌ 오류: {e}")
        return False

def test_health_check():
    """서버 상태 확인"""
    print("=== 서버 상태 확인 ===")
    
    try:
        response = requests.get(f"{BASE_URL}/llm/health")
        if response.status_code == 200:
            print("✅ 서버 정상 작동")
            return True
        else:
            print(f"❌ 서버 오류: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 연결 실패: {e}")
        return False

def test_workflow():
    """전체 워크플로우 테스트: 프롬프트 생성 → 스크립트 생성"""
    print("\n=== 전체 워크플로우 테스트 ===")
    print("단계: 1) 프롬프트 10개 생성 → 2) 각 프롬프트로 스크립트 생성")
    
    # 1단계: 프롬프트 생성
    print("\n1단계: 프롬프트 10개 생성...")
    prompt_success = test_generate_prompts()
    
    if not prompt_success:
        print("❌ 1단계 실패 - 2단계 스킵")
        return False
    
    # 2단계: 스크립트 생성
    print("\n2단계: 생성된 프롬프트로 스크립트 10개 생성...")
    script_success = test_generate_scripts()
    
    return script_success

def main():
    """메인 테스트 실행"""
    print(f"Episode Generator 테스트 시작 - {datetime.now()}")
    print(f"테스트 대상: {BASE_URL}")
    print("기대 동작: 프롬프트 10개 생성 → 각각으로 스크립트 생성")
    
    # 1. 서버 상태 확인
    if not test_health_check():
        print("서버가 실행되지 않았습니다. docker-compose up 으로 서버를 시작하세요.")
        return
    
    # 2. 전체 워크플로우 테스트
    workflow_success = test_workflow()
    
    # 결과 요약
    print("\n" + "="*50)
    print("테스트 결과 요약:")
    print(f"전체 워크플로우: {'✅ 성공' if workflow_success else '❌ 실패'}")
    
    if workflow_success:
        print("\n🎉 모든 테스트 통과!")
        print("프롬프트 10개 → 스크립트 10개 생성 완료")
    else:
        print("\n⚠️ 테스트 실패")

if __name__ == "__main__":
    main()