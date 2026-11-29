import json
import logging
import os
import re
import requests

from app.ai.prompts import NARRATOR_SYSTEM_PROMPT
from app.engine.game_engine import load_world

logger = logging.getLogger(__name__)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3:4b")
MOCK_LLM = os.getenv("MOCK_LLM", "0") == "1"


def is_mock_mode() -> bool:
    return os.getenv("MOCK_LLM", "0") == "1"


def build_atmospheric_fallback(
    player_command: str,
    action_results: list[dict],
    game_state: dict,
) -> str:
    """Build rich, sensory, non-repetitive deterministic narration when Ollama is offline or in mock mode."""
    if not action_results:
        return "You pause and survey your surroundings, but the realm remains unchanged."

    world = load_world()
    current_room_id = game_state.get("current_room", "village")
    room_data = world.get("rooms", {}).get(current_room_id, {})
    room_name = room_data.get("name", "The Realm")

    # Special check: Game Won
    if game_state.get("game_won"):
        return (
            "As you return to the Quiet Village, the Golden Crown in your hands catches the light, "
            "radiating a brilliant celestial warmth that sweeps across the valley. The ancient curse is shattered, "
            "chapel bells ring out in triumphant harmony, and the Lost Kingdom is restored to peace!"
        )

    # Special check: Game Over
    if game_state.get("game_over"):
        return (
            "Your strength falters and darkness overtakes your vision. You collapse upon the cold stone, "
            "your quest in the Lost Kingdom swallowed by the relentless shadows."
        )

    narrative_pieces = []

    for res in action_results:
        action_dict = res.get("action", {})
        action_type = action_dict.get("action")
        success = res.get("success", False)
        msg = res.get("message", "").strip()

        if not success:
            # Immersive failed action phrasing
            if "locked" in msg.lower():
                narrative_pieces.append(
                    f"You attempt to push forward, but {msg} A cold wind whispers through the keyhole."
                )
            elif "not recognize" in msg.lower() or "isn't in this room" in msg.lower():
                narrative_pieces.append(f"{msg} You search carefully, but find nothing of the sort.")
            elif "enough coins" in msg.lower():
                narrative_pieces.append(
                    f"{msg} Your coin pouch feels disappointingly light in your hand."
                )
            elif "already full" in msg.lower():
                narrative_pieces.append(
                    f"{msg} A warm vigor already courses through your veins; saving your elixir is wise."
                )
            elif "did you mean" in msg.lower():
                narrative_pieces.append(msg)
            else:
                narrative_pieces.append(msg)
            continue

        # Successful actions
        if action_type == "look":
            # Sensory richness for look
            sound = room_data.get("sound", "")
            lighting = room_data.get("lighting", "")
            sensory_add = f" {sound} {lighting}".strip()
            narrative_pieces.append(f"{msg} {sensory_add}".strip())

        elif action_type == "move":
            sound = room_data.get("sound", "")
            narrative_pieces.append(f"{msg} {sound}".strip())

        elif action_type == "take":
            item_name = res.get("item", action_dict.get("target", "the item"))
            narrative_pieces.append(
                f"You collect {item_name} and secure it in your pack. {msg}"
            )

        elif action_type == "use":
            narrative_pieces.append(msg)

        elif action_type == "buy":
            narrative_pieces.append(
                f"Barnaby nods warmly, tucking your coins into his till. {msg}"
            )

        elif action_type == "sell":
            narrative_pieces.append(
                f"The transaction is sealed with a handshake. {msg}"
            )

        elif action_type == "talk":
            narrative_pieces.append(msg)

        elif action_type == "unlock":
            narrative_pieces.append(
                f"{msg} The way forward is now unbarred."
            )

        else:
            narrative_pieces.append(msg)

    return " ".join(narrative_pieces) if narrative_pieces else "Nothing happens."


def narrate_result(
    player_command: str,
    action_results: list[dict],
    game_state: dict,
) -> str:
    """Turn deterministic game results into natural, grounded story narration."""
    fallback_narration = build_atmospheric_fallback(player_command, action_results, game_state)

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
            "num_predict": 512,
            "temperature": 0.5,
        },
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=(3.0, 60.0),
        )
        response.raise_for_status()
        content = response.json().get("message", {}).get("content", "").strip()
        # Clean potential think tags from Qwen3 models if present
        content = re.sub(r"<think>[\s\S]*?</think>", "", content).strip()
        # If output accidentally begins with chain-of-thought analysis, clean it
        if content.lower().startswith(("first,", "i need to", "my role is")):
            paragraphs = content.split("\n\n")
            if len(paragraphs) > 1:
                content = paragraphs[-1].strip()
        if content:
            return content
        return fallback_narration

    except (requests.RequestException, ValueError, KeyError, TypeError) as err:
        logger.warning(f"Narrator generation error ({err}); falling back to deterministic narration.")
        return fallback_narration
