import asyncio
import httpx
import argparse
import json
import sys
import os
import sys
import os

async def test_episode_auto_single(config=None):
    """Test episode/auto/single API with single agent benchmarking"""
    
    base_url = "http://localhost:8000"
    
    # Test prompts
    test_prompts = [
        "Move up 2 times",
        "Move far up and then move far right",
        "Move to the goal"
    ]
    
    # Expected movements
    target_movements = [
        "UU",
        "UUURRR",
        {"x": 4, "y": 4}
    ]
    
    # Use provider_model_pairs from config or default
    if config and 'provider_model_pairs' in config:
        provider_model_pairs = config['provider_model_pairs']
    else:
        provider_model_pairs = [
            {"provider": "gemini-text", "model": "gemini-2.0-flash-lite"},
            {"provider": "gemini-text", "model": "gemini-2.5-flash"},
            {"provider": "gemini-text", "model": "gemini-2.5-pro"},
            {"provider": "aws-bedrock-text", "model": "us.anthropic.claude-sonnet-4-20250514-v1:0"},
            {"provider": "aws-bedrock-text", "model": "us.anthropic.claude-opus-4-20250514-v1:0"},
            {"provider": "azure-openai-text", "model": "gpt-4o"},
            {"provider": "azure-openai-text", "model": "gpt-5-chat"},
            {"provider": "azure-other-text", "model": "grok-3"}
        ]
    
    # Get execution count from config or user input
    if config and 'execution_count' in config:
        exec_count = config['execution_count']
    else:
        while True:
            try:
                exec_count = int(input("Enter execution count (1-10): "))
                if 1 <= exec_count <= 10:
                    break
                else:
                    print("Please enter a number between 1 and 10.")
            except ValueError:
                print("Please enter a valid integer.")
    
    # Get map index from config or user input
    if config and 'map_index' in config:
        map_index = config['map_index']
    else:
        while True:
            try:
                map_index = int(input("Enter map index (1-3): "))
                if 1 <= map_index <= 3:
                    break
                else:
                    print("Please enter a number between 1 and 3.")
            except ValueError:
                print("Please enter a valid integer.")
            
    print(f"\nTesting episode/auto/single API with map {map_index}...")
    
    # Create request payload
    payload = {
        "user_prompts": test_prompts,
        "predict_move": target_movements,
        "multi_agent_system": False,
        "provider_model_pairs": provider_model_pairs,
        "execution_count": exec_count,
        "map_index": map_index
    }
    
    try:
        async with httpx.AsyncClient(timeout=10000000) as client:
            response = await client.post(
                f"{base_url}/episodes/auto/single",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Single agent benchmark completed!")
                print(f"  - Total combinations: {result['total_combinations']}")
                print(f"  - Total executions: {result['total_executions']}")
                print(f"  - Completed executions: {result['completed_executions']}")
                print(f"  - Status: {result['status']}")
                print(f"  - Created episodes: {len(result['created_episode_ids'])}")
                print(f"  - Episode IDs: {result['created_episode_ids']}")
                
            else:
                try:
                    error = response.json()
                    print(f"❌ Single agent benchmark failed: {error}")
                except:
                    print(f"❌ Single agent benchmark failed: {response.text}")
                    
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")

if __name__ == "__main__":
    print("[TEST_SCRIPT] Script started!", flush=True)
    print(f"[TEST_SCRIPT] Python executable: {sys.executable if 'sys' in globals() else 'sys not imported'}", flush=True)
    print(f"[TEST_SCRIPT] Current working directory: {os.getcwd() if 'os' in globals() else 'os not imported'}", flush=True)
    print(f"[TEST_SCRIPT] Script file: {__file__}", flush=True)
    
    parser = argparse.ArgumentParser(description='Run Single benchmark test')
    parser.add_argument('--config', help='Configuration file path')
    print("[TEST_SCRIPT] ArgumentParser created", flush=True)
    
    args = parser.parse_args()
    print(f"[TEST_SCRIPT] Arguments parsed: {args}", flush=True)
    
    config = None
    if args.config:
        print(f"[TEST_SCRIPT] Loading config from: {args.config}", flush=True)
        try:
            with open(args.config, 'r') as f:
                config = json.load(f)
            print(f"[TEST_SCRIPT] Config loaded successfully: {config}", flush=True)
        except Exception as e:
            print(f"[TEST_SCRIPT] Config loading failed: {str(e)}", flush=True)
    else:
        print("[TEST_SCRIPT] No config file provided", flush=True)
    
    print("=" * 60)
    print("EPISODE AUTO SINGLE BENCHMARK TEST")
    print("=" * 60)
    print()
    if config:
        print(f"Using configuration: {config}")
    else:
        print("NOTE: This will test single agent benchmarking with all")
        print("      provider-model pairs for each prompt.")
        print("      Each pair will be tested independently.")
    print()
    
    print("[TEST_SCRIPT] About to run asyncio.run()", flush=True)
    try:
        asyncio.run(test_episode_auto_single(config))
        print("[TEST_SCRIPT] asyncio.run() completed successfully", flush=True)
    except Exception as e:
        print(f"[TEST_SCRIPT] asyncio.run() failed: {str(e)}", flush=True)
        import traceback
        print(f"[TEST_SCRIPT] Traceback: {traceback.format_exc()}", flush=True)
    
    print("[TEST_SCRIPT] Script finished!", flush=True)