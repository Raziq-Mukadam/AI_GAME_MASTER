# The Lost Kingdom — Game Rules and Mechanics Guide

Welcome to **The Lost Kingdom**, a deterministic interactive fantasy adventure narrated by AI.

---

## 1. Core Principles

1. **Deterministic Authority:** The Python game engine is the sole arbiter of state and truth. No action succeeds unless validated by the rules. The AI parser interprets player commands into structured actions, and the AI narrator conveys the verified outcomes in vivid prose without hallucinating items, changes, or false successes.
2. **State Immutability on Rejection:** If an action fails (e.g., trying to move through a wall, pick up an item not present, or buy something without enough coin), the game state remains completely unchanged.
3. **Turn Progression:** Every accepted action that interacts with the world advances the player's turn counter. Rejected commands do not penalize the player's turn count or stats.

---

## 2. World Exploration and Movement

- The kingdom comprises **8 interconnected locations**:
  - `Quiet Village` (Starting hub: roads lead North to the Forest, East to the Shop, West to the Library)
  - `Dark Forest` (Wildwoods connecting South to Village, North to Castle Gate, East to Abandoned Mine)
  - `Village Shop` (Trading post run by Barnaby the Shopkeeper; exit West to Village)
  - `Abandoned Mine` (Subterranean excavation; exit West to Dark Forest)
  - `Ancient Library` (Archive overseen by Master Eldrin; exits East to Village, North to Sanctuary)
  - `Castle Gate` (Courtyard entrance; exits South to Forest, North to Throne Room)
  - `Throne Room` (Ancient royal court housing the Golden Crown; exit South to Castle Gate)
  - `Underground Sanctuary` (Sacred cavern tended by Keeper Oakhaven; exit South to Library)
- **Movement Rules:**
  - Movement is valid only along established cardinal directions (`north`, `south`, `east`, `west`).
  - Attempting to move in an undefined direction produces a clear rejection message explaining that no exit exists in that direction.

---

## 3. Locked Doors and Keys

- There are **2 locked doors** guarding secret and royal areas:
  1. **Castle Gate (`forest` -> `north` to `castle_gate`):** Locked with a rusted chain. Requires the `Rusty Key` (located in the `Abandoned Mine`).
  2. **Sanctuary Door (`ancient_library` -> `north` to `underground_sanctuary`):** Sealed with runic magic. Requires the `Silver Key` (located in the `Ancient Library`).
- **Unlocking Mechanism:**
  - When moving through a locked door while possessing the corresponding key in inventory, the door unlocks.
  - If the player attempts to enter without the required key, the door remains shut and the player stays in their current room.
  - Doors, once unlocked, remain unlocked for the duration of the adventure.

---

## 4. Inventory, Items, and Usables

- **Collectible Items:** Over 12 items exist across the realm, including:
  - `Rusty Key` (Unlocks the Castle Gate)
  - `Silver Key` (Unlocks the Sanctuary Door)
  - `Golden Crown` (Royal quest item required for victory)
  - `Health Potion` (Restores 30 Health Points)
  - `Greater Healing Potion` (Restores 60 Health Points)
  - `Herbal Salve` (Restores 15 Health Points)
  - `Old Map` (Readable cartographic survey of the realm)
  - `Ancient Tome` (Readable historical grimoire)
  - `Torch` (Illumination tool)
  - `Mining Pick` (Excavation tool)
  - `Glowing Gem` (Precious gemstone)
  - `Iron Shield` (Royal defensive guard)
  - `Sacred Amulet` (Blessed sanctuary relic)
- **Item Resolution & Ambiguity:**
  - Items can be referenced by ID (`rusty_key`), display name (`Rusty Key`), or natural colloquialisms (`the key`, `rusty key`, `potion`).
  - If a player's query is ambiguous (e.g. asking to "take potion" when both a `Health Potion` and `Greater Healing Potion` are available), the engine rejects the command and asks the player to clarify which item they intended.
  - An item can only be picked up if it is present in the player's current room.
  - Duplicate pickups are strictly prohibited. Once picked up, an item leaves the room and enters player inventory.
- **Item Usage & Health Rules:**
  - Items must reside in the player's inventory to be used.
  - Health starts at **100** and can never exceed **100** or drop below **0**.
  - Using a healing item when health is already at 100 is rejected with a message stating health is already full.
  - Healing items restore up to their defined value, capped at maximum health (100).
  - Healing items are consumed upon successful use. Non-consumable items (tools, books, keys) remain in inventory after inspection or use.

---

## 5. Commerce and Trading

- **Shop Location:** The `Village Shop` sells essential supplies.
- **Purchasing Rules:**
  - Buying items is only permitted while inside the shop.
  - Available stock:
    - `Health Potion`: 10 coins
    - `Herbal Salve`: 5 coins
    - `Torch`: 5 coins
    - `Old Map`: 4 coins
  - The player starts with **20 coins**.
  - Transactions require sufficient coin balance. If coins < total cost, the purchase is rejected without deducting coins or granting items.
  - Successful purchases deduct the exact cost and deposit the purchased item directly into the player's inventory.
- **Selling Rules:**
  - The player may sell tradeable items in the shop for coins, receiving 50% of their base value or fair trade value.

---

## 6. NPC Interaction and Conversation

- Interactive non-player characters are present in designated sanctuaries:
  - **Barnaby the Shopkeeper** in the `Village Shop`
  - **Master Eldrin the Archivist** in the `Ancient Library`
  - **Keeper Oakhaven** in the `Underground Sanctuary`
- Talking to an NPC in their room provides contextual hints, lore, and directions.
- Talking when no NPC is present in the room yields a clear response that nobody is there to converse with.

---

## 7. Victory and Defeat Conditions

- **Victory Condition:**
  - The player must navigate into the deep royal citadel, reach the `Throne Room`, recover the `Golden Crown`, and bring it safely back to the `Quiet Village`.
  - When the player enters the `Quiet Village` (or obtains the crown while in the village), the game registers victory (`game_won = True`).
- **Defeat Condition:**
  - If the player's health drops to 0, the game registers defeat (`game_over = True`).
- **Post-Game State:**
  - Once a game is won or over, no further actions can modify the world; the player must start a new session to embark on a fresh journey.

---

## 8. Environmental Hazards, Traps, and Enemies

The wilderness beyond the Quiet Village harbors perils that test the adventurer's vitality:

- **Poison Brambles (`Dark Forest`):**
  - Vicious thorns scrape across unwary travelers, inflicting **15 damage**.
  - **Countermeasure:** Carrying an `Iron Shield` deflects the briars, avoiding all damage.
- **Subterranean Cave-In (`Abandoned Mine`):**
  - Pitch-black darkness and crumbling tunnel ceilings collapse upon travelers, inflicting **20 damage**.
  - **Countermeasure:** Carrying a lit `Torch` illuminates unstable rock overhead and warns the adventurer in time to step clear.
- **Citadel Specter (`Castle Gate`):**
  - A shrieking vengeful wraith haunts the fortress battlements, dealing **25 damage** in chilling ghostly frost.
  - **Countermeasure:** The consecrated `Sacred Amulet` from the Underground Sanctuary repels the spectral presence with radiant celestial warding.

Hazards are defined completely in YAML (`game/world.yaml`), trigger deterministically upon entering the perilous zone, record in session state, and can be survived or restored using the realm's healing potions.
