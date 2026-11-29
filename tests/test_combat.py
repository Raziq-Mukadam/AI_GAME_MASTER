from app.engine.game_engine import create_new_game, execute_action
from app.engine.actions import GameAction


def test_health_never_exceeds_100():
    state = create_new_game("health-1")
    state.health = 90
    state.inventory.append("health_potion")

    execute_action(
        state,
        GameAction(action="use", target="health_potion")
    )

    assert state.health == 100


def test_health_potion_cannot_be_used_at_full_health():
    state = create_new_game("health-2")
    state.inventory.append("health_potion")

    result = execute_action(
        state,
        GameAction(action="use", target="health_potion")
    )

    assert result["success"] is False
    assert state.health == 100


def test_player_wins_after_returning_with_crown():
    state = create_new_game("win-1")
    state.current_room = "throne_room"
    state.inventory.append("golden_crown")

    result = execute_action(
        state,
        GameAction(action="move", direction="south")
    )

    assert result["success"] is True
    assert state.current_room == "castle_gate"
    assert state.game_won is False

    # Continue back through the gate and forest to the village.
    state.inventory.append("rusty_key")
    execute_action(state, GameAction(action="move", direction="south"))
    execute_action(state, GameAction(action="move", direction="south"))

    assert state.current_room == "village"
    assert state.game_won is True


def test_game_over_prevents_further_actions():
    state = create_new_game("gameover-1")
    state.game_over = True

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is False
    assert "ended" in result["message"].lower() or "fallen" in result["message"].lower()


def test_game_won_prevents_further_actions():
    state = create_new_game("gamewon-lock")
    state.game_won = True

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is False
    assert "won" in result["message"].lower()
