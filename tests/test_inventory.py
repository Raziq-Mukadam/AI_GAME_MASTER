from app.engine.game_engine import create_new_game, execute_action
from app.engine.actions import GameAction


def test_player_can_pick_up_key():
    state = create_new_game("inventory-1")
    state.current_room = "forest"

    result = execute_action(
        state,
        GameAction(action="take", target="rusty_key")
    )

    assert result["success"] is True
    assert "rusty_key" in state.inventory


def test_player_can_pick_up_with_articles_and_spaces():
    state = create_new_game("inventory-norm")
    state.current_room = "forest"

    result = execute_action(
        state,
        GameAction(action="take", target="the rusty key")
    )

    assert result["success"] is True
    assert "rusty_key" in state.inventory


def test_player_cannot_pick_up_item_from_another_room():
    state = create_new_game("inventory-2")

    result = execute_action(
        state,
        GameAction(action="take", target="rusty_key")
    )

    assert result["success"] is False
    assert "rusty_key" not in state.inventory


def test_player_cannot_pick_up_same_item_twice():
    state = create_new_game("inventory-3")
    state.current_room = "forest"

    execute_action(state, GameAction(action="take", target="rusty_key"))

    result = execute_action(
        state,
        GameAction(action="take", target="rusty_key")
    )

    assert result["success"] is False
    assert state.inventory.count("rusty_key") == 1


def test_player_can_use_health_potion():
    state = create_new_game("inventory-4")
    state.health = 50
    state.inventory.append("health_potion")

    result = execute_action(
        state,
        GameAction(action="use", target="health_potion")
    )

    assert result["success"] is True
    assert state.health == 80
    assert "health_potion" not in state.inventory


def test_player_cannot_use_item_not_owned():
    state = create_new_game("inventory-5")

    result = execute_action(
        state,
        GameAction(action="use", target="health_potion")
    )

    assert result["success"] is False


def test_inventory_action_lists_items():
    state = create_new_game("inventory-6")
    state.inventory = ["rusty_key", "torch"]

    result = execute_action(state, GameAction(action="inventory"))

    assert result["success"] is True
    assert len(result["inventory"]) == 2
    assert "Rusty Key" in result["inventory"]


def test_ambiguous_item_pickup_asks_for_clarification():
    state = create_new_game("inventory-ambig")
    # Put two potions in the same room
    state.current_room = "underground_sanctuary"
    state.item_locations["health_potion"] = "underground_sanctuary"
    state.item_locations["greater_healing_potion"] = "underground_sanctuary"

    result = execute_action(
        state,
        GameAction(action="take", target="potion")
    )

    assert result["success"] is False
    assert "Did you mean" in result["message"]
    # Neither should be picked up
    assert "health_potion" not in state.inventory
    assert "greater_healing_potion" not in state.inventory
