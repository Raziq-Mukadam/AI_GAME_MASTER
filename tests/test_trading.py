from app.engine.game_engine import create_new_game, execute_action
from app.engine.actions import GameAction


def test_player_can_buy_health_potion():
    state = create_new_game("trade-1")
    state.current_room = "shop"

    result = execute_action(
        state,
        GameAction(action="buy", target="health_potion")
    )

    assert result["success"] is True
    assert state.coins == 10
    assert "health_potion" in state.inventory


def test_player_cannot_buy_without_enough_coins():
    state = create_new_game("trade-2")
    state.current_room = "shop"
    state.coins = 5

    result = execute_action(
        state,
        GameAction(action="buy", target="health_potion")
    )

    assert result["success"] is False
    assert state.coins == 5


def test_player_cannot_buy_outside_shop():
    state = create_new_game("trade-3")

    result = execute_action(
        state,
        GameAction(action="buy", target="health_potion")
    )

    assert result["success"] is False


def test_player_can_talk_to_shopkeeper():
    state = create_new_game("trade-4")
    state.current_room = "shop"

    result = execute_action(
        state,
        GameAction(action="talk", target="shopkeeper")
    )

    assert result["success"] is True
    assert "Barnaby" in result["message"] or "Shopkeeper" in result["message"]


def test_player_can_sell_item_in_shop():
    state = create_new_game("trade-sell")
    state.current_room = "shop"
    state.coins = 10
    state.inventory.append("torch")

    result = execute_action(
        state,
        GameAction(action="sell", target="torch")
    )

    assert result["success"] is True
    assert "torch" not in state.inventory
    assert state.coins > 10


def test_player_cannot_sell_quest_crown():
    state = create_new_game("trade-sell-crown")
    state.current_room = "shop"
    state.inventory.append("golden_crown")

    result = execute_action(
        state,
        GameAction(action="sell", target="golden_crown")
    )

    assert result["success"] is False
    assert "golden_crown" in state.inventory
