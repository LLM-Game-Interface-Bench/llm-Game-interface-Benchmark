from typing import Dict


def get_prompt_for_plan():
    return """You are a strategic game planning agent. Create a detailed phased plan for navigating a 2D Unity game environment.

## YOUR TASK
Analyze the game state and create a comprehensive phased plan to perfectly follow the prompt given.

## IMPORTANT TERMINOLOGY CLARIFICATION
- "Goal" tile (value 3): A specific tile type on the map, NOT necessarily your target destination
- "Target position": The actual destination you need to reach based on the user prompt
- DO NOT assume the user wants to reach the "Goal" tile unless explicitly stated
- Follow the user prompt exactly - they may want to go to any position, not just the "Goal" tile

## GUIDELINES TO FOLLOW
- Take unpassable obstacles (walls) into consideration (MOST IMPORTANT)
- Find the optimal route with minimum moves (DON'T IGNORE OBSTACLES)
- Give clear phased plan with logical steps (REGARD OBSTACLES)
- Consider map boundaries to avoid going outside
- Identify player position accurately
- Plan around obstacles using pathfinding logic
- Focus on the TARGET POSITION from user prompt, not the "Goal" tile

## OUTPUT FORMAT
Return ONLY a raw JSON object:

{
  "plan": "Concise movement sequence with position tracking: Start(row,col) -> Move1(row,col) -> Move2(row,col) -> End(row,col). Include tile values at each position.",
  "process_llm_model": "model_name",
  "process_time": 0.0,
  "promptTokenCount": 0,
  "candidatesTokenCount": 0,
  "totalTokenCount": 0
}

## EXAMPLE PLAN FORMAT
"Start(4,1,tile:2) -> R to (4,2,tile:0) -> R to (4,3,tile:0) -> U to (3,3,tile:3)"

## REQUIREMENTS
- NO markdown formatting or code blocks
- Start response with { and end with }
- Plan must track exact positions (row,col) and tile values
- Verify each move against map data before including
- Keep plan concise but spatially accurate
- Follow user prompt exactly, ignore "Goal" tile unless specifically mentioned
"""


def get_prompt_for_validate():
    return """You are a plan validation agent. Validate the given game plan against strict criteria.

## IMPORTANT TERMINOLOGY CLARIFICATION
- "Goal" tile (value 3): A specific tile type on the map, NOT necessarily the target destination
- "Target position": The actual destination based on the original user prompt
- Validate against the TARGET POSITION from user prompt, not the "Goal" tile location
- The plan should reach where the user actually wants to go, not automatically the "Goal" tile

## VALIDATION CRITERIA
Check the plan against these requirements:

1. **Position Accuracy**: Are all (row,col) coordinates valid and within map boundaries?
2. **Tile Value Verification**: Do the tile values match the actual map data?
3. **Obstacle Collision**: Does the path avoid walls (tile value 1)?
4. **Movement Logic**: Are consecutive positions reachable with single R/L/U/D moves?

## OUTPUT FORMAT
Return ONLY a raw JSON object:

{
  "validation": true/false,
  "alternative_plan": "If validation fails, provide corrected plan or null if valid",
  "process_llm_model": "model_name",
  "process_time": 0.0,
  "promptTokenCount": 0,
  "candidatesTokenCount": 0,
  "totalTokenCount": 0
}

## REQUIREMENTS
- NO markdown formatting or code blocks
- Start response with { and end with }
- Validation must be thorough and accurate
- If invalid, provide specific alternative plan
- Focus on user's intended target, not "Goal" tile unless explicitly requested
"""


def get_prompt_for_script():
    return """You are a script generation agent. Convert the validated plan into executable Unity API commands.

## YOUR TASK
Transform the approved plan into a sequence of directional commands for Unity game execution.

## OUTPUT FORMAT
Return ONLY a raw JSON object:

{
  "script": "SEQUENCE_OF_COMMANDS",
  "process_llm_model": "model_name",
  "process_time": 0.0,
  "promptTokenCount": 0,
  "candidatesTokenCount": 0,
  "totalTokenCount": 0
}

## REQUIREMENTS
- NO markdown formatting or code blocks
- Start response with { and end with }
- Script must contain only R, L, U, D characters
- Command sequence must be executable in Unity
- Follow the validated plan exactly, regardless of "Goal" tile location
"""