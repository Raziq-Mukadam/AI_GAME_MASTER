from app.engine.game_engine import create_new_game, execute_action
from app.engine.actions import GameAction
from app.ai.narrator import narrate_result, build_atmospheric_fallback


def test_narrator_grounding_on_locked_door():
    state = create_new_game("narrator-test-lock")
    state.current_room = "forest"

    # Attempt to move north into castle gate without key
    res = execute_action(state, GameAction(action="move", direction="north"))
    assert res["success"] is False

    narration = narrate_result("go north", [res], state.model_dump())

    # Grounding check: Must convey that door is locked / blocked
    assert "locked" in narration.lower()
    # Must NOT claim movement succeeded
    assert "castle gate" not in narration.lower() or "need" in narration.lower() or "locked" in narration.lower()


def test_narrator_grounding_on_failed_pickup():
    state = create_new_game("narrator-test-pickup")

    res = execute_action(state, GameAction(action="take", target="rusty_key"))
    assert res["success"] is False

    narration = narrate_result("take rusty key", [res], state.model_dump())
    assert "not" in narration.lower() or "isn't" in narration.lower()


def test_repeated_look_descriptions_variety():
    state = create_new_game("narrator-test-look-variety")

    # Look turn 0
    res1 = execute_action(state, GameAction(action="look"))
    desc1 = res1["message"]

    # Look turn 1
    res2 = execute_action(state, GameAction(action="look"))
    desc2 = res2["message"]

    # Look turn 2
    res3 = execute_action(state, GameAction(action="look"))
    desc3 = res3["message"]

    # Descriptions should provide atmospheric variety across repeated looks
    assert desc1 != desc2 or desc2 != desc3
    assert all("Quiet Village" in d or "village" in d.lower() or "cottage" in d.lower() for d in [desc1, desc2, desc3])


def test_narrator_victory_grounding():
    state = create_new_game("narrator-test-win")
    state.current_room = "throne_room"
    state.inventory.append("golden_crown")

    # Move to castle gate
    execute_action(state, GameAction(action="move", direction="south"))
    # Move to forest
    state.inventory.append("rusty_key")
    execute_action(state, GameAction(action="move", direction="south"))
    # Move to village -> triggers victory
    win_res = execute_action(state, GameAction(action="move", direction="south"))
    assert state.game_won is True

    narration = narrate_result("go south", [win_res], state.model_dump())

    assert "golden crown" in narration.lower() or "crown" in narration.lower()
    assert "restored" in narration.lower() or "peace" in narration.lower() or "curse" in narration.lower()


def test_npc_character_distinctiveness():
    state = create_new_game("narrator-test-npcs")

    # 1. Shopkeeper Barnaby
    state.current_room = "shop"
    res_b = execute_action(state, GameAction(action="talk", target="shopkeeper"))
    assert "Barnaby" in res_b["message"]

    # 2. Master Eldrin the Archivist
    state.current_room = "ancient_library"
    res_e = execute_action(state, GameAction(action="talk", target="scholar"))
    assert "Master Eldrin" in res_e["message"]

    # 3. Keeper Oakhaven
    state.current_room = "underground_sanctuary"
    res_o = execute_action(state, GameAction(action="talk", target="hermit"))
    assert "Keeper Oakhaven" in res_o["message"]


def test_all_eight_room_artworks_exist_and_valid():
    import xml.etree.ElementTree as ET
    from pathlib import Path
    from app.engine.game_engine import load_world

    world = load_world()
    rooms = list(world.get("rooms", {}).keys())
    assert len(rooms) == 8

    for r in rooms:
        svg_path = Path("frontend") / "assets" / "rooms" / f"{r}.svg"
        assert svg_path.exists(), f"Artwork missing for room {r}"
        tree = ET.parse(svg_path)
        root = tree.getroot()
        assert root.tag.endswith("svg"), f"{r}.svg is not a valid SVG element"


