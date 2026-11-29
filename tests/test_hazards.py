from app.engine.game_engine import create_new_game, execute_action
from app.engine.actions import GameAction


def test_forest_hazard_damages_unprepared_player():
    state = create_new_game("hazard-1")
    assert state.health == 100

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is True
    assert state.current_room == "forest"
    assert state.health == 85
    assert "forest_thorns" in state.triggered_hazards
    assert "inflicting 15 damage" in result["message"]


def test_forest_hazard_avoided_with_iron_shield():
    state = create_new_game("hazard-2")
    state.inventory.append("iron_shield")

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is True
    assert state.current_room == "forest"
    assert state.health == 100
    assert "forest_thorns" in state.triggered_hazards
    assert "deflects" in result["message"]


def test_hazard_triggers_only_once():
    state = create_new_game("hazard-3")
    execute_action(state, GameAction(action="move", direction="north"))
    assert state.health == 85

    # Move back to village, then north to forest again
    execute_action(state, GameAction(action="move", direction="south"))
    execute_action(state, GameAction(action="move", direction="north"))

    # Health remains 85, no redundant damage
    assert state.health == 85


def test_mine_hazard_avoided_with_torch():
    state = create_new_game("hazard-4")
    state.current_room = "forest"
    state.inventory.append("torch")

    result = execute_action(
        state,
        GameAction(action="move", direction="east")
    )

    assert result["success"] is True
    assert state.current_room == "abandoned_mine"
    assert state.health == 100
    assert "mine_cavein" in state.triggered_hazards
    assert "Torch illuminates" in result["message"]


def test_castle_specter_avoided_with_sacred_amulet():
    state = create_new_game("hazard-5")
    state.current_room = "forest"
    state.inventory.extend(["rusty_key", "sacred_amulet"])

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert result["success"] is True
    assert state.current_room == "castle_gate"
    assert state.health == 100
    assert "castle_shadow_curse" in state.triggered_hazards
    assert "Sacred Amulet pulses" in result["message"]


def test_healing_potion_restores_health_after_hazard():
    state = create_new_game("hazard-6")
    # Take damage in forest
    execute_action(state, GameAction(action="move", direction="north"))
    assert state.health == 85

    # Consume health potion
    state.inventory.append("health_potion")
    heal_result = execute_action(
        state,
        GameAction(action="use", target="health_potion")
    )

    assert heal_result["success"] is True
    assert state.health == 100
    assert "health_potion" not in state.inventory


def test_lethal_hazard_causes_game_over():
    state = create_new_game("hazard-7")
    state.health = 10  # Low starting health

    result = execute_action(
        state,
        GameAction(action="move", direction="north")
    )

    assert state.health == 0
    assert state.game_over is True
    assert "succumbed" in result["message"]
