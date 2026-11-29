import json
import logging
import os
import requests

from app.ai.prompts import NARRATOR_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3:4b")
MOCK_LLM = os.getenv("MOCK_LLM", "0") == "1"


def is_mock_mode() -> bool:
    return os.getenv("MOCK_LLM", "0") == "1"


def narrate_result(
    player_command: str,
    action_results: list[dict],
    game_state: dict,
) -> str:
    """Turn deterministic game results into natural, grounded story narration."""
    # Build reliable deterministic narrative fallback
    messages = [res.get("message", "").strip() for res in action_results if res.get("message")]
    fallback_narration = " ".join(messages) if messages else "Nothing happens."

    if is_mock_mode():
        return fallback_narration

    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": NARRATOR_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "player_command": player_command,
                        "action_results": action_results,
                        "game_state": {
                            "location": game_state.get("current_room"),
                            "health": game_state.get("health"),
                            "coins": game_state.get("coins"),
                            "inventory": game_state.get("inventory"),
                            "game_won": game_state.get("game_won"),
                            "game_over": game_state.get("game_over"),
                        },
                    },
                    indent=2,
                ),
            },
        ],
        "stream": False,
        "options": {
            "num_predict": 256,
            "temperature": 0.5,
        },
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=(2.0, 15.0),
        )
        response.raise_for_status()
        content = response.json().get("message", {}).get("content", "").strip()
        if content:
            return content
        return fallback_narration

    except (requests.RequestException, ValueError, KeyError, TypeError) as err:
        logger.warning(f"Narrator generation error ({err}); falling back to deterministic narration.")
        return fallback_narration
