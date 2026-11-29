from app.engine.game_engine import create_new_game, execute_action
from app.engine.actions import GameAction


def test_invalid_actions_do_not_mutate_state():
    """Verify state immutability on rejected actions."""
    state = create_new_game("immutability-1")
    initial_health = state.health
    initial_coins = state.coins
    initial_room = state.current_room
    initial_inv = list(state.inventory)
    initial_turns = state.turn_count

    # 1. Invalid move
    execute_action(state, GameAction(action="move", direction="up"))
    assert state.current_room == initial_room
    assert state.turn_count == initial_turns

    # 2. Invalid take
    execute_action(state, GameAction(action="take", target="nonexistent_item"))
    assert state.inventory == initial_inv
    assert state.turn_count == initial_turns

    # 3. Invalid buy
    execute_action(state, GameAction(action="buy", target="health_potion"))
    assert state.coins == initial_coins
    assert state.inventory == initial_inv
    assert state.turn_count == initial_turns

    # 4. Invalid use
    execute_action(state, GameAction(action="use", target="health_potion"))
    assert state.health == initial_health
    assert state.turn_count == initial_turns


def test_npc_conversations_across_rooms():
    state = create_new_game("npc-rooms")

    # In village - nobody to talk to
    res_village = execute_action(state, GameAction(action="talk"))
    assert res_village["success"] is False

    # In library - Master Eldrin
    state.current_room = "ancient_library"
    res_lib = execute_action(state, GameAction(action="talk", target="scholar"))
    assert res_lib["success"] is True
    assert "Master Eldrin" in res_lib["message"]

    # In sanctuary - Keeper Oakhaven
    state.current_room = "underground_sanctuary"
    res_sanc = execute_action(state, GameAction(action="talk", target="hermit"))
    assert res_sanc["success"] is True
    assert "Oakhaven" in res_sanc["message"]


def test_status_action():
    state = create_new_game("status-test")
    res = execute_action(state, GameAction(action="status"))

    assert res["success"] is True
    assert res["health"] == 100
    assert res["coins"] == 20
    assert res["current_room"] == "village"
    assert res["turn_count"] == 1


def test_look_action():
    state = create_new_game("look-test")
    res = execute_action(state, GameAction(action="look"))

    assert res["success"] is True
    assert "Quiet Village" in res["room"]
    assert "north" in res["exits"]
    assert "east" in res["exits"]
    assert "Old Map" in res["items"]
