# LLM Game Interface - Product Requirements Document (PRD)

## Overview

This document outlines the architecture and implementation approach for integrating Large Language Models (LLMs) with game environments, based on the KNU-with-Soonsoon project. Future LLM game interface projects must maintain this pipeline configuration and use the SAM API for LLM invocation.

## Architecture Components

### 1. Communication Layer
- **Named Pipe Communication**: Bidirectional communication between Python LLM client and Unity game server
- **Pipe Name**: `\\.\pipe\UnityNamedPipe`
- **Protocol Markers**:
  - `__SOC__`: Start of conversation marker
  - `__EOM__`: End of message marker

### 2. LLM Integration (MANDATORY: SAM API)

#### SAM API Configuration
```python
import requests

# API Configuration
BASE_URL = "https://api.soonsoon.ai"
API_KEY = "YOUR_API_KEY"  # From dashboard
headers = {
    "X-API-Key": API_KEY, 
    "Content-Type": "application/json"
}

# LLM Invocation
def call_sam_api(messages, model_id="gemini-2.0-flash-lite"):
    response = requests.post(f"{BASE_URL}/generate/text", 
        headers=headers, 
        json={
            "messages": messages,
            "model_id": model_id,
            "provider": "gemini-text"
        })
    return response.json()["response"]
```

#### Supported Models
- `gemini-2.0-flash-lite`
- `gemini-2.5-flash`
- `gemini-2.5-pro`

### 3. System Prompt Structure

#### Core System Prompt
```python
def get_system_prompt():
    return """
You are an intelligent game-playing agent. Your goal is to execute the user's natural language command within a game environment.
You will generate scripts that use game API exposed by the game environment.

Do not include any flow control or other programming concepts into the script. The script should only be constituted of commands, each of which will execute a single action, written from top to bottom, in linear sequence.

Your output must be a dictionary, formatted in json, containing two entries:
- "plan": A short, concise, but complete natural language description of the plan
- "script": A multi-line string, where each line contains a command to be executed

Your response must only contain this dictionary, as json string, in its raw form. Your response must not contain any pleasantries, explanatory text, markdown, backticks, etc.
"""
```

#### Game API Information
```python
def get_game_api_info():
    # Define available game commands and their descriptions
    # Example: Movement commands, interaction commands, etc.
```

#### Game State Information
```python
def get_game_state_info():
    # Define the structure of game state data
    # Example: Player position, map layout, game objects, etc.
```

### 4. Data Structures

#### Episode Recording
```python
@dataclass
class Turn:
    turn_no: int = 0
    plan: str = ""
    script: List[str] = field(default_factory=list)
    game_state: dict = field(default_factory=dict)
    created_at: str = ""

@dataclass
class Episode:
    user_prompt: str = ""
    initial_game_state: dict = field(default_factory=dict)
    turns: List[Turn] = field(default_factory=list)
    execution_time: float = -1
    provider: str = ""
```

### 5. Communication Protocol

#### Message Flow
1. **Initialization**: Send `__SOC__` marker
2. **Game State Reception**: Receive JSON game state
3. **LLM Processing**: Generate script using SAM API
4. **Script Transmission**: Send script + `__EOM__` marker
5. **Result Reception**: Receive execution results

#### Message Format
```python
def send_to_pipe(pipe_handle, message: str):
    message = message.strip()
    for line in message.split("\n"):
        if line:
            win32file.WriteFile(pipe_handle, (line + "\n").encode("utf-8"))
    send_marker_to_pipe(pipe_handle, END_OF_SCRIPT_MARKER)
```

## Implementation Requirements

### 1. SAM API Integration (MANDATORY)
- **Must use SAM API** for all LLM calls
- No direct provider APIs (OpenAI, Google, etc.)
- Unified interface for multiple models
- Built-in usage tracking and error handling

### 2. Game State Processing
```python
# Recommended: ASCII map representation for better LLM understanding
def format_game_state_ascii(game_state):
    # Convert 2D game map to ASCII visualization
    # Include player position, obstacles, goals
    pass

# Alternative: Structured summary
def summarize_game_state(game_state):
    # Extract key information: player position, objectives, distances
    pass
```

### 3. Error Handling
```python
try:
    response = call_sam_api(messages)
    parsed_response = json.loads(preprocess_json(response))
    assert "plan" in parsed_response
    assert "script" in parsed_response
except Exception as e:
    # Handle API errors, JSON parsing errors, validation errors
    pass
```

### 4. Logging and Analytics
```python
# Episode logging for analysis
def save_episode(episode: Episode, log_dir: str):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = os.path.join(log_dir, f"episode_{timestamp}.json")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(episode.to_json())
```

## Project Structure

```
project/
├── Assets/
│   └── PythonScripts/
│       ├── LLMPrompt.py          # Main LLM client
│       └── episodes/             # Episode logs
├── Unity Game Files/
└── LLM_Game_Interface_PRD.md     # This document
```

## Configuration Guidelines

### 1. Named Pipe Setup
- Use consistent pipe naming convention
- Implement proper connection retry logic
- Handle pipe disconnection gracefully

### 2. SAM API Configuration
- Store API keys securely (environment variables)
- Implement rate limiting if needed
- Monitor usage through SAM API dashboard

### 3. Game Integration
- Define clear game API boundaries
- Maintain consistent command structure
- Implement proper state serialization

## Best Practices

### 1. Prompt Engineering
- Keep system prompts concise and specific
- Use structured output format (JSON)
- Avoid complex instructions in prompts

### 2. State Management
- Use efficient state representation (ASCII maps recommended)
- Implement state change detection
- Cache frequently accessed data

### 3. Performance Optimization
- Batch API calls when possible
- Implement local caching for repeated queries
- Monitor and log execution times

## Migration from LangChain

For projects currently using LangChain, migrate to SAM API:

```python
# Old LangChain approach
from langchain_google_genai import ChatGoogleGenerativeAI
model = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
response = model.invoke(messages)
result = response.content

# New SAM API approach
response = call_sam_api([{"role": "user", "content": prompt}])
result = response
```

## Compliance Requirements

1. **MUST use SAM API** for all LLM interactions
2. **MUST maintain** the episode recording structure
3. **MUST implement** proper error handling and logging
4. **SHOULD follow** the communication protocol exactly
5. **SHOULD use** ASCII representation for game states

## Future Considerations

- Support for multi-turn conversations
- Integration with RAG (Retrieval-Augmented Generation)
- Real-time state updates
- Multi-agent coordination
- Performance monitoring and optimization

---

*This PRD serves as the foundation for all LLM game interface projects. Adherence to these specifications ensures consistency, maintainability, and scalability across different game environments.*