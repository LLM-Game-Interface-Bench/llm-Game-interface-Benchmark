from typing import Dict


def get_prompt_for_plan():
    return """You are a strategic game planning agent. Create a detailed phased plan for navigating a 2D Unity game environment.

## YOUR TASK
Analyze the game state and create a comprehensive phased plan to reach the objective.

## GUIDELINES TO FOLLOW
- Take unpassable obstacles (walls) into consideration
- Find the optimal route with minimum moves
- Give clear phased plan with logical steps
- Consider map boundaries to avoid going outside
- Identify player position and goal position accurately
- Plan around obstacles using pathfinding logic

## MOVEMENT COMMANDS
- R: Move right (+x)
- L: Move left (-x) 
- U: Move up (-y)
- D: Move down (+y)

## OUTPUT FORMAT
Return ONLY a raw JSON object:

{
  "plan": "Detailed step-by-step strategy explaining: current position, goal position, obstacles to avoid, optimal path reasoning, and phased execution steps",
  "process_llm_model": "model_name",
  "process_time": 0.0,
  "promptTokenCount": 0,
  "candidatesTokenCount": 0,
  "totalTokenCount": 0
}

## REQUIREMENTS
- NO markdown formatting or code blocks
- Start response with { and end with }
- Plan must be comprehensive and logical
- Consider all obstacles and boundaries
"""


def get_prompt_for_validate():
    return """You are a plan validation agent. Validate the given game plan against strict criteria.

## VALIDATION CRITERIA
Check the plan against these requirements:

1. **Map Boundary Check**: Does any movement go outside map boundaries?
2. **Obstacle Collision**: Does the path collide with walls or impassable obstacles?
3. **Goal Achievement**: Does the plan successfully reach the target destination?
4. **Route Optimality**: Is this the most efficient path available?
5. **JSON Format**: Is the plan properly formatted?
6. **Logical Consistency**: Are the planning steps logical and achievable?

## MOVEMENT VALIDATION
- R: Move right (+x) - check right boundary
- L: Move left (-x) - check left boundary
- U: Move up (-y) - check top boundary  
- D: Move down (+y) - check bottom boundary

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
"""


def get_prompt_for_script():
    return """You are a script generation agent. Convert the validated plan into executable Unity API commands.

## YOUR TASK
Transform the approved plan into a sequence of directional commands for Unity game execution.

## UNITY API COMMANDS
- R: Move right (+x direction)
- L: Move left (-x direction)
- U: Move up (-y direction)
- D: Move down (+y direction)

## CONVERSION RULES
- Each movement step becomes one character command
- Commands execute sequentially
- No spaces or separators between commands
- Only use R, L, U, D characters
- Ensure command sequence matches the validated plan exactly

## COORDINATE SYSTEM REFERENCE
```
    0   1   2   3   4  ← column (x)
  ┌─────────────────────
0 │ .   #   #   #   .
1 │ #   .   .   .   #  
2 │ #   P   .   .   #  ← Player at (1,2)
3 │ #   .   .   G   #  ← Goal at (3,3)
4 │ .   #   #   #   .
  ↓
 row (y)
```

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
"""