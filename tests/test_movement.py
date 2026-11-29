from app.engine.game_engine import create_new_game, execute_action
from app.engine.actions import GameAction


def test_player_starts_in_village():
    state = create_new_game("test-1")
    assert state.current_room == "village"


def test_player_can_move_north():
    state = create_new_game("test-2")

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is True
    assert state.current_room == "forest"


def test_player_cannot_move_through_locked_door():
    state = create_new_game("test-3")
    state.current_room = "forest"

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is False
    assert state.current_room == "forest"


def test_player_can_open_locked_door_with_key():
    state = create_new_game("test-4")
    state.current_room = "forest"
    state.inventory.append("rusty_key")

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is True
    assert state.current_room == "castle_gate"


def test_player_cannot_open_door_with_wrong_key():
    state = create_new_game("test-wrong-key")
    state.current_room = "forest"
    state.inventory.append("silver_key")  # wrong key for castle gate

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is False
    assert state.current_room == "forest"
    assert "locked" in result["message"].lower()


def test_door_stays_unlocked_once_opened():
    state = create_new_game("test-persist-door")
    state.current_room = "forest"
    state.inventory.append("rusty_key")

    # Move north and unlock
    res1 = execute_action(state, GameAction(action="move", direction="north"))
    assert res1["success"] is True
    assert state.current_room == "castle_gate"

    # Remove key to verify door remains unlocked
    state.inventory.remove("rusty_key")

    # Move south back to forest
    res2 = execute_action(state, GameAction(action="move", direction="south"))
    assert res2["success"] is True
    assert state.current_room == "forest"

    # Move north again without key
    res3 = execute_action(state, GameAction(action="move", direction="north"))
    assert res3["success"] is True
    assert state.current_room == "castle_gate"


def test_invalid_direction_does_not_change_room():
    state = create_new_game("test-5")

    result = execute_action(
        state,
        GameAction(action="move", direction="west")
    )

    assert result["success"] is False
    assert state.current_room == "village"
