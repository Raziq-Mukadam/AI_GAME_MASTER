import json
import logging
import os
import re

import requests
from pydantic import ValidationError

from app.ai.prompts import PARSER_SYSTEM_PROMPT
from app.engine.actions import GameAction

logger = logging.getLogger(__name__)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3:4b")
MOCK_LLM = os.getenv("MOCK_LLM", "0") == "1"


def is_mock_mode() -> bool:
    return os.getenv("MOCK_LLM", "0") == "1"


def parse_player_command(command: str) -> list[GameAction]:
    """Convert natural language player command into structured game actions."""
    if not command or not command.strip():
        return []

    if is_mock_mode():
        return _mock_parse(command)

    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": PARSER_SYSTEM_PROMPT},
            {"role": "user", "content": command.strip()},
        ],
        "stream": False,
        "format": "json",
        "options": {
            "num_predict": 512,
            "temperature": 0.1,
        },
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=(3.0, 60.0),
        )
        response.raise_for_status()

        content = response.json().get("message", {}).get("content", "")
        # Clean potential markdown wrapping if returned
        content = re.sub(r"^```(?:json)?\s*", "", content.strip())
        content = re.sub(r"\s*```$", "", content)

        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            logger.warning("Parser output is not a JSON object, falling back to mock parse.")
            return _mock_parse(command)

        raw_actions = parsed.get("actions", [])
        if not isinstance(raw_actions, list):
            logger.warning("Parser output actions is not a list, falling back to mock parse.")
            return _mock_parse(command)

        actions = []
        for action_data in raw_actions:
            if not isinstance(action_data, dict):
                continue
            # Sanitize quantity if model generated string or colon artifact
            if "quantity" in action_data and action_data["quantity"] is not None:
                q = str(action_data["quantity"]).replace(":", "").strip()
                try:
                    action_data["quantity"] = int(q)
                except ValueError:
                    action_data["quantity"] = 1
            try:
                action = GameAction.model_validate(action_data)
                actions.append(action)
            except ValidationError as val_err:
                logger.warning(f"Validation error for action data {action_data}: {val_err}")
                continue

        if not actions and command:
            # Fallback if model returned empty for standard commands
            fallback = _mock_parse(command)
            if fallback:
                return fallback

        return actions

    except requests.Timeout:
        logger.warning("Ollama connection timed out. Falling back to rule-based parser.")
        return _mock_parse(command)
    except requests.RequestException as error:
        logger.warning(f"Ollama connection error: {error}. Falling back to rule-based parser.")
        return _mock_parse(command)
    except (ValueError, KeyError, TypeError) as error:
        logger.warning(f"Parser processing error: {error}. Falling back to rule-based parser.")
        return _mock_parse(command)


def _split_clauses(command: str) -> list[str]:
    """Split a multi-action command into individual action clauses."""
    text = command.strip()
    # Split on semicolons or 'then'
    parts = re.split(r";|\bthen\b", text, flags=re.IGNORECASE)

    results = []
    # Key action starter words that indicate a new command after 'and' or commas
    action_starters = (
        r"(?:go|move|walk|head|run|take|pick|grab|get|use|drink|read|buy|sell|talk|speak|look|check|unlock|open|north|south|east|west|up|down)\b"
    )

    for part in parts:
        part = part.strip()
        if not part:
            continue
        # Split on 'and' or commas only if followed by an action starter
        subparts = re.split(rf",?\s+and\s+(?={action_starters})|,+\s+(?={action_starters})", part, flags=re.IGNORECASE)
        for sp in subparts:
            if sp:
                sp = sp.strip()
                if sp:
                    results.append(sp)

    return results if results else [text]


def _mock_parse_single(clause: str) -> GameAction | None:
    """Parse a single action clause using deterministic heuristics."""
    text = clause.lower().strip()
    text = re.sub(r"[.!?]+$", "", text)
    text = re.sub(r"^(please|kindly)\s+", "", text)
    text = text.strip()

    # Direction abbreviations
    dir_map = {
        "n": "north",
        "s": "south",
        "e": "east",
        "w": "west",
        "u": "up",
        "d": "down",
        "north": "north",
        "south": "south",
        "east": "east",
        "west": "west",
        "up": "up",
        "down": "down",
    }

    # 1. Look
    if text in {"look", "look around", "l", "examine", "examine room", "inspect area", "where am i", "search"}:
        return GameAction(action="look")

    # 2. Inventory
    if text in {"inventory", "check inventory", "inv", "i", "items", "bag", "my items"}:
        return GameAction(action="inventory")

    # 3. Status
    if text in {"status", "check status", "stats", "health", "score", "condition"}:
        return GameAction(action="status")

    # 4. Movement
    if text in dir_map:
        return GameAction(action="move", direction=dir_map[text])

    move_match = re.match(
        r"^(?:go|move|walk|head|run|travel)\s+(?:to\s+(?:the\s+)?)?(north|south|east|west|up|down|n|s|e|w)$",
        text,
    )
    if move_match:
        return GameAction(action="move", direction=dir_map[move_match.group(1)])

    # 5. Take / Pick up
    take_match = re.match(
        r"^(?:take|pick\s+up|grab|get|collect)\s+(.+)$",
        text,
    )
    if take_match:
        target = take_match.group(1).strip()
        target = re.sub(r"^(?:the|a|an)\s+", "", target)
        return GameAction(action="take", target=target)

    # 6. Use / Drink / Read / Apply
    use_match = re.match(
        r"^(?:use|drink|consume|read|quaff|apply)\s+(.+)$",
        text,
    )
    if use_match:
        target = use_match.group(1).strip()
        target = re.sub(r"^(?:the|a|an)\s+", "", target)
        return GameAction(action="use", target=target)

    # 7. Buy
    buy_match = re.match(
        r"^(?:buy|purchase)\s+(?:(\d+)\s+)?(.+)$",
        text,
    )
    if buy_match:
        qty_str = buy_match.group(1)
        quantity = int(qty_str) if qty_str else 1
        target = buy_match.group(2).strip()
        target = re.sub(r"^(?:the|a|an)\s+", "", target)
        return GameAction(action="buy", target=target, quantity=quantity)

    # 8. Sell
    sell_match = re.match(
        r"^(?:sell)\s+(.+)$",
        text,
    )
    if sell_match:
        target = sell_match.group(1).strip()
        target = re.sub(r"^(?:the|a|an)\s+", "", target)
        return GameAction(action="sell", target=target)

    # 9. Talk
    if text in {"talk", "speak", "talk to npc", "speak with npc"}:
        return GameAction(action="talk")

    talk_match = re.match(
        r"^(?:talk\s+to|talk\s+with|speak\s+to|speak\s+with|converse\s+with)\s+(.+)$",
        text,
    )
    if talk_match:
        target = talk_match.group(1).strip()
        target = re.sub(r"^(?:the|a|an)\s+", "", target)
        return GameAction(action="talk", target=target)

    # 10. Unlock
    unlock_match = re.match(
        r"^(?:unlock|open)\s+(?:the\s+)?(.+?)(?:\s+with\s+(.+))?$",
        text,
    )
    if unlock_match:
        target = unlock_match.group(1).strip()
        if target in dir_map:
            return GameAction(action="unlock", direction=dir_map[target])
        return GameAction(action="unlock", target=target)

    return None


def _mock_parse(command: str) -> list[GameAction]:
    """Parse player command, splitting multi-action clauses if present."""
    clauses = _split_clauses(command)
    actions = []
    for clause in clauses:
        parsed_action = _mock_parse_single(clause)
        if parsed_action:
            actions.append(parsed_action)
    return actions
