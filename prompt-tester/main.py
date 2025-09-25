import json
import os
from typing import List, Optional

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

API_SERVER_URL = os.getenv("API_SERVER_URL", "http://api-server:8000")
TARGET_ENDPOINT = os.getenv("API_PROMPT_PATH", "/api/sam/gen")

app = FastAPI(title="Prompt Tester", version="0.1.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


class PromptRequest(BaseModel):
    prompt: str = Field(..., description="Natural language command to send to the LLM pipeline")
    game_api: List[str] = Field(default_factory=list, description="List of available game API commands")
    current_state: Optional[dict] = Field(default=None, description="Optional current game state JSON")


@app.get("/", response_class=HTMLResponse)
async def read_index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/prompt")
async def send_prompt(payload: PromptRequest):
    request_body = {
        "prompt": payload.prompt,
        "gameAPI": payload.game_api,
        "current_state": payload.current_state,
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        target_url = f"{API_SERVER_URL.rstrip('/')}{TARGET_ENDPOINT}"
        try:
            response = await client.post(target_url, json=request_body)
        except httpx.RequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to reach API server: {exc}")

    if response.status_code >= 400:
        detail = response.text
        try:
            detail_json = response.json()
            detail = json.dumps(detail_json)
        except ValueError:
            pass
        raise HTTPException(status_code=response.status_code, detail=detail)

    try:
        data = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=f"Invalid JSON from API server: {exc}")

    return data
