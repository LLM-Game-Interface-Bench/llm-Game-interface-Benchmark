const form = document.getElementById("prompt-form");
const resultContainer = document.getElementById("result");
const statusEl = document.getElementById("status");

function parseGameApi(value) {
  return value
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
}

function parseState(value) {
  const trimmed = value.trim();
  if (!trimmed) {
    return null;
  }
  try {
    return JSON.parse(trimmed);
  } catch (err) {
    throw new Error("Game state must be valid JSON");
  }
}

async function submitPrompt(event) {
  event.preventDefault();
  statusEl.textContent = "Sending...";
  statusEl.dataset.state = "pending";
  resultContainer.textContent = "";

  const prompt = document.getElementById("prompt").value.trim();
  const gameApiRaw = document.getElementById("game-api").value;
  const stateRaw = document.getElementById("game-state").value;

  if (!prompt) {
    statusEl.textContent = "Please enter a prompt.";
    statusEl.dataset.state = "error";
    return;
  }

  let currentState;
  try {
    currentState = parseState(stateRaw);
  } catch (err) {
    statusEl.textContent = err.message;
    statusEl.dataset.state = "error";
    return;
  }

  const body = {
    prompt,
    game_api: parseGameApi(gameApiRaw),
    current_state: currentState,
  };

  try {
    const response = await fetch("/api/prompt", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      const detail = await response.text();
      throw new Error(detail || "Request failed");
    }

    const data = await response.json();
    statusEl.textContent = "Success";
    statusEl.dataset.state = "success";
    resultContainer.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    statusEl.textContent = err.message;
    statusEl.dataset.state = "error";
  }
}

form.addEventListener("submit", submitPrompt);
