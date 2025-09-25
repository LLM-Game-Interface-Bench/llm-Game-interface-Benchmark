from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Tuple

import requests
from pydantic import ValidationError

from schemas import CurrentState, SAMGenerateRequest, SAMGenerateResponse, UsageMetadata

_DEFAULT_STATE_DICT = {
    "tick": 0,
    "map": {
        "layout": [
            ["Floor", "Floor", "Floor"],
            ["Floor", "Wall", "Goal"],
            ["Floor", "Floor", "Floor"],
        ],
        "width": 3,
        "height": 3,
    },
    "player_location": {"x": 0, "y": 0},
}

_SYSTEM_PROMPT = """    
You are an intelligent game-playing agent. Your goal is to execute the user's natural language command within a 2D Unity game environment.
For that, you will generate lua scripts, that uses game api that has been exposed by the game environment. 

Do not include any flow control or other programming concepts into the script. The script should only be consistuted of commands, each of which will execute a single action, written
from top to bottom, in linear sequence.

Your output must be a dictionary, formatted in json, containing two entries.

"plan" is the first entry, containing a string, whose content is a short, concise, but complete natural language description of the plan, including user intent analysis, key objectives, and description of the script to be generated
"script" is the second entry, containing a multi-line string, where each line contains a command to be executed in lua

Your response must only contain this dictionary, as json string, in its raw form. Your response must not contain any pleasantries, explanatory text, markdown, backticks, etc.
Your response must not include markdown formatting.

Provided below are information on the game API.

You can access the game API via the global 'Game' variable.

There are four commands that you can give to the player.

Game.player:MoveRight();
Game.player:MoveLeft();
Game.player:MoveUp();
Game.player:MoveDown();

Each of which does exactly what it says it does: The command moves the player character into its respective direction by one tile.
If the movement is blocked by a wall, however, then no movement will occur.

Game state is a dictionary containing three entries.

"tick" is an integer that shows how much in-game time has passed.

"map" is a dict that contains all information about the current game map. 
The game map has "height" number of rows and "width" number of columns.
"layout" is a list whose entries are columns of the game map, from left to right. 
Each columns are themselves a list, containing info on the tiles of that column, from bottom to the top.
Essentially, this layout list is set such that when given a coordinate (x, y), layout[x][y] will access the tile at that coordinate
Moving up means ++y, Moving down means --y, Moving right means ++x, Moving left means --x

Tiles have 3 different types.
"Wall" is an impassable obstacle
"Floor" is passable
"Goal" is a tile that is specially designated as goal

"player" is a dict that contains an information about its position, whose "x" and "y" are coordinates of the player within the map layout
"""

_NEWLINE = "\n"
_DOUBLE_NEWLINE = _NEWLINE * 2


