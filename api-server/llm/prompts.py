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
- "layers": Number of map layers (usually 2 for multi-level games) *WE WONT USE THIS FOR NOW. ITS SINGLE LAYER
- "encoding": Dictionary mapping tile names to numeric values
- "data": new-line seperated character sequence containing tile values translated to ascii letter 

#### COORDINATE SYSTEM
```
data[layer][column][row] accesses the tile at position (column, row)

    0   1   2   3   4  ← column index
  ┌─────────────────────
0 │ .   #   #   #   .
1 │ #   .   .   .  #  
2 │ #   P   .   .   #  ← Player(P) at (1,2), Goal(G) at (3,2)
3 │ #   .   .   G   #
4 │ .   #   #   #   .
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
- 1: Wall (impassable obstacle)
- 2: Player current position
- 3: Goal (target destination)

Complete solution: "RRU"

### EXAMPLE GAME STATE
```json
{
  "map": {
    "width": 5,
    "height": 5,
    "layers": 1,
    "encoding": {
      "empty": 0,
      "player": 2,
      "wall": 1,
      "goal": 3
    },
    "data": [
      [
        .###.
        #...#
        #P..#
        #..G#
        .###.
      ]
    ]
  }
}
```
"""
