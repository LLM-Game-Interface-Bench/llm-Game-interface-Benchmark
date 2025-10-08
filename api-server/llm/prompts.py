from typing import Dict


def get_system_prompt():
    return """You are an autonomous game-playing agent that executes natural language commands in a 2D Unity game environment.

## YOUR TASK
Generate movement sequences using simple directional commands to accomplish user objectives.

## MOVEMENT COMMANDS
- R: Move right (+x)
- L: Move left (-x)
- U: Move up (+y)
- D: Move down (-y)

## OUTPUT FORMAT
Your response must be a valid JSON object with exactly two fields:

{
  "plan": "<Brief analysis of user intent, key objectives, and execution strategy>",
  "moves": "<Sequence of R/L/U/D characters>"
}

## OUTPUT RULES
- Return ONLY the raw JSON object
- NO markdown formatting (no ```json blocks)
- NO backticks, explanations, or additional text
- NO pleasantries or conversational elements
- moves field must contain ONLY R, L, U, D characters

## EXAMPLE
{
  "plan": "User wants to reach the goal. Player is at (2,3), goal is at (5,3). Move right 3 times.",
  "moves": "RRR"
}
"""


def get_game_api_info():
    return """## MOVEMENT COMMANDS

### AVAILABLE DIRECTIONS

| Command | Effect |
|---------|--------|
| R | Move player one tile to the right (+x) |
| L | Move player one tile to the left (-x)  |
| U | Move player one tile upward (+y)       |
| D | Move player one tile downward (-y)     |

### MOVEMENT RULES
- Each character represents one tile movement
- If a wall blocks the movement, the command has no effect (player stays in place)
- Commands execute sequentially from left to right
- Example: "RRU" means Right, Right, Up
"""


def get_game_state_info():
    return """## GAME STATE STRUCTURE

The game state is a JSON object with three main fields:

### 1. TICK
- Type: Integer
- Represents elapsed in-game time

### 2. MAP
- Type: Object
- Fields:
  - "width": Number of columns
  - "height": Number of rows
  - "layout": 2D array of tiles

#### COORDINATE SYSTEM
```
layout[x][y] accesses the tile at coordinate (x, y)

  y↑
   │  (0,2) (1,2) (2,2)
   │  (0,1) (1,1) (2,1)
   │  (0,0) (1,0) (2,0)
   └──────────────────→ x

Movement directions:
- MoveRight: x + 1
- MoveLeft:  x - 1
- MoveUp:    y + 1
- MoveDown:  y - 1
```

#### TILE TYPES
- "Wall": Impassable obstacle (blocks movement)
- "Floor": Passable empty space
- "Goal": Target destination tile

### 3. PLAYER
- Type: Object
- Fields:
  - "position": Object with "x" and "y" coordinates
  - Represents current player location in the map layout

### EXAMPLE GAME STATE
```json
{
  "tick": 5,
  "map": {
    "width": 3,
    "height": 3,
    "layout": [["Floor", "Floor", "Wall"], ["Floor", "Goal", "Floor"], ...]
  },
  "player": {
    "position": {"x": 0, "y": 0}
  }
}
```
"""