class _SamClient:
    def __init__(self) -> None:
        self.base_url = os.getenv("SAM_BASE_URL", "https://api.soonsoon.ai").rstrip("/")
        self.api_key = os.getenv("SAM_API_KEY")
        self.model_id = os.getenv("SAM_MODEL_ID", "gemini-2.5-flash")
        self.provider = os.getenv("SAM_PROVIDER", "gemini-text")
        try:
            self.timeout = float(os.getenv("SAM_TIMEOUT", "30"))
        except ValueError:
            self.timeout = 30.0
        self._session = requests.Session()

    def generate(self, messages: List[Dict[str, str]]):
        if not self.api_key:
            return None
        payload = {
            "messages": messages,
            "model_id": self.model_id,
            "provider": self.provider,
        }
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key,
        }
        url = f"{self.base_url}/generate/text"
        
        print(payload, headers)

        try:
            response = self._session.post(url, json=payload, headers=headers, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(repr(e))
            return None


class PromptService:
    def __init__(self) -> None:
        self._client = _SamClient()

    def build_messages(self, request: SAMGenerateRequest, state: CurrentState) -> List[Dict[str, str]]:
        rag_examples = None
        user_command = request.prompt.strip()
        game_state = self._format_state(state)
        user_content = f"{_SYSTEM_PROMPT}\nRAG Examples: {rag_examples}\nUser Command: {user_command}\nInitial Game State: {game_state}"
        return [
            {"role": "user", "content": user_content},
        ]

    def generate_plan(self, request: SAMGenerateRequest) -> SAMGenerateResponse:
        state = self._resolve_state(request.current_state)
        messages = self.build_messages(request, state)
        llm_response = self._client.generate(messages)
        plan, script_lines, raw_text = self._interpret_response(llm_response)
        usage = self._extract_usage(llm_response)
        model_id = self._select_model_id(llm_response)
        provider = self._select_provider(llm_response)
        return SAMGenerateResponse(
            plan=plan,
            script=script_lines,
            response=raw_text,
            model_id=model_id,
            provider=provider,
            usage_metadata=usage,
        )

    def _resolve_state(self, state: Optional[CurrentState]) -> CurrentState:
        if state is not None:
            return state
        try:
            return CurrentState.model_validate(_DEFAULT_STATE_DICT)
        except ValidationError:
            fallback = {
                "map": {"layout": [["Floor"]], "width": 1, "height": 1},
                "player_location": {"x": 0, "y": 0},
            }
            return CurrentState.model_validate(fallback)

    def _format_state(self, state: CurrentState) -> str:
        state_dict = state.model_dump(by_alias=True)
        formatted_state = json.dumps(state_dict, ensure_ascii=False, indent=2)
        return formatted_state

    def _interpret_response(self, llm_response) -> Tuple[str, List[str], str]:
        if isinstance(llm_response, dict):
            candidate_text = llm_response.get("response", "") or ""
        elif llm_response and hasattr(llm_response, "text"):
            candidate_text = getattr(llm_response, "text", "") or ""
        else:
            candidate_text = ""

        parsed = self._parse_json_block(candidate_text)
        if parsed:
            plan = parsed.get("plan", "")
            script_raw = parsed.get("script", "")
        else:
            plan = self._stub_plan(candidate_text)
            script_raw = self._stub_script()

        script_lines = [line.strip() for line in script_raw.splitlines() if line.strip()]
        if not script_lines:
            script_lines = self._stub_script().splitlines()
        raw_text = candidate_text or json.dumps({"plan": plan, "script": _NEWLINE.join(script_lines)})
        return plan, script_lines, raw_text

    def _parse_json_block(self, text: str):
        if not text:
            return None
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        snippet = text[start : end + 1]
        try:
            return json.loads(snippet)
        except json.JSONDecodeError:
            return None

    def _stub_plan(self, candidate_text: str) -> str:
        if candidate_text:
            return candidate_text.strip().splitlines()[0][:200]
        return "Move towards the objective while avoiding obstacles."

    def _stub_script(self) -> str:
        return _NEWLINE.join(["Game.player:MoveRight()", "Game.player:MoveUp()"])

    def _extract_usage(self, llm_response) -> UsageMetadata:
        usage_payload = None
        if isinstance(llm_response, dict):
            usage_payload = llm_response.get("usageMetadata") or llm_response.get("usage_metadata")
        if isinstance(usage_payload, dict):
            return UsageMetadata(
                prompt_token_count=usage_payload.get("promptTokenCount", 0),
                candidates_token_count=usage_payload.get("candidatesTokenCount", 0),
                total_token_count=usage_payload.get("totalTokenCount", 0),
            )
        return UsageMetadata()

    def _select_model_id(self, llm_response) -> str:
        if isinstance(llm_response, dict) and llm_response.get("model_id"):
            return llm_response["model_id"]
        return self._client.model_id if self._client.api_key else "sam-stub-model"

    def _select_provider(self, llm_response) -> str:
        if isinstance(llm_response, dict) and llm_response.get("provider"):
            return llm_response["provider"]
        return self._client.provider if self._client.api_key else "sam-stub"
