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

The game state contains a map object with the following structure:

### MAP OBJECT
- "width": Number of columns in the map
- "height": Number of rows in the map  
- "layers": Number of map layers (usually 2 for multi-level games)
- "encoding": Dictionary mapping tile names to numeric values
- "data": 3D array [layer][row][column] containing numeric tile values

#### COORDINATE SYSTEM
```
data[layer][row][column] accesses the tile at (column, row) on specified layer

  row↓
   │  [0,0] [0,1] [0,2]
   │  [1,0] [1,1] [1,2]
   │  [2,0] [2,1] [2,2]
   └──────────────────→ column

Movement directions:
- R (Right): column + 1
- L (Left):  column - 1
- U (Up):    row - 1  
- D (Down):  row + 1
```

#### TILE ENCODING
Tiles are represented by numeric values defined in the encoding dictionary:
- 0: Empty space (passable)
- 1: Player current position
- 2: Wall (impassable obstacle)
- 3: Upstair (layer transition up)
- 4: Downstair (layer transition down)
- 5: Goal (target destination)

#### MULTI-LAYER MAPS
- Layer 0: Ground level
- Layer 1: Upper level
- Use upstair (3) and downstair (4) to move between layers
- Player position (1) appears on current layer
- Goal (5) may be on any layer

### EXAMPLE GAME STATE
```json
{
  "map": {
    "width": 5,
    "height": 5,
    "layers": 2,
    "encoding": {
      "empty": 0,
      "player": 1,
      "wall": 2,
      "upstair": 3,
      "downstair": 4,
      "goal": 5
    },
    "data": [
      [
        [0, 2, 2, 2, 0],
        [2, 1, 0, 3, 2],
        [2, 0, 0, 0, 2]
      ],
      [
        [0, 0, 0, 2, 0],
        [0, 0, 2, 5, 2],
        [0, 0, 2, 4, 2]
      ]
    ]
  }
}
```
"""
