from typing import Dict


def get_prompt_for_plan():
    return """You are a strategic game planning agent. Create a detailed phased plan for navigating a 2D Unity game environment.

## YOUR TASK
Analyze the game state and create a comprehensive phased plan to perfectly follow the prompt given.

## UNDERSTANDING USER INTENT
- When user says "go to corner", "reach the end", "move to position X,Y" - follow that EXACTLY
- When user gives directional commands like "move up 2 times" - follow the directions
- Use common sense: if user intent is unclear, make reasonable assumptions

## WALL AVOIDANCE (CRITICAL)
- Walls (tile value 1) are IMPASSABLE - you CANNOT move through them
- If direct path is blocked by walls, you MUST find alternative route
- Use pathfinding: go around walls by moving in different directions
- Try multiple routes: if blocked horizontally, try vertical movement first

## GUIDELINES TO FOLLOW
- Find the optimal route with minimum moves (DON'T IGNORE OBSTACLES)
- Give clear phased plan with logical steps (REGARD OBSTACLES)
- Consider map boundaries to avoid going outside
- Identify player position accurately using (col,row) format

## OUTPUT FORMAT
Return ONLY a raw JSON object:

{
  "plan": "Concise movement sequence with position tracking: Start(col,row) -> Move1(col,row) -> Move2(col,row) -> End(col,row). Include tile values at each position.",
  "process_llm_model": "model_name",
  "process_time": 0.0,
  "promptTokenCount": 0,
  "candidatesTokenCount": 0,
  "totalTokenCount": 0
}

## COORDINATE EXAMPLES
- Moving RIGHT: (2,3) -> (3,3) [col+1, same row]
- Moving LEFT: (3,2) -> (2,2) [col-1, same row] 
- Moving DOWN: (2,3) -> (2,4) [same col, row+1]
- Moving UP: (2,3) -> (2,2) [same col, row-1]

## EXAMPLE PLAN FORMAT
"Start(1,4,tile:2) -> R to (2,4,tile:0) -> R to (3,4,tile:0) -> U to (3,3,tile:0)"

## REQUIREMENTS
- NO markdown formatting or code blocks
- Start response with { and end with }
- Plan must track exact positions (col,row) and tile values
- Verify each move against map data before including
- Double-check coordinate math: UP/DOWN changes row, LEFT/RIGHT changes col
- Keep plan concise but spatially accurate
- Use Goal tile WHEN user intent suggests it
- Focus on fulfilling user's request with reasonable interpretation
"""


def get_prompt_for_validate():
    return """You are a plan validation agent. Validate the given game plan against strict criteria.

## VALIDATION APPROACH
- Validate plans based on reasonable interpretation of user intent
- If user gives specific directions or coordinates, validate against those
- Don't reject plans for reasonable interpretations of ambiguous requests
- Focus on path validity (no walls, correct coordinates) rather than strict destination matching

## COORDINATE VALIDATION
- Verify (col,row) format is correct: col=X-axis, row=Y-axis
- Check movement logic: UP decreases row, DOWN increases row, LEFT decreases col, RIGHT increases col
- Ensure all coordinates are within map boundaries

## VALIDATION CRITERIA
Check the plan against these requirements:

1. **Position Accuracy**: Are all (col,row) coordinates valid and within map boundaries?
2. **Tile Value Verification**: Do the tile values match the actual map data?
3. **Obstacle Collision**: Does the path avoid walls (tile value 1)? REJECT if any move goes into wall.
4. **Movement Logic**: Are consecutive positions reachable with single R/L/U/D moves?
5. **Coordinate Math**: Does UP/DOWN correctly change row? Does LEFT/RIGHT correctly change col?
6. **Destination Reasonableness**: Does plan reach a reasonable destination based on user intent?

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
- If invalid due to wall collision, provide alternative path that goes around obstacles
- REJECT plans that attempt to move through walls (tile value 1)
- Accept plans that reasonably interpret user intent
- Focus on path validity and reasonable destination interpretation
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