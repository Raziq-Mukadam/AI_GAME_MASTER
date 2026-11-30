# AI Game Master — The Lost Kingdom

An interactive text adventure game powered by **FastAPI**, **Pydantic**, a **Deterministic Python Engine**, a local **Ollama** model (`qwen3:4b`), and a polished **HTML5 / CSS3 / JavaScript** web frontend.

---

## 1. Project Overview

In conventional LLM-based games, AI models frequently hallucinate: they let players walk through locked doors without keys, invent non-existent items, and grant unearned victories.

**AI Game Master** solves this by strictly separating **intent** and **narration** from **rules and state**:
1. **The AI Parser** interprets the player's natural language input into structured JSON actions.
2. **The Deterministic Python Engine** validates and executes all actions according to strict declarative rules defined in `game/world.yaml`.
3. **The SQLite Storage Layer** persists the game state and preserves complete turn-by-turn history.
4. **The Grounded AI Narrator** transforms verified outcomes into immersive fantasy prose without hallucinating items, changes, or false successes.

---

## 2. Key Features

- **Natural Language Command Processing:** Supports flexible phrasing (e.g., *"head north"*, *"pick up the old map"*, *"drink crimson potion"*, *"talk with the archivist"*).
- **Multi-Action Chaining:** Understands sequential commands joined with conjunctions (e.g., *"take rusty key and go north"*, *"go east then talk to shopkeeper"*).
- **Strict Deterministic Rule Safety:** The engine, not the model, determines success or failure. Invalid actions never change health, coins, location, or inventory.
- **Ambiguity Detection & Clarification:** If a player command is ambiguous (e.g. asking to *"use potion"* when holding both a `Health Potion` and `Greater Healing Potion`), the engine asks for clarification rather than guessing.
- **Atmospheric 8-Room Fantasy Realm:**
  - 8 interconnected locations with distinct descriptions and secrets.
  - 13 collectible and usable items (keys, healing potions, ancient tomes, relics, tools).
  - 2 locked doors requiring distinct keys (`Castle Gate` and `Underground Sanctuary`).
  - Interactive NPCs with dialogue (`Barnaby the Shopkeeper`, `Master Eldrin the Archivist`, and `Keeper Oakhaven`).
  - Village shop with dynamic purchasing and selling.
- **Persistent Sessions & Replay Facility:** Backed by SQLite. Games automatically persist across page reloads and server restarts. Full turn history can be replayed and inspected.
- **Polished Responsive Web Interface:**
  - Dark fantasy aesthetic with twilight and burnished gold styling.
  - Live character status cards (Location, animated Health Bar, Coins, Turn).
  - Interactive clickable chips for Exits, Ground Items, and Inventory shortcuts.
  - Loading states, victory modal, and game over overlays.
  - Comprehensive **Developer Debug Panel** displaying raw command, parsed actions, Accepted/Rejected status chips, engine results, and current state.
- **Offline / Mock Mode (`MOCK_LLM=1`):** Completely functional without running Ollama, enabling rapid testing, CI/CD, and offline play.

---

## 3. Architecture

```
                    ┌────────────────────────┐
                    │  Web Browser Frontend  │
                    │  (HTML5 / CSS3 / JS)   │
                    └───────────┬────────────┘
                                │  HTTP REST (/api)
                                ▼
                    ┌────────────────────────┐
                    │    FastAPI Gateway     │
                    │   (Validation Models)  │
                    └───────────┬────────────┘
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
┌───────────────────────┐                   ┌───────────────────────┐
│       AI Parser       │                   │      AI Narrator      │
│  (Ollama / Qwen3:4b   │                   │ (Grounded Storyteller │
│   or Rule Heuristic)  │                   │   or Engine Messages) │
└───────────┬───────────┘                   └───────────▲───────────┘
            │ Structured JSON Actions                   │ Verified Results
            ▼                                           │
┌───────────────────────────────────────────────────────┴───────────┐
│                    Deterministic Python Engine                    │
│           (Exits, Locked Doors, Items, Health, Economy)           │
└───────────────────────────────┬───────────────────────────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │   SQLite Persistence   │
                    │ (sessions & history)   │
                    └────────────────────────┘
```

---

## 4. Technology Stack

- **Backend:** Python 3.10+ (tested on Python 3.14), FastAPI, Uvicorn, Pydantic v2, PyYAML.
- **Storage:** SQLite 3 (local file-based persistence at `app/storage/sessions.db`).
- **AI / LLM:** Ollama running `qwen3:4b` (local inference); supports `MOCK_LLM=1` fallback.
- **Frontend:** Vanilla HTML5, modern CSS3 (Custom Properties, Flexbox, Grid), JavaScript (ES6+). No heavy client frameworks required.
- **Testing & Eval:** Pytest, custom automated benchmark evaluation runner (`eval/run_eval.py`).

