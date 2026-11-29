# Project Brief: AI Game Master — The Lost Kingdom

## 1. Executive Summary

**AI Game Master: The Lost Kingdom** is a text-based fantasy adventure that bridges the creativity of local large language models with the rigor of deterministic game state machines.

The system addresses a fundamental limitation in generative game AI: **hallucination and state drift**. In conventional LLM games, the model often invents items, bypasses rules, teleports players across locked doors, or grants unearned rewards. In AI Game Master, the AI **never** decides game rules or state outcomes. The local model acts exclusively as:
1. **Action Parser:** Translates unstructured natural language into structured, validated JSON actions.
2. **Grounded Narrator:** Crafts atmospheric storytelling strictly constrained by verified engine outcomes.

---

## 2. Core Pillars & Architecture

```
[Player Natural Language Input]
               │
               ▼
   [AI Parser (Ollama / Qwen3:4b)]
               │ (Structured JSON actions)
               ▼
[Deterministic Game Engine & Validator (Python)]
  ├── Room exits & locked doors (Keys)
  ├── Inventory rules & item resolution
  ├── Health, caps, & healing mechanics
  ├── Commerce (Pricing & balance checks)
  ├── NPC dialogues
  └── Win / Loss state evaluations
               │
               ▼ (Verified Outcomes + State)
  [Persistence Layer (SQLite Database)]
               │
               ▼
   [AI Narrator (Grounded Storytelling)]
               │
               ▼
   [Interactive Web Client (HTML5 / CSS3 / JS)]
```

### Key Engineering Decisions:
- **Zero Cloud AI Dependency:** Completely local execution powered by Ollama (`qwen3:4b`). Supports `MOCK_LLM=1` for offline environments and fast CI testing.
- **Strict Deterministic Authority:** The Python game engine is the single source of truth. Invalid actions never mutate health, coins, location, or inventory.
- **Ambiguity Guard:** When user intent matches multiple candidates, the engine rejects silent assumptions and requests clarification.
- **Full Turn Traceability & Replay:** Every turn, structured action, outcome, and state is preserved in SQLite for post-game replays and developer debugging.

---

## 3. Game World: The Lost Kingdom

- **8 Interconnected Rooms:** Quiet Village (hub), Dark Forest, Village Shop, Abandoned Mine, Ancient Library, Castle Gate, Grand Throne Room, Underground Sanctuary.
- **13 Balanced Relics & Collectibles:** Keys, potions, elixirs, tools, ancient tomes, and the sacred Golden Crown.
- **2 Locked Barriers:** Heavy Castle Gate (requires Rusty Key) and Runic Sanctuary Door (requires Silver Key).
- **Interactive NPCs:** Barnaby the Merchant, Master Eldrin the Archivist, and Keeper Oakhaven.
- **Victory Condition:** Navigate to the high Throne Room, recover the Golden Crown, and safely deliver it back to the Quiet Village.
