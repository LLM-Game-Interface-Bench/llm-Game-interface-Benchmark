"""
맵 데이터를 ASCII 형태로 변환하는 유틸리티
"""

from typing import List, Dict, Any
from common.schemas.game_request import GameState, MapData


class MapConverter:
    """게임 맵을 ASCII 형태로 변환"""

    # 기본 심볼 매핑
    DEFAULT_SYMBOLS = {
        0: ".",  # empty
        1: "P",  # player
        2: "#",  # wall
        3: "^",  # upstair
        4: "v",  # downstair
        5: "G",  # goal
    }

    @staticmethod
    def convert_layer_to_ascii(
        layer_data: List[List[int]], symbols: Dict[int, str] = None
    ) -> str:
        """단일 레이어를 ASCII로 변환"""
        if symbols is None:
            symbols = MapConverter.DEFAULT_SYMBOLS

        ascii_lines = []
        for row in layer_data:
            line = "".join(symbols.get(cell, "?") for cell in row)
            ascii_lines.append(line)

        return "\n".join(ascii_lines)

    @staticmethod
    def convert_map_to_ascii(map_data: MapData) -> str:
        """전체 맵을 ASCII로 변환"""
        # 인코딩에서 심볼 매핑 생성
        symbols = {}
        for name, value in map_data.encoding.items():
            if name == "empty":
                symbols[value] = "."
            elif name == "player":
                symbols[value] = "P"
            elif name == "wall":
                symbols[value] = "#"
            elif name == "upstair":
                symbols[value] = "^"
            elif name == "downstair":
                symbols[value] = "v"
            elif name == "goal":
                symbols[value] = "G"
            else:
                symbols[value] = "?"

        ascii_result = []
        for layer_idx, layer in enumerate(map_data.data):
            ascii_result.append(f"Layer {layer_idx}:")
            ascii_result.append(MapConverter.convert_layer_to_ascii(layer, symbols))
            ascii_result.append("")  # 빈 줄

        return "\n".join(ascii_result)

    @staticmethod
    def convert_game_state_to_ascii(game_state: GameState) -> str:
        """게임 상태를 ASCII로 변환"""
        ascii_map = MapConverter.convert_map_to_ascii(game_state.map)

        result = f"""## ASCII MAP VISUALIZATION

{ascii_map}

## LEGEND
. = Empty space (passable)
P = Player position
# = Wall (impassable)
^ = Upstairs (go to upper layer)
v = Downstairs (go to lower layer)
G = Goal (target destination)

## MAP INFO
Size: {game_state.map.width}x{game_state.map.height}
Layers: {game_state.map.layers}
Available Commands: {', '.join(game_state.api)}
"""
        return result


def format_map_for_llm(game_state: GameState, include_ascii: bool = True) -> str:
    """LLM용 맵 정보 포맷팅 (숫자 + ASCII 하이브리드)"""
    result = []

    # 기본 맵 정보
    result.append(f"## CURRENT GAME STATE")
    result.append(f"Map Size: {game_state.map.width}x{game_state.map.height}")
    result.append(f"Layers: {game_state.map.layers}")
    result.append("")

    # 인코딩 정보
    result.append("## TILE ENCODING")
    for name, value in game_state.map.encoding.items():
        result.append(f"- {name}: {value}")
    result.append("")

    if include_ascii:
        # ASCII 맵 추가
        ascii_map = MapConverter.convert_game_state_to_ascii(game_state)
        result.append(ascii_map)
        result.append("")

    # 숫자 맵 (기존 방식)
    result.append("## NUMERIC MAP DATA")
    for layer_idx, layer in enumerate(game_state.map.data):
        result.append(f"Layer {layer_idx}:")
        for row in layer:
            result.append(str(row))
        result.append("")

    return "\n".join(result)
