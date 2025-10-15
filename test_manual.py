import requests
import json

def test_generate_scripts():
    """수동 테스트용 간단한 스크립트"""
    
    url = "http://localhost:8000/episodes/generate-scripts"
    
    data = {
        "prompts": ["Move forward", "Turn left"],
        "target_llm_model": "gpt-3.5-turbo"
    }
    
    print("요청 데이터:", json.dumps(data, indent=2))
    print("\n요청 전송 중...")
    
    try:
        response = requests.post(url, json=data, timeout=60)
        
        print(f"상태 코드: {response.status_code}")
        print("응답:")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        
    except Exception as e:
        print(f"오류: {e}")

if __name__ == "__main__":
    test_generate_scripts()