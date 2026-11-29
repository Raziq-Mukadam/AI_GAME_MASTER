# Architectural & Engineering Decisions (DECISIONS.md)

This document chronicles key technical decisions, trade-offs, and rationale adopted during the development of **AI Game Master: The Lost Kingdom**.

---

## Decision 1: Deterministic Python Engine as the Sole Source of Truth

- **Context:** Early text adventure prototypes often entrust game state to large language models, allowing the model to decide whether a player succeeds or fails.
- **Problem:** LLMs are probabilistic text predictors. They hallucinate items, ignore locked doors, allow unearned power increases, and suffer from context-window amnesia.
- **Decision:** All state transitions (location, inventory, health, coins, door states, and victory) are strictly governed by deterministic Python code and loaded from a single declarative `world.yaml` file. The LLM only parses intent and narrates verified outcomes.
- **Impact:** 100% rule consistency. If an action fails, state is guaranteed immutable.

---

## Decision 2: Dual Mode Execution (`MOCK_LLM=0` vs `MOCK_LLM=1`)

- **Context:** Testing and running the project in CI environments, development containers, or machines without local GPU/Ollama setup.
- **Decision:** Implemented a robust rule-based mock parser and deterministic narrator triggered when `MOCK_LLM=1`.
  - The mock parser uses token heuristics, clause segmentation, and regex to handle single and multi-action commands, directions, synonyms, and articles.
  - The real mode invokes Ollama (`qwen3:4b`) with strict JSON schema constraints and safe timeouts.
- **Impact:** Unit tests execute in under 2 seconds without external dependencies, while the live game offers full AI phrasing flexibility.

---

## Decision 3: SQLite Persistence for Seamless Save & Continue and Replay

- **Context:** The initial prototype used an in-memory dictionary `_sessions = {}`, causing game state loss upon server reload.
- **Decision:** Built a clean SQLite storage layer with two tables:
  1. `sessions`: Stores latest validated `GameState` JSON keyed by UUID.
  2. `turn_history`: Stores chronological turn records (command, parsed actions, engine result, narration, state snapshot).
- **Impact:**
  - Games automatically survive server restarts.
  - Frontend auto-resumes sessions via `localStorage`.
  - Built-in replay debugging endpoint `/api/session/{id}/replay`.

---

## Decision 4: Ambiguity Resolution Over Guesswork

- **Context:** Players often type partial names like `take potion` or `take key`.
- **Decision:**
  - If a target matches a single item in the candidate pool, it resolves automatically.
  - If a target matches multiple items (e.g. `Health Potion` and `Greater Healing Potion`), the engine refuses to guess. It returns an explanatory clarification prompt: *"Did you mean the Health Potion or the Greater Healing Potion? Please specify."*
- **Impact:** Prevents unintended item consumption or misuse.

---

## Decision 5: Non-Capturing Regex Clause Segmentation for Multi-Action Parsing

- **Context:** Players combine actions (e.g. *"take rusty key and go north"*, *"go east then talk to shopkeeper"*).
- **Decision:** Re-architected clause splitting using non-capturing lookaheads on known action verbs (`(?:go|move|take|buy|use...)`).
- **Impact:** Accurately isolates multi-action sentences into sequential sub-actions without splitting compound noun phrases like *"bread and cheese"*.

---

## Decision 6: Rich Interactive Frontend with Developer Debug Panel

- **Context:** Users need visual feedback on their stats and surroundings, while developers need to verify that AI parsing and deterministic validation match.
- **Decision:**
  - Designed an atmospheric fantasy UI featuring dark twilight themes, gold accents, responsive grids, and animated health meters.
  - Interactive chip controls: clicking an exit button runs `go <dir>`, clicking a ground item badge runs `take <item>`, clicking an inventory item offers instant `use` shortcuts.
  - Developer Debug Panel: Inspects raw input, parsed JSON actions, Accepted/Rejected status chips, engine results, and current engine state in real time.
