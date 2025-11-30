import asyncio
import httpx

async def test_episode_auto():
    """Test episode/auto API with 4 prompts and random provider-model pairs"""
    
    base_url = "http://localhost:8000"
    
    # Test prompts
    test_prompts = [
        "Move up 2 times",
        "Move far up and then move far right",
        "Move to the goal"
    ]
    #Expected Movement
    target_movements = [
        "UU",
        "UUUUURRRR",
        {"x": 8, "y": 1}
    ]
    # TODO: Replace with actual valid provider-model pairs
    # You need to manually add the real combinations here
    provider_model_pairs = [
        {"provider": "gemini-text", "model": "gemini-2.0-flash-lite"},
        {"provider": "gemini-text", "model": "gemini-2.5-flash"},
        {"provider": "gemini-text", "model": "gemini-2.5-pro"},
        {"provider": "aws-bedrock-text", "model": "us.anthropic.claude-sonnet-4-20250514-v1:0"},
        {"provider": "aws-bedrock-text", "model": "us.anthropic.claude-opus-4-20250514-v1:0"},
        {"provider": "azure-openai-text", "model": "gpt-4o"},
        {"provider": "azure-openai-text", "model": "gpt-5-chat"},
        {"provider": "azure-other-text", "model": "grok-3"}
        # Add more valid pairs here based on your available models
    ]
    
    # Get execution count from user input
    while True:
        try:
            exec_count = int(input("Enter execution count (1-10): "))
            if 1 <= exec_count <= 10:
                break
            else:
                print("Please enter a number between 1 and 10.")
        except ValueError:
            print("Please enter a valid integer.")
            
    print(f"\nTesting episode/auto API with map 2...")
    
    # Create request payload
    payload = {
        "user_prompts": test_prompts,
        "predict_move": target_movements,
        "multi_agent_system": True,
        "provider_model_pairs": provider_model_pairs,
        "node_pools":[[2,3,6,7], [2,3,6,7], [0,5]],
        "execution_count": exec_count,
        "map_index": 2
    }
    
    try:
        async with httpx.AsyncClient(timeout=10000000) as client:  # 5 minute timeout
            response = await client.post(
                f"{base_url}/episodes/auto",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Auto benchmark completed!")
                print(f"  - Total combinations per prompt: {result['total_combinations']}")
                print(f"  - Total executions: {result['total_executions']}")
                print(f"  - Completed executions: {result['completed_executions']}")
                print(f"  - Status: {result['status']}")
                print(f"  - Created episodes: {len(result['created_episode_ids'])}")
                print(f"  - Episode IDs: {result['created_episode_ids']}")
                
            else:
                try:
                    error = response.json()
                    print(f"❌ Auto benchmark failed: {error}")
                except:
                    print(f"❌ Auto benchmark failed: {response.text}")
                    
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")

if __name__ == "__main__":
    print("=" * 60)
    print("EPISODE AUTO BENCHMARK TEST")
    print("=" * 60)
    print()
    print("NOTE: This will test ALL possible combinations of provider-model pairs")
    print("      for each MAS node (plan, validate, script).")
    print("      With N pairs, it will test N³ combinations per prompt.")
    print("      Update provider_model_pairs with actual valid combinations.")
    print()
    
    asyncio.run(test_episode_auto())