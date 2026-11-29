from pathlib import Path
import re
from difflib import get_close_matches

import yaml

from app.engine.state import GameState
from app.engine.actions import GameAction
from app.engine.validator import validate_action

BASE_DIR = Path(__file__).resolve().parents[2]
WORLD_FILE = BASE_DIR / "game" / "world.yaml"


def load_world() -> dict:
    """Load the world configuration from YAML."""
    with open(WORLD_FILE, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def normalize_name(value: str) -> str:
    """Normalize names and remove common leading articles and extra spacing."""
    if not value:
        return ""
    value = re.sub(r"[\s_]+", " ", str(value).strip().lower())
    value = re.sub(r"^(the|a|an)\s+", "", value)
    return value.strip()


def resolve_item_id(
    target: str,
    world: dict,
    candidate_ids: list[str] | None = None,
) -> tuple[str | None, list[str]]:
    """
    Resolve an item ID from user text.
    Returns (item_id, candidates_if_ambiguous).
    """
    if not target:
        return None, []

    items = world.get("items", {})
    normalized_target = normalize_name(target)

    # Filter by candidate_ids if provided (e.g., items in room or in inventory)
    pool = {
        k: v for k, v in items.items()
        if candidate_ids is None or k in candidate_ids
    }
    if not pool and candidate_ids is not None:
        # If no items match candidate pool, we can search all items to provide a helpful message
        pool = items

    # 1. Exact match on ID or display name
    for item_id, item_data in pool.items():
        possible_names = [
            normalize_name(item_id),
            normalize_name(item_data.get("name", "")),
        ]
        if normalized_target in possible_names:
            return item_id, []

    # 2. Substring/token matching for ambiguity detection
    matching_ids = []
    for item_id, item_data in pool.items():
        norm_id = normalize_name(item_id)
        norm_name = normalize_name(item_data.get("name", ""))
        # Check if the query word is part of the name
        target_words = normalized_target.split()
        if all(w in norm_name.split() or w in norm_id.split() for w in target_words):
            matching_ids.append(item_id)
        elif normalized_target in norm_name or normalized_target in norm_id:
            matching_ids.append(item_id)

    if len(matching_ids) == 1:
        return matching_ids[0], []
    elif len(matching_ids) > 1:
        # Ambiguous! Return the display names of the candidates
        names = [items[mid].get("name", mid) for mid in matching_ids]
        return None, names

    # 3. Fuzzy matching for small spelling variations
    names_dict = {}
    for item_id, item_data in pool.items():
        names_dict[normalize_name(item_id)] = item_id
        display = normalize_name(item_data.get("name", ""))
        if display:
            names_dict[display] = item_id

    match = get_close_matches(
        normalized_target,
        list(names_dict.keys()),
        n=1,
        cutoff=0.72,
    )
    if match:
        return names_dict[match[0]], []

    return None, []


def check_win_condition(state: GameState, world: dict) -> bool:
    """Check if the winning condition has been achieved."""
    win = world.get("win_condition", {})
    req_item = win.get("item")
    req_room = win.get("room")
    if req_item and req_room:
        if state.current_room == req_room and req_item in state.inventory:
            state.game_won = True
            return True
    return False


def process_room_hazard(state: GameState, room_id: str, world: dict) -> tuple[str, int]:
    """
    Check if the destination room has an active hazard, trap, or enemy encounter.
    Inflicts damage if the player does not carry the counter/protection item.
    Returns (hazard_message, damage_taken).
    """
    hazards = world.get("hazards", [])
    for hazard in hazards:
        if hazard.get("room") == room_id:
            hazard_id = hazard.get("id")
            # If hazard is single-trigger and already triggered, skip
            if hazard_id in state.triggered_hazards:
                continue

            avoid_item = hazard.get("avoid_with")
            if avoid_item and avoid_item in state.inventory:
                state.triggered_hazards.append(hazard_id)
                avoid_msg = hazard.get("avoid_message", "")
                return avoid_msg, 0

            # Damage is dealt
            damage = hazard.get("damage", 10)
            state.health = max(0, state.health - damage)
            state.triggered_hazards.append(hazard_id)

            if state.health <= 0:
                state.game_over = True
                msg = (
                    f"{hazard.get('trigger_message', '')} "
                    f"Thy health has fallen to 0 HP. You have succumbed to the perils of the realm."
                )
            else:
                msg = (
                    f"{hazard.get('trigger_message', '')} "
                    f"[Health: {state.health}/{state.max_health}]"
                )
            return msg, damage

    return "", 0


def create_new_game(session_id: str) -> GameState:
    """Initialize a brand-new game state from the world configuration."""
    world = load_world()
    config = world["game"]

    item_locations = {
        item_id: item.get("starting_room")
        for item_id, item in world.get("items", {}).items()
    }

    return GameState(
        session_id=session_id,
        current_room=config["starting_room"],
        health=config.get("starting_health", 100),
        max_health=config.get("max_health", 100),
        coins=config.get("starting_coins", 20),
        item_locations=item_locations,
        unlocked_doors=[],
        triggered_hazards=[],
    )


def execute_action(state: GameState, action: GameAction) -> dict:
    """Validate and execute a single game action deterministically."""
    valid, message = validate_action(action)
    if not valid:
        return {"success": False, "message": message}

    world = load_world()
    rooms = world["rooms"]

    if state.game_over:
        return {
            "success": False,
            "message": "You have fallen in battle. Start a new game to play again.",
        }

    if state.game_won:
        return {
            "success": False,
            "message": "You have already won the game! Start a new game for a new adventure.",
        }

    # 1. LOOK
    if action.action == "look":
        room = rooms[state.current_room]
        variations = room.get("look_variations")
        if variations:
            desc = variations[state.turn_count % len(variations)]
        else:
            desc = room["description"]

        # If in shop, append chalk trade board of available wares and prices
        if state.current_room == "shop":
            shop_items = world.get("shop", {}).get("items", {})
            wares_strs = [
                f"{world['items'][i]['name']} ({p} coins)"
                for i, p in shop_items.items()
                if i in world.get("items", {})
            ]
            if wares_strs:
                desc = f"{desc} On the timber counter, a chalk trade board lists available wares: {', '.join(wares_strs)}."

        visible_items = [
            world["items"][item_id]["name"]
            for item_id, location in state.item_locations.items()
            if location == state.current_room
        ]
        npc_info = room.get("npc")
        npc_name = npc_info.get("name") if npc_info else None

        state.turn_count += 1
        return {
            "success": True,
            "message": desc,
            "room": room["name"],
            "exits": room.get("exits", {}),
            "items": visible_items,
            "npc": npc_name,
            "sound": room.get("sound", ""),
            "lighting": room.get("lighting", ""),
            "atmosphere": room.get("atmosphere", ""),
        }

    # 2. INVENTORY
    if action.action == "inventory":
        inventory_names = [
            world["items"].get(item_id, {}).get("name", item_id.replace("_", " ").title())
            for item_id in state.inventory
        ]
        state.turn_count += 1
        msg = (
            f"You are carrying: {', '.join(inventory_names)}."
            if inventory_names
            else "Your inventory is currently empty."
        )
        return {
            "success": True,
            "message": msg,
            "inventory": inventory_names,
        }

    # 3. STATUS
    if action.action == "status":
        state.turn_count += 1
        return {
            "success": True,
            "message": (
                f"Health: {state.health}/{state.max_health} | Coins: {state.coins} | "
                f"Location: {rooms[state.current_room]['name']} | Turn: {state.turn_count}"
            ),
            "health": state.health,
            "max_health": state.max_health,
            "coins": state.coins,
            "current_room": state.current_room,
            "turn_count": state.turn_count,
            "game_won": state.game_won,
            "game_over": state.game_over,
        }

    # 4. MOVE
    if action.action == "move":
        direction = action.direction.lower()
        destination = rooms[state.current_room].get("exits", {}).get(direction)

        if not destination:
            return {
                "success": False,
                "message": f"There is no exit to the {direction}.",
            }

        # Check for locked doors
        for door in world.get("locked_doors", []):
            if door["from"] == state.current_room and door["direction"] == direction:
                door_id = door.get("id", f"{door['from']}_{door['direction']}")
                # If already unlocked, can pass freely
                if door_id in state.unlocked_doors:
                    break

                # If player carries key, unlock it automatically
                required_key = door.get("key")
                if required_key in state.inventory:
                    state.unlocked_doors.append(door_id)
                    key_name = world["items"].get(required_key, {}).get("name", "key")
                    state.current_room = destination
                    state.turn_count += 1
                    check_win_condition(state, world)
                    hazard_msg, damage = process_room_hazard(state, destination, world)
                    base_msg = (
                        f"{door.get('unlock_message', f'You unlocked the door with the {key_name}.')} "
                        f"You move to {rooms[destination]['name']}."
                    )
                    full_msg = f"{base_msg} {hazard_msg}".strip() if hazard_msg else base_msg
                    return {
                        "success": True,
                        "message": full_msg,
                        "game_won": state.game_won,
                        "game_over": state.game_over,
                        "health": state.health,
                        "damage_taken": damage,
                    }
                else:
                    return {
                        "success": False,
                        "message": door.get("lock_message", "The door is locked. You need a key."),
                    }

        state.current_room = destination
        state.turn_count += 1
        check_win_condition(state, world)
        hazard_msg, damage = process_room_hazard(state, destination, world)
        base_msg = f"You move to {rooms[destination]['name']}."
        full_msg = f"{base_msg} {hazard_msg}".strip() if hazard_msg else base_msg

        return {
            "success": True,
            "message": full_msg,
            "game_won": state.game_won,
            "game_over": state.game_over,
            "health": state.health,
            "damage_taken": damage,
        }

    # 5. UNLOCK
    if action.action == "unlock":
        direction = (action.direction or "").lower()
        target = normalize_name(action.target or "")

        # Find matching door in current room
        matched_door = None
        for door in world.get("locked_doors", []):
            if door["from"] == state.current_room:
                if direction and door["direction"] == direction:
                    matched_door = door
                    break
                if target and (target in normalize_name(door.get("name", "")) or target in door.get("id", "")):
                    matched_door = door
                    break
                if not direction and not target:
                    matched_door = door
                    break

        if not matched_door:
            return {
                "success": False,
                "message": "There is no locked door here to unlock.",
            }

        door_id = matched_door.get("id", f"{matched_door['from']}_{matched_door['direction']}")
        if door_id in state.unlocked_doors:
            return {
                "success": False,
                "message": f"The {matched_door.get('name', 'door')} is already unlocked.",
            }

        required_key = matched_door.get("key")
        if required_key not in state.inventory:
            key_name = world["items"].get(required_key, {}).get("name", "the required key")
            return {
                "success": False,
                "message": f"You need the {key_name} to unlock this door.",
            }

        state.unlocked_doors.append(door_id)
        state.turn_count += 1
        return {
            "success": True,
            "message": matched_door.get(
                "unlock_message",
                f"You unlocked the {matched_door.get('name', 'door')}."
            ),
        }

    # 6. TAKE
    if action.action == "take":
        room_items = [
            item_id for item_id, loc in state.item_locations.items()
            if loc == state.current_room
        ]

        target_id, candidates = resolve_item_id(action.target, world, candidate_ids=room_items)

        if candidates:
            cand_str = " or the ".join(candidates)
            return {
                "success": False,
                "message": f"Did you mean the {cand_str}? Please specify.",
            }

        if target_id is None:
            # Check if user mentioned an item that is somewhere else
            global_id, _ = resolve_item_id(action.target, world)
            if global_id:
                if global_id in state.inventory:
                    item_name = world["items"][global_id]["name"]
                    return {
                        "success": False,
                        "message": f"You already have {item_name}.",
                    }
                return {
                    "success": False,
                    "message": "That item isn't in this room.",
                }
            return {
                "success": False,
                "message": f"I don't recognize the item '{action.target}'.",
            }

        if state.item_locations.get(target_id) != state.current_room:
            if target_id in state.inventory:
                item_name = world["items"][target_id]["name"]
                return {
                    "success": False,
                    "message": f"You already have {item_name}.",
                }
            return {
                "success": False,
                "message": "That item isn't in this room.",
            }

        if target_id in state.inventory:
            item_name = world["items"][target_id]["name"]
            return {
                "success": False,
                "message": f"You already have {item_name}.",
            }

        state.inventory.append(target_id)
        state.item_locations[target_id] = None
        state.turn_count += 1
        item_name = world["items"][target_id]["name"]

        check_win_condition(state, world)

        return {
            "success": True,
            "message": f"You picked up {item_name}.",
            "item": item_name,
            "game_won": state.game_won,
        }

    # 7. USE
    if action.action == "use":
        target_id, candidates = resolve_item_id(action.target, world, candidate_ids=state.inventory)

        if candidates:
            cand_str = " or the ".join(candidates)
            return {
                "success": False,
                "message": f"Did you mean the {cand_str}? Please specify.",
            }

        if target_id is None or target_id not in state.inventory:
            return {
                "success": False,
                "message": "You don't have that item in your inventory.",
            }

        item_data = world["items"][target_id]
        item_type = item_data.get("type", "misc")

        # Healing items
        if item_type == "healing":
            if state.health >= state.max_health:
                return {
                    "success": False,
                    "message": "Your health is already full.",
                }

            heal_amount = item_data.get("heal_amount", 30)
            previous_health = state.health
            state.health = min(state.max_health, state.health + heal_amount)
            restored = state.health - previous_health

            state.inventory.remove(target_id)
            state.turn_count += 1
            default_msg = f"You used the {item_data['name']} and restored {restored} health."
            return {
                "success": True,
                "message": item_data.get("use_message", default_msg),
                "health": state.health,
            }

        # Key items
        if item_type == "key":
            # Check if there is a door in the current room requiring this key
            for door in world.get("locked_doors", []):
                if door["from"] == state.current_room and door.get("key") == target_id:
                    door_id = door.get("id", f"{door['from']}_{door['direction']}")
                    if door_id not in state.unlocked_doors:
                        state.unlocked_doors.append(door_id)
                        state.turn_count += 1
                        return {
                            "success": True,
                            "message": door.get(
                                "unlock_message",
                                f"You use the {item_data['name']} to unlock the door."
                            ),
                        }
                    else:
                        return {
                            "success": False,
                            "message": f"The door is already unlocked.",
                        }
            return {
                "success": False,
                "message": f"There is no lock here that fits the {item_data['name']}.",
            }

        # Readable items, tools, valuables, quest items
        state.turn_count += 1
        use_msg = item_data.get(
            "use_message",
            f"You inspect the {item_data['name']}: {item_data.get('description', '')}"
        )
        return {
            "success": True,
            "message": use_msg,
        }

    # 8. BUY
    if action.action == "buy":
        shop_config = world.get("shop", {})
        shop_room = shop_config.get("room", "shop")
        shop_items = shop_config.get("items", {})

        if state.current_room != shop_room:
            return {
                "success": False,
                "message": "You must be inside the shop to buy items.",
            }

        target_id, candidates = resolve_item_id(
            action.target,
            world,
            candidate_ids=list(shop_items.keys())
        )

        if candidates:
            cand_str = " or the ".join(candidates)
            return {
                "success": False,
                "message": f"Did you mean the {cand_str}? Please specify.",
            }

        if target_id is None or target_id not in shop_items:
            norm_target = normalize_name(action.target or "")
            if not norm_target or norm_target in ["wares", "items", "goods", "stock", "menu", "something"]:
                wares_strs = [
                    f"{world['items'][i]['name']} ({p} coins)"
                    for i, p in shop_items.items()
                    if i in world.get("items", {})
                ]
                return {
                    "success": False,
                    "message": f"Barnaby points to the trade board: 'Here is what I have in stock: {', '.join(wares_strs)}.' Please specify what you wish to buy (e.g. 'buy health potion').",
                }
            return {
                "success": False,
                "message": "The shopkeeper doesn't sell that item.",
            }

        quantity = max(1, action.quantity)
        unit_price = shop_items[target_id]
        total_price = unit_price * quantity

        if state.coins < total_price:
            return {
                "success": False,
                "message": f"You don't have enough coins. You have {state.coins} coins, but need {total_price}.",
            }

        state.coins -= total_price
        state.inventory.extend([target_id] * quantity)
        state.turn_count += 1

        item_name = world["items"].get(target_id, {}).get("name", target_id)
        qty_str = f"{quantity} " if quantity > 1 else ""

        return {
            "success": True,
            "message": f"You bought {qty_str}{item_name} for {total_price} coins.",
            "coins": state.coins,
            "inventory": state.inventory,
        }

    # 9. SELL
    if action.action == "sell":
        shop_config = world.get("shop", {})
        shop_room = shop_config.get("room", "shop")

        if state.current_room != shop_room:
            return {
                "success": False,
                "message": "You must be inside the shop to sell items.",
            }

        target_id, candidates = resolve_item_id(action.target, world, candidate_ids=state.inventory)
        if candidates:
            cand_str = " or the ".join(candidates)
            return {
                "success": False,
                "message": f"Did you mean the {cand_str}? Please specify.",
            }

        if target_id is None or target_id not in state.inventory:
            return {
                "success": False,
                "message": "You don't have that item in your inventory to sell.",
            }

        # Check if item is crucial quest item
        item_data = world["items"].get(target_id, {})
        if item_data.get("type") == "quest":
            return {
                "success": False,
                "message": f"The shopkeeper refuses to buy {item_data.get('name', 'that item')}. It is too precious!",
            }

        # Calculate sell value
        shop_price = shop_config.get("items", {}).get(target_id)
        sell_value = max(2, shop_price // 2) if shop_price else 3

        state.inventory.remove(target_id)
        state.coins += sell_value
        state.turn_count += 1

        return {
            "success": True,
            "message": f"You sold {item_data.get('name', target_id)} to the shopkeeper for {sell_value} coins.",
            "coins": state.coins,
        }

    # 10. TALK
    if action.action == "talk":
        room = rooms[state.current_room]
        npc_info = room.get("npc")

        if not npc_info:
            return {
                "success": False,
                "message": "There is nobody here to talk to.",
            }

        # If a specific target was specified, verify it matches the NPC
        if action.target:
            target_norm = normalize_name(action.target)
            npc_id_norm = normalize_name(npc_info.get("id", ""))
            npc_name_norm = normalize_name(npc_info.get("name", ""))
            if (
                target_norm not in npc_id_norm
                and target_norm not in npc_name_norm
                and npc_id_norm not in target_norm
                and npc_name_norm not in target_norm
            ):
                return {
                    "success": False,
                    "message": f"There is no '{action.target}' here to speak with.",
                }

        state.turn_count += 1
        return {
            "success": True,
            "message": f"{npc_info['name']}: \"{npc_info['dialogue']}\"",
            "npc": npc_info["name"],
        }

    return {
        "success": False,
        "message": "This action has not been implemented yet.",
    }
