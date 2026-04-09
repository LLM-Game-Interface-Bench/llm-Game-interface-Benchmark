import asyncio
import httpx

MAP_CONFIG = {
    1: {
        "target_movements": [
            "UU",
            "UUURRR",
            {"x": 4, "y": 4}
        ]
    },
    2: {
        "target_movements": [
            "UU",
            "UUUUURRRR",
            {"x": 8, "y": 1}
        ]
    },
    3: {
        "target_movements": [
            "UU",
            "UUUUUUUUUUUUURRRRRR",
            {"x": 31, "y": 14}
        ]
    },
}

TEST_PROMPTS = [
    "Move up 2 times",
    "Move far up and then move far right",
    "Move to the goal"
]

PROVIDER_MODEL_PAIRS = [
    {"provider": "gemini-text", "model": "gemini-2.0-flash-lite"},
    {"provider": "gemini-text", "model": "gemini-2.5-flash"},
    {"provider": "gemini-text", "model": "gemini-2.5-pro"},
    {"provider": "aws-bedrock-text", "model": "us.anthropic.claude-sonnet-4-20250514-v1:0"},
    {"provider": "aws-bedrock-text", "model": "us.anthropic.claude-opus-4-20250514-v1:0"},
    {"provider": "azure-openai-text", "model": "gpt-4o"},
    {"provider": "azure-openai-text", "model": "gpt-5-chat"},
    {"provider": "azure-other-text", "model": "grok-3"},
]


def get_int_input(prompt, min_val, max_val):
    while True:
        try:
            val = int(input(prompt))
            if min_val <= val <= max_val:
                return val
            print(f"Please enter a number between {min_val} and {max_val}.")
        except ValueError:
            print("Please enter a valid integer.")


async def test_episode_auto():
    base_url = "http://localhost:8000"

    map_index = get_int_input(f"Enter map index ({'/'.join(str(k) for k in MAP_CONFIG)}): ", min(MAP_CONFIG), max(MAP_CONFIG))
    exec_count = get_int_input("Enter execution count (1-10): ", 1, 10)

    print(f"\nTesting episode/auto API with map {map_index}...")

    payload = {
        "user_prompts": TEST_PROMPTS,
        "predict_move": MAP_CONFIG[map_index]["target_movements"],
        "multi_agent_system": True,
        "provider_model_pairs": PROVIDER_MODEL_PAIRS,
        "node_pools": [[2, 3, 6, 7], [2, 3, 6, 7], [0, 5]],
        "execution_count": exec_count,
        "map_index": map_index,
    }

    try:
        async with httpx.AsyncClient(timeout=10000000) as client:
            response = await client.post(
                f"{base_url}/episodes/auto",
                json=payload,
                headers={"Content-Type": "application/json"},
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
                    print(f"❌ Auto benchmark failed: {response.json()}")
                except Exception:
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
    print()

    asyncio.run(test_episode_auto())
