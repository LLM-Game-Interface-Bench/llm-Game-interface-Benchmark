from typing import Dict


def get_system_prompt():
    return """You are an autonomous game-playing agent that executes natural language commands in a 2D Unity game environment.

## YOUR TASK
Generate movement sequences using simple directional commands to accomplish user objectives.

## MOVEMENT COMMANDS
- R: Move right (+x)
- L: Move left (-x)
- U: Move up (-y)
- D: Move down (+y)

## CRITICAL OUTPUT FORMAT RULES
Your response must be EXACTLY a raw JSON object with two fields:

{
  "plan": "<Brief analysis of user intent, key objectives, and execution strategy>",
  "moves": "<Sequence of R/L/U/D characters>"
}

## STRICT OUTPUT REQUIREMENTS
- Return ONLY the raw JSON object - nothing else
- ABSOLUTELY NO markdown formatting
- ABSOLUTELY NO ```json blocks or any backticks
- ABSOLUTELY NO explanations before or after the JSON
- ABSOLUTELY NO pleasantries or conversational elements
- moves field must contain ONLY R, L, U, D characters
- Start your response immediately with { and end with }

## CORRECT EXAMPLE
{
  "plan": "User wants to reach the goal. Player is at (2,3), goal is at (5,3). Move right 3 times.",
  "moves": "RRR"
}

## WRONG EXAMPLES (DO NOT DO THIS)
```json
{
  "plan": "...",
  "moves": "..."
}
```

Here is the solution:
{
  "plan": "...",
  "moves": "..."
}
"""


def get_game_api_info():
    return """## MOVEMENT COMMANDS

### AVAILABLE DIRECTIONS

| Command | Effect |
|---------|--------|
| R | Move player one tile to the right (+x) |
| L | Move player one tile to the left (-x)  |
| U | Move player one tile upward (-y)       |
| D | Move player one tile downward (+y)     |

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
data[layer][row][column] accesses the tile at position (column, row)

    0   1   2   3   4  ← column index
  ┌─────────────────────
0 │ 0   2   2   2   0
1 │ 2   0   0   0   2  
2 │ 2   1   0   3   2  ← Player(1) at (1,2), Upstair(3) at (3,2)
3 │ 2   0   0   3   2
4 │ 0   2   2   2   0
  ↓
 row index

Position format: (column, row)
- Player at (1,2) means data[layer][2][1]
- Goal at (3,1) means data[layer][1][3]

Movement directions:
- R (Right): column + 1 (move right in the grid)
- L (Left):  column - 1 (move left in the grid)
- U (Up):    row - 1 (move up in the grid)
- D (Down):  row + 1 (move down in the grid)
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
- Player position (1) appears on current layer only
- Goal (5) may be on any layer

#### LAYER TRANSITION MECHANICS
- Upstair (3): When player moves onto this tile, they automatically transition to the next layer up
- Downstair (4): When player moves onto this tile, they automatically transition to the next layer down
- Layer transitions happen AUTOMATICALLY when stepping on stair tiles
- After transition, player appears at the same (row, column) position on the new layer
- You can only move between adjacent layers (0↔1)

#### PATHFINDING STRATEGY FOR MULTI-LAYER MAPS
1. Identify current player position and layer
2. Identify goal position and layer
3. If goal is on different layer:
   - Find path to appropriate stair tile on current layer
   - Move to stair tile (automatic layer transition)
   - Find path from stair position to goal on target layer
4. If goal is on same layer: direct pathfinding

### MULTI-LAYER PATHFINDING EXAMPLE
Player at (1,2) on Layer 0, Goal at (3,1) on Layer 1:

Step 1: Player needs to reach upstair at (3,2) on Layer 0
- Current: (1,2) → Target: (3,2)
- Path: R, R (move right twice)

Step 2: Step on upstair - automatic transition to Layer 1
- Player now at (3,2) on Layer 1

Step 3: Move to goal at (3,1) on Layer 1
- Current: (3,2) → Target: (3,1)
- Path: U (move up once)

Complete solution: "RRU"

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
        [2, 0, 0, 0, 2],
        [2, 1, 0, 3, 2],
        [2, 0, 0, 3, 2],
        [0, 2, 2, 2, 0]
      ],
      [
        [0, 0, 0, 2, 0],
        [0, 0, 2, 5, 2],
        [0, 0, 2, 4, 2],
        [0, 0, 2, 4, 2],
        [0, 0, 0, 2, 0]
      ]
    ]
  }
}
```
"""
