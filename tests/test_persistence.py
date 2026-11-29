import uuid
from app.storage.session_store import (
    create_session,
    get_session,
    save_session,
    delete_session,
    record_turn,
    get_replay,
    list_sessions,
)


def test_session_lifecycle():
    sid = str(uuid.uuid4())
    state = create_session(sid)
    assert state.session_id == sid
    assert state.current_room == "village"

    # Fetch
    fetched = get_session(sid)
    assert fetched is not None
    assert fetched.session_id == sid

    # Mutate and Save
    fetched.current_room = "forest"
    fetched.coins = 99
    save_session(fetched)

    # Re-fetch to ensure persistence
    reloaded = get_session(sid)
    assert reloaded.current_room == "forest"
    assert reloaded.coins == 99

    # Delete
    deleted = delete_session(sid)
    assert deleted is True
    assert get_session(sid) is None


def test_turn_replay_persistence():
    sid = str(uuid.uuid4())
    state = create_session(sid)

    # Record turn 1
    record_turn(
        session_id=sid,
        turn_number=1,
        player_command="look around",
        actions=[{"action": {"action": "look"}, "success": True}],
        narration="You gaze across the quiet cobblestone path.",
        state=state,
    )

    # Record turn 2
    state.current_room = "forest"
    state.turn_count = 2
    record_turn(
        session_id=sid,
        turn_number=2,
        player_command="go north",
        actions=[{"action": {"action": "move", "direction": "north"}, "success": True}],
        narration="You walk north into the misty forest.",
        state=state,
    )

    # Fetch replay
    replay = get_replay(sid)
    assert len(replay) == 2
    assert replay[0]["command"] == "look around"
    assert replay[1]["command"] == "go north"
    assert replay[1]["state"]["current_room"] == "forest"

    # Cleanup
    delete_session(sid)


def test_list_sessions():
    sid = str(uuid.uuid4())
    create_session(sid)
    sessions = list_sessions(limit=5)
    assert any(s["session_id"] == sid for s in sessions)
    delete_session(sid)
