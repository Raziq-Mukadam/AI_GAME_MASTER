import pytest
from fastapi import HTTPException

from app.main import health_check
from app.api.routes import (
    new_game,
    take_turn,
    load_session,
    get_session_replay,
    get_active_sessions,
    TurnRequest,
)
from app.storage.session_store import delete_session


def test_api_health():
    res = health_check()
    assert res["status"] == "healthy"
    assert res["service"] == "AI Game Master"


def test_api_new_game():
    res = new_game()
    assert res.session_id is not None
    assert res.state["current_room"] == "village"
    assert res.state["health"] == 100
    delete_session(res.session_id)


def test_api_turn_flow():
    # 1. New game
    new_res = new_game()
    sid = new_res.session_id

    # 2. Turn 1: look around
    turn_res = take_turn(TurnRequest(session_id=sid, command="look around"))
    assert turn_res.session_id == sid
    assert len(turn_res.actions) == 1
    assert turn_res.actions[0]["success"] is True
    assert "Quiet Village" in turn_res.narration or "Quiet Village" in str(turn_res.actions)

    # 3. Turn 2: multi-action command
    multi_res = take_turn(TurnRequest(session_id=sid, command="check status and check inventory"))
    assert len(multi_res.actions) == 2

    # 4. Load session
    session_data = load_session(sid)
    assert session_data.session_id == sid
    assert session_data.state["turn_count"] >= 1

    # 5. Replay history
    replay_data = get_session_replay(sid)
    assert replay_data.session_id == sid
    assert len(replay_data.history) >= 2

    # 6. Active sessions list
    active = get_active_sessions()
    assert any(s["session_id"] == sid for s in active)

    delete_session(sid)


def test_api_turn_nonexistent_session():
    with pytest.raises(HTTPException) as exc_info:
        take_turn(TurnRequest(session_id="nonexistent-session-id", command="look"))
    assert exc_info.value.status_code == 404