---

## 5. Setup Instructions (Beginner-Friendly)

### Prerequisites

1. **Python 3.10 or higher** installed. Check with:
   ```powershell
   python --version
   ```
2. *(Optional for live LLM mode)* **Ollama** installed from [ollama.com](https://ollama.com).
   To pull the model:
   ```powershell
   ollama pull qwen3:4b
   ```

### Installation

1. **Clone or open the workspace:**
   ```powershell
   cd d:\ai-game-master
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy the example environment file:
   ```powershell
   Copy-Item .env.example .env
   ```
   - To run **with Ollama**: Ensure Ollama is running (`ollama run qwen3:4b`) and keep `MOCK_LLM=0`.
   - To run **without Ollama (Mock mode)**: Set `MOCK_LLM=1` in `.env` or in your terminal environment.

---

## 6. How to Run

### Using Makefile (Linux / macOS / Git Bash):
```bash
make run
```

### Using PowerShell (Windows Native):
```powershell
# Optional: Set mock mode for instant offline testing
$env:MOCK_LLM="1"

# Start the FastAPI server
.\venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open your browser at **[http://localhost:8000](http://localhost:8000)**.

---

## 7. How to Test

Run the complete 53-test suite verifying movement, locked doors, inventory, health caps, shop transactions, NPC dialogues, multi-action commands, ambiguity resolution, narrator grounding, room descriptions variety, room artworks validity, and API endpoints:

### Using Makefile:
```bash
make test
```

### Using PowerShell:
```powershell
.\venv\Scripts\python -m pytest -v
```

---

## 8. How to Evaluate

Execute the benchmark evaluation suite to test command understanding, rule safety, execution accuracy, rejection handling, and narration grounding across sample sessions:

### Using Makefile:
```bash
make eval
```

### Using PowerShell:
```powershell
.\venv\Scripts\python eval/run_eval.py
```

The measured results will be printed to stdout and saved directly to `eval/eval_results.json`.

---

## 9. Environment Variables

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `LLM_MODEL` | `qwen3:4b` | Ollama model identifier to use for parsing and narration |
| `OLLAMA_URL` | `http://localhost:11434/api/chat` | Local Ollama HTTP API endpoint |
| `MOCK_LLM` | `0` | Set to `1` to run in deterministic offline mock mode without Ollama |
| `HOST` | `127.0.0.1` | Server binding address |
| `PORT` | `8000` | Server HTTP port |

---

## 10. Known Limitations

1. **Local Hardware Constraints:** Running `qwen3:4b` with live Ollama requires ~3 GB of available RAM/VRAM. On CPU-only systems, inference latency may take 2–5 seconds per turn. Using `MOCK_LLM=1` eliminates all latency (< 10ms).
2. **Grammar Edge Cases:** While compound sentences with conjunctions (`and`, `then`) are fully supported, deeply nested colloquial idioms (e.g. *"could you possibly check if there's any chance I could carry the key"*) are best handled by phrasing naturally like *"take the key"*.
3. **Session Concurrency:** SQLite is configured with local file locking. It is optimal for local development and single-server deployments; high-concurrency multi-node production clusters would benefit from PostgreSQL.

---

## 11. Screenshots & Interface Preview

```
+-----------------------------------------------------------------------------------------+
| [THE LOST KINGDOM]                 Local AI Adventure                [ New Game ]       |
+-----------------------------------------------------------------------------------------+
| [ Location: Quiet Village ] [ Health: 100/100 ] [ Pouch: 20 Coins ] [ Turn: 1 ]         |
+------------------------------------------------------------------+----------------------+
| CHRONICLE: The Adventure Awaits                        [READY]   | SURROUNDINGS         |
|                                                                  | Exits: North, East   |
| > look around                                                    | Items: Old Map,      |
| A tranquil hamlet nestled in the shadow of mist-shrouded hills.  |        Torch         |
| Stone cottages line a cobblestone path leading north toward the  | Inhabitant: None     |
| wildwoods and east to a bustling general store.                  +----------------------+
|                                                                  | INVENTORY (0 items)  |
|                                                                  | (No items carried)   |
| > _                                                              +----------------------+
| [ > Enter command: e.g. look around, go north...     ] [EXECUTE] | RECENT ACTIONS       |
| Suggestions: [Look] [Inventory] [Status] [Talk] [North] [South]  | look: ACCEPTED       |
+------------------------------------------------------------------+----------------------+
| v Developer Debug Panel                                                                 |
| Last Command: look around                                                               |
| Parsed Actions: [{"action": "look"}]  | Engine Status: [1] ACCEPTED: Description returned|
+-----------------------------------------------------------------------------------------+
```

## 11. Demo Video
Video Link -> https://drive.google.com/file/d/1J6eheftY90-ZDYLULpgHNYxYEfnATubu/view?usp=sharing
