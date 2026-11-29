import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.ai.parser import parse_player_command
from app.ai.narrator import narrate_result
from app.engine.game_engine import execute_action
from app.storage.session_store import (
    create_session,
    get_session,
    save_session,
    record_turn,
    get_replay,
    list_sessions,
)

router = APIRouter()


class NewGameResponse(BaseModel):
    session_id: str
    state: dict[str, Any]


class TurnRequest(BaseModel):
    session_id: str
    command: str = Field(min_length=1, max_length=1000)


class TurnResponse(BaseModel):
    session_id: str
    narration: str
    actions: list[dict[str, Any]]
    state: dict[str, Any]


class SessionInfoResponse(BaseModel):
    session_id: str
    state: dict[str, Any]


class ReplayResponse(BaseModel):
    session_id: str
    turn_count: int
    history: list[dict[str, Any]]


def state_to_dict(state) -> dict[str, Any]:
    """Convert game state to JSON-compatible dictionary."""
    return state.model_dump()


@router.post("/new", response_model=NewGameResponse)
def new_game():
    """Start a new game with a persistent session."""
    session_id = str(uuid.uuid4())
    state = create_session(session_id)

    return NewGameResponse(
        session_id=session_id,
        state=state_to_dict(state),
    )


@router.get("/session/{session_id}", response_model=SessionInfoResponse)
def load_session(session_id: str):
    """Retrieve an existing game session to continue playing."""
    state = get_session(session_id)
    if state is None:
        raise HTTPException(
            status_code=404,
            detail="Game session not found. Start a new game.",
        )

    return SessionInfoResponse(
        session_id=session_id,
        state=state_to_dict(state),
    )


@router.get("/session/{session_id}/replay", response_model=ReplayResponse)
def get_session_replay(session_id: str):
    """Retrieve full replay log of actions and narrations for a session."""
    state = get_session(session_id)
    if state is None:
        raise HTTPException(
            status_code=404,
            detail="Game session not found.",
        )

    history = get_replay(session_id)
    return ReplayResponse(
        session_id=session_id,
        turn_count=state.turn_count,
        history=history,
    )


@router.get("/sessions")
def get_active_sessions(limit: int = 10):
    """List recent saved sessions."""
    return list_sessions(limit=int(limit) if not hasattr(limit, "default") else limit.default)


@router.post("/turn", response_model=TurnResponse)
def take_turn(request: TurnRequest):
    """Process a player's natural-language command deterministically."""
    state = get_session(request.session_id)

    if state is None:
        raise HTTPException(
            status_code=404,
            detail="Game session not found. Start a new game.",
        )

    parsed_actions = parse_player_command(request.command)

    if not parsed_actions:
        narration = "I couldn't understand that command. Try phrasing it differently (e.g., 'look around', 'go north', 'take the key')."
        # Record unrecognized turn
        record_turn(
            session_id=request.session_id,
            turn_number=state.turn_count,
            player_command=request.command,
            actions=[],
            narration=narration,
            state=state,
        )
        return TurnResponse(
            session_id=request.session_id,
            narration=narration,
            actions=[],
            state=state_to_dict(state),
        )

    action_results = []

    # Execute actions sequentially.
    for action in parsed_actions:
        result = execute_action(state, action)
        action_results.append({
            "action": action.model_dump(),
            **result,
        })

        # Stop if the game has ended.
        if state.game_over or state.game_won:
            break

    # Persist updated state to SQLite
    save_session(state)

    narration = narrate_result(
        player_command=request.command,
        action_results=action_results,
        game_state=state_to_dict(state),
    )

    # Persist turn replay
    record_turn(
        session_id=request.session_id,
        turn_number=state.turn_count,
        player_command=request.command,
        actions=action_results,
        narration=narration,
        state=state,
    )

    return TurnResponse(
        session_id=request.session_id,
        narration=narration,
        actions=action_results,
        state=state_to_dict(state),
    )
