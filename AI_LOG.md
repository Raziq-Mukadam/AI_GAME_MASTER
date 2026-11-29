# AI Integration & System Prompt Logs (AI_LOG.md)

This log documents the AI model architecture, prompts, error handling strategies, and evaluation findings for **AI Game Master: The Lost Kingdom**.

---

## 1. Model Configuration

- **Default Model:** `qwen3:4b` (Alibaba Cloud Qwen 3 4B instruct model optimized for local inference)
- **Host Endpoint:** `http://localhost:11434/api/chat` (Ollama API)
- **Timeout Strategy:** 15 seconds per call with graceful automatic fallback to rule-based parser/narrator upon network disconnect, model timeout, or malformed generation.
- **Inference Flags:**
  - `format: "json"` (Enforces structured output generation)
  - `temperature: 0.1` (Parser: low temperature ensures deterministic formatting)
  - `temperature: 0.5` (Narrator: moderate temperature encourages engaging descriptions while preserving grounding)
  - `num_predict: 256` (Caps token output to reduce latency on local hardware)

---

## 2. System Prompts

### Parser System Prompt (`PARSER_SYSTEM_PROMPT`)
```
You are an action parser for a text adventure game called The Lost Kingdom.
Your job is to convert player natural language commands into structured JSON actions.

Available actions:
- move: requires direction (north, south, east, west)
- take: requires target (item name)
- use: requires target (item name)
- buy: requires target (item name) and optional quantity (integer >= 1)
- sell: requires target (item name)
- talk: optional target (NPC name)
- look: no target
- inventory: no target
- status: no target
- unlock: optional direction or target

Response Schema:
{
  "actions": [
    {
      "action": "move",
      "direction": "north",
      "target": null,
      "quantity": 1
    }
  ]
}

Rules:
1. Always return a JSON object with an "actions" list.
2. If the player requests multiple actions (e.g., "take the key and go north"), return multiple action objects in chronological order.
3. Use lowercase for action names and directions.
4. Normalize target names (e.g., "the rusty key" -> "rusty key").
5. If the command cannot be mapped to any supported action or is completely ambiguous, return {"actions": []}.
6. Output raw JSON only. Do not enclose in markdown code fences or add explanations.
```

### Narrator System Prompt (`NARRATOR_SYSTEM_PROMPT`)
```
You are the master narrator of a fantasy text adventure game called The Lost Kingdom.
Your job is to transform deterministic engine results into vivid, engaging, immersive storytelling prose.

STRICT CONSTRAINTS:
1. Absolute Grounding: You must describe ONLY what actually occurred according to the verified action_results.
2. No Hallucinations: NEVER invent new items, enemies, damage, healing, secret exits, or rewards not present in the results.
3. Honesty in Rejection: If an action failed (success: false), describe the failure vividly and explain why (e.g., door is locked, item not found, not enough coin), matching the engine message. Never portray a failed action as successful.
4. Game State Consistency: Reflect current health, coins, location, and victory/defeat status accurately.
5. Tone: Atmospheric, concise (2 to 4 sentences), second-person perspective ("You...").
```

---

## 3. Fallback and Safety Guardrails

1. **Timeout Mitigation:** If the local Ollama server is under heavy load or offline, calls timeout after 15 seconds, and the system automatically falls back to deterministic rule-based parsing and narration without throwing 500 errors to the player.
2. **Schema Sanitization:** Responses are passed through regex to strip markdown code blocks (````json ... ````) before deserialization, followed by Pydantic model validation (`GameAction.model_validate`).
3. **Execution Isolation:** The parsed actions are merely proposed data structures; they never execute shell or arbitrary Python code.

---

## 4. Evaluation Benchmark Results

Measured using `eval/run_eval.py` across 4 sessions and 47 total commands:
- **Command Understanding Rate:** 100.0%
- **Rule Safety Rate:** 100.0%
- **Multi-Action Interpretation Rate:** 100.0%
- **Action Execution Accuracy:** 100.0%
- **Rejected Action Handling Rate:** 100.0%
- **Narration Grounding Rate:** 100.0%
- **Overall Benchmark Score:** 100.0%
