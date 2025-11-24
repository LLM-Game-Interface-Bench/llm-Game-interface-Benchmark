from pydantic import BaseModel, validator
from typing import List, Dict, Optional


class MapData(BaseModel):
    width: int
    height: int
    layers: int
    encoding: Dict[str, int]
    data: List[List[List[int]]]  # 3차원 배열: [layer][row][col]
    
    @validator('data')
    def validate_data_dimensions(cls, v, values):
        if 'layers' in values and 'height' in values and 'width' in values:
            layers, height, width = values['layers'], values['height'], values['width']
            
            if len(v) != layers:
                raise ValueError(f"Data layers count {len(v)} doesn't match layers {layers}")
            
            for layer_idx, layer in enumerate(v):
                if len(layer) != height:
                    raise ValueError(f"Layer {layer_idx} height {len(layer)} doesn't match height {height}")
                
                for row_idx, row in enumerate(layer):
                    if len(row) != width:
                        raise ValueError(f"Layer {layer_idx} row {row_idx} width {len(row)} doesn't match width {width}")
        
        return v


class GameState(BaseModel):
    map: MapData
    api: List[str]


class GameRequest(BaseModel):
    rule_prompt: Optional[str] = None
    user_prompt: str
    game_state: GameState
    target_llm_model: Optional[str] = None
    target_llm_provider: Optional[str] = None

class MasModelSpecificRequest(BaseModel):
    rule_prompt: Optional[str] = None
    user_prompt: str
    game_state: GameState
    plan_model: Optional[str] = None
    plan_provider: Optional[str] = None
    validation_model: Optional[str] = None
    validation_provider: Optional[str] = None
    script_model: Optional[str] = None
    script_provider: Optional[str] = None