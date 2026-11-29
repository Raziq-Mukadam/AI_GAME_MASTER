import os
from app.ai.parser import parse_player_command, _mock_parse


def test_parser_single_actions(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")

    actions = parse_player_command("look around")
    assert len(actions) == 1
    assert actions[0].action == "look"

    actions = parse_player_command("go north")
    assert len(actions) == 1
    assert actions[0].action == "move"
    assert actions[0].direction == "north"

    actions = parse_player_command("take the rusty key")
    assert len(actions) == 1
    assert actions[0].action == "take"
    assert actions[0].target == "rusty key"

    actions = parse_player_command("buy health potion")
    assert len(actions) == 1
    assert actions[0].action == "buy"
    assert actions[0].target == "health potion"


def test_parser_multi_action_commands(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")

    # Command with 'and'
    actions = parse_player_command("take rusty key and go north")
    assert len(actions) == 2
    assert actions[0].action == "take"
    assert actions[0].target == "rusty key"
    assert actions[1].action == "move"
    assert actions[1].direction == "north"

    # Command with 'then'
    actions = parse_player_command("go east then talk to shopkeeper")
    assert len(actions) == 2
    assert actions[0].action == "move"
    assert actions[0].direction == "east"
    assert actions[1].action == "talk"
    assert actions[1].target == "shopkeeper"

    # Triple action
    actions = parse_player_command("look around, check inventory, and check status")
    assert len(actions) == 3
    assert actions[0].action == "look"
    assert actions[1].action == "inventory"
    assert actions[2].action == "status"


def test_parser_gibberish_returns_empty(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    actions = parse_player_command("abracadabra flim flam 12345")
    assert actions == []
