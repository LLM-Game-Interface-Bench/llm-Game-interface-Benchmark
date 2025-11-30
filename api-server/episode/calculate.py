from common.schemas.game_request import GameRequest, GameState, MapData
from common.schemas.game_response import GameResponse
from typing import List, Optional, Union

def _astar_pathfinding(start: tuple, goal: tuple, game_map: list) -> list:
    """A* pathfinding algorithm to find optimal path"""
    import heapq
    
    height, width = len(game_map), len(game_map[0])
    
    def heuristic(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
    
    def get_neighbors(pos):
        neighbors = []
        for dx, dy in [(0,1), (1,0), (0,-1), (-1,0)]:
            nx, ny = pos[0] + dx, pos[1] + dy
            if 0 <= nx < height and 0 <= ny < width and game_map[nx][ny] != 1:
                neighbors.append((nx, ny))
        return neighbors
    
    open_set = [(0, start)]
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    
    while open_set:
        current = heapq.heappop(open_set)[1]
        
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            return path[::-1]
        
        for neighbor in get_neighbors(current):
            tentative_g = g_score[current] + 1
            
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f_score[neighbor], neighbor))
    
    return []  # No path found
    
def _path_to_moves(path: list) -> list:
    """Convert path coordinates to move commands"""
    if len(path) < 2:
        return []
    
    moves = []
    for i in range(1, len(path)):
        prev_pos = path[i-1]
        curr_pos = path[i]
        
        dy = curr_pos[0] - prev_pos[0]  # row difference
        dx = curr_pos[1] - prev_pos[1]  # col difference
        
        if dy == -1:  # up
            moves.append('u')
        elif dy == 1:  # down
            moves.append('d')
        elif dx == -1:  # left
            moves.append('l')
        elif dx == 1:  # right
            moves.append('r')
    
    return moves

def _parse_script_moves(script: str) -> list:
    """Parse script to extract actual move commands"""
    if not script:
        return []
    
    move_commands = ['r', 'l', 'u', 'd']
    moves = []
    
    script_chars = list(script)
    
    for char in script_chars:
        char = char.lower()
        if char in move_commands:
            moves.append(char)
    
    return moves

def _compare_move_sequences(optimal_moves: list, actual_moves: list) -> dict:
    """Compare optimal and actual move sequences"""
    
    # Check if sequences are identical
    exact_match = optimal_moves == actual_moves
    
    # Calculate similarity score
    min_len = min(len(optimal_moves), len(actual_moves))
    matching_moves = sum(1 for i in range(min_len) if optimal_moves[i] == actual_moves[i])
    
    if len(optimal_moves) == 0:
        similarity = 1.0 if len(actual_moves) == 0 else 0.0
    else:
        similarity = matching_moves / len(optimal_moves)
    
    return {
        'exact_match': exact_match,
        'similarity': similarity,
        'matching_moves': matching_moves,
        'optimal_length': len(optimal_moves),
        'actual_length': len(actual_moves)
    }

def calculate_scores(script_info: dict, game_state: GameState, last_position: dict, predict: Union[dict, str]) -> dict:
    """Calculate comprehensive score using A* algorithm for optimal path comparison"""

    goal_pos = script_info['goal_pos']
    init_pos = script_info['player_pos']
    
    # Convert positions to tuple format for A* (row, col)
    # Input positions are in (col, row) format, need to swap for A*
    start_tuple = (init_pos[1], init_pos[0])  # swap col,row to row,col
    goal_tuple = (goal_pos[1], goal_pos[0])  # swap col,row to row,col
    # last_position is {'x': col, 'y': row}, convert to (row, col)
    last_tuple = (last_position['y'], last_position['x'])
    
    # Handle predict parameter
    if isinstance(predict, dict):
        # For dict: measure manhattan distance between last_position and predict
        predict_tuple = (predict['y'], predict['x'])
        manhattan_dist = abs(last_tuple[0] - predict_tuple[0]) + abs(last_tuple[1] - predict_tuple[1])
        max_dist = len(game_state.map.data[0]) + len(game_state.map.data[0][0])
        predict_score = max(0, 1.0 - (manhattan_dist / max_dist))
    else:
        # For string: compare script similarity
        script_content = script_info.get('script', '')
        script_moves = _parse_script_moves(script_content)
        predict_moves = _parse_script_moves(predict)
        comparison = _compare_move_sequences(script_moves, predict_moves)
        predict_score = comparison['similarity']
    
    # Get actual game map from game_state
    game_map = game_state.map.data[0]  # Use first layer of the map
    
    # Calculate optimal path using A*
    optimal_path = _astar_pathfinding(start_tuple, last_tuple, game_map)
    optimal_move_sequence = _path_to_moves(optimal_path)
    
    # Extract actual moves from script
    script_content = script_info.get('script', '')
    actual_move_sequence = _parse_script_moves(script_content)
    
    # Compare move sequences
    move_comparison = _compare_move_sequences(optimal_move_sequence, actual_move_sequence)
    
    # Distance efficiency score (compare actual vs optimal moves)
    distance_score = move_comparison['similarity']
    
    # Token efficiency score
    token_efficiency = max(0, 1.0 - (script_info['token'] / 10000))

    # Time efficiency score
    time_efficiency = max(0, 1.0 - (script_info['generation_time'] / 100))
    
    # Weighted final score
    final_score = (
        predict_score * 0.45 +
        distance_score * 0.2 +
        token_efficiency * 0.1 +
        time_efficiency * 0.25
    )
    
    return {
        'success': predict_score,
        'distance_score': distance_score,
        'token_score': token_efficiency,
        'time_score': time_efficiency,
        'score': final_score
    }