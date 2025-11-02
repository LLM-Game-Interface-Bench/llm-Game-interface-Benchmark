#!/usr/bin/env python3
import argparse
import csv
import json
import requests
from typing import List
from schema import Episode, EpisodeGenerateScriptsRequest

# 사전 정의된 값들
LLM_PROVIDERS = ["gemini-text", "aws-bedrock-text"]
LLM_MODELS = [
    "gemini-2.0-flash", 
    "gemini-2.5-flash",
    "gemini-2.5-pro", 
    "Claude 3.5 Haiku", 
    "Claude 3.5 Sonnet v1", 
    "Claude 3.5 Sonnet v2",
    "Claude 3.7 Sonnet",
    "Claude Sonnet 4"
]
HOST_URL = "localhost"

def load_prompts_from_csv(filename: str = "prompts.csv") -> List[str]:
    """CSV 파일에서 프롬프트 로드"""
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            return [row[0] for row in reader if row]
    except FileNotFoundError:
        print(f"파일 {filename}을 찾을 수 없습니다.")
        return []

def save_prompts_to_csv(prompts: List[str], filename: str = "prompts.csv"):
    """프롬프트를 CSV 파일에 저장"""
    with open(filename, 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        for prompt in prompts:
            writer.writerow([prompt])

def save_episodes_to_csv(episodes: List[Episode], filename: str = "episodes.csv"):
    """에피소드를 CSV 파일에 저장"""
    if not episodes:
        print("저장할 에피소드가 없습니다.")
        return
    
    with open(filename, 'w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=episodes[0].__dict__.keys(), delimiter=';')
        writer.writeheader()
        for episode in episodes:
            row = episode.__dict__.copy()
            # Dict/List 타입은 JSON 문자열로 변환
            for key, value in row.items():
                if isinstance(value, (dict, list)):
                    row[key] = json.dumps(value, ensure_ascii=False)
            writer.writerow(row)

def get_episodes(host_url: str) -> List[Episode]:
    """GET 요청으로 에피소드 목록 조회"""
    try:
        response = requests.get(f"http://{host_url}:8000/episodes/")
        response.raise_for_status()
        episodes_data = response.json()
        return [Episode(**episode) for episode in episodes_data]
    except requests.RequestException as e:
        print(f"에피소드 조회 실패: {e}")
        return []

def generate_episodes(host_url: str, prompts: List[str], llm_provider: str, llm_model: str) -> List[Episode]:
    """POST 요청으로 에피소드 생성"""
    try:
        request_data = EpisodeGenerateScriptsRequest(
            prompts=prompts,
            target_llm_provider=llm_provider,
            target_llm_model=llm_model
        )
        
        response = requests.post(
            f"http://{host_url}:8000/episodes/generate-scripts",
            json=request_data.model_dump(),
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        episodes_data = response.json()
        return [Episode(**episode) for episode in episodes_data if episode is not None]
    except requests.RequestException as e:
        print(f"에피소드 생성 실패: {e}")
        return []

def main():
    parser = argparse.ArgumentParser(description="Episode Generator CLI")
    parser.add_argument("--llm-provider", default=LLM_PROVIDERS[0], choices=LLM_PROVIDERS, help="LLM 제공자")
    parser.add_argument("--llm-model", default=LLM_MODELS[0], choices=LLM_MODELS, help="LLM 모델")
    parser.add_argument("--action", choices=["get", "generate"], required=True, help="수행할 작업")
    parser.add_argument("--prompts-file", default="prompts.csv", help="프롬프트 CSV 파일")
    parser.add_argument("--output-file", default="episodes.csv", help="출력 CSV 파일")
    
    args = parser.parse_args()
    
    if args.action == "get":
        print("에피소드 목록을 조회합니다...")
        episodes = get_episodes(HOST_URL)
        save_episodes_to_csv(episodes, args.output_file)
        print(f"{len(episodes)}개의 에피소드를 {args.output_file}에 저장했습니다.")
        
    elif args.action == "generate":
        print("프롬프트를 로드합니다...")
        prompts = load_prompts_from_csv(args.prompts_file)
        if not prompts:
            print("프롬프트가 없습니다.")
            return
            
        print(f"{len(prompts)}개의 프롬프트로 에피소드를 생성합니다...")
        episodes = generate_episodes(HOST_URL, prompts, args.llm_provider, args.llm_model)
        save_episodes_to_csv(episodes, args.output_file)
        print(f"{len(episodes)}개의 에피소드를 {args.output_file}에 저장했습니다.")

if __name__ == "__main__":
    main()