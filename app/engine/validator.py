from app.engine.actions import GameAction


def validate_action(action: GameAction) -> tuple[bool, str]:
    if action.action == "move":
        if not action.direction:
            return False, "You need to specify a direction to move."
        valid_directions = {"north", "south", "east", "west", "up", "down"}
        if action.direction.lower() not in valid_directions:
            return False, f"'{action.direction}' is not a valid direction."

    elif action.action in {"take", "use", "buy", "sell"}:
        if not action.target or not action.target.strip():
            return False, f"You need to specify what you want to {action.action}."

    elif action.action == "talk":
        # target is optional (if player just says "talk", can talk to NPC in room)
        pass

    elif action.action == "unlock":
        if not action.direction and not action.target:
            return False, "You need to specify what door or direction to unlock."

    elif action.action in {"look", "inventory", "status"}:
        return True, "Action is valid."

    else:
        return False, "That action is not supported."

    return True, "Action is valid."
