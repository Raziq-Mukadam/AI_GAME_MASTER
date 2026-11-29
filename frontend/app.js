// The Lost Kingdom — Polished Client Controller
const API = "/api";

let sessionId = localStorage.getItem("gameSessionId");
let isProcessing = false;
let latestState = null;

const $ = (id) => document.getElementById(id);

/**
 * Format string to Title Case with underscores converted to spaces
 */
function formatItemName(str) {
  if (!str) return "";
  return str
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * Append entry to story chronicle
 */
function appendStory(command, narration) {
  const story = $("story");

  // Remove welcome screen if present
  const welcome = story.querySelector(".story-welcome");
  if (welcome) {
    story.removeChild(welcome);
  }

  const entry = document.createElement("div");
  entry.className = "story-entry";

  if (command) {
    const cmdEl = document.createElement("div");
    cmdEl.className = "story-cmd";
    cmdEl.textContent = `> ${command}`;
    entry.appendChild(cmdEl);
  }

  if (narration) {
    const proseEl = document.createElement("div");
    proseEl.className = "story-prose";
    proseEl.textContent = narration;
    entry.appendChild(proseEl);
  }

  story.appendChild(entry);
  story.scrollTop = story.scrollHeight;
}

/**
 * Update all UI state displays
 */
function updateState(state) {
  if (!state) return;
  latestState = state;

  // Session badge
  if (sessionId) {
    $("session-badge").classList.remove("hidden");
    $("session-indicator").textContent = `Session: ${sessionId.slice(0, 8)}...`;
  }

  // Location
  const roomName = formatItemName(state.current_room || "Unknown");
  $("location").textContent = roomName;
  $("room-name-header").textContent = roomName;

  // Health
  const health = state.health ?? 100;
  const maxHealth = state.max_health ?? 100;
  $("health-ratio").textContent = `${health} / ${maxHealth}`;
  const pct = Math.max(0, Math.min(100, (health / maxHealth) * 100));
  $("health-bar").style.width = `${pct}%`;
  if (pct < 30) {
    $("health-bar").style.background = "linear-gradient(90deg, #ef4444, #dc2626)";
  } else if (pct < 60) {
    $("health-bar").style.background = "linear-gradient(90deg, #f59e0b, #d97706)";
  } else {
    $("health-bar").style.background = "linear-gradient(90deg, #22c55e, #16a34a)";
  }

  // Coins & Turn
  $("coins").textContent = `${state.coins ?? 0} Coins`;
  $("turn").textContent = `Turn ${state.turn_count ?? 0}`;

  // Game Status Pill
  const statusEl = $("game-status");
  if (state.game_won) {
    statusEl.textContent = "Victory!";
    statusEl.className = "status-pill status-won";
    showVictoryModal(state);
  } else if (state.game_over) {
    statusEl.textContent = "Defeated";
    statusEl.className = "status-pill status-over";
    showGameOverModal();
  } else {
    statusEl.textContent = "Exploring";
    statusEl.className = "status-pill status-ready";
  }

  // Inventory
  renderInventory(state.inventory || []);

  // Update room items & exits if available in latest action results or state
  renderGroundItems(state);
}

/**
 * Render items currently carried by player
 */
function renderInventory(items) {
  const inventoryList = $("inventory");
  inventoryList.replaceChildren();

  $("inventory-count").textContent = `${items.length} item${items.length === 1 ? "" : "s"}`;

  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.className = "empty-state";
    li.textContent = "No items carried";
    inventoryList.appendChild(li);
    return;
  }

  items.forEach((itemId) => {
    const li = document.createElement("li");
    li.className = "inventory-item";

    const nameSpan = document.createElement("span");
    nameSpan.textContent = formatItemName(itemId);
    li.appendChild(nameSpan);

    const actionsDiv = document.createElement("div");
    actionsDiv.className = "inventory-item-actions";

    const useBtn = document.createElement("button");
    useBtn.type = "button";
    useBtn.className = "action-tiny-btn";
    useBtn.textContent = "Use";
    useBtn.title = `Use ${formatItemName(itemId)}`;
    useBtn.addEventListener("click", () => sendCommand(`use ${itemId.replace(/_/g, " ")}`));
    actionsDiv.appendChild(useBtn);

    li.appendChild(actionsDiv);
    inventoryList.appendChild(li);
  });
}

/**
 * Render ground items from item_locations in current room
 */
function renderGroundItems(state) {
  const container = $("room-items");
  container.replaceChildren();

  if (!state || !state.item_locations) {
    container.innerHTML = '<span class="empty-badge">None</span>';
    return;
  }

  const currentRoom = state.current_room;
  const itemsInRoom = Object.entries(state.item_locations)
    .filter(([_, loc]) => loc === currentRoom)
    .map(([itemId]) => itemId);

  if (itemsInRoom.length === 0) {
    container.innerHTML = '<span class="empty-badge">None</span>';
    return;
  }

  itemsInRoom.forEach((itemId) => {
    const badge = document.createElement("button");
    badge.type = "button";
    badge.className = "item-badge";
    badge.textContent = `+ Take ${formatItemName(itemId)}`;
    badge.title = `Pick up ${formatItemName(itemId)}`;
    badge.addEventListener("click", () => sendCommand(`take ${itemId.replace(/_/g, " ")}`));
    container.appendChild(badge);
  });
}

/**
 * Update surroundings exits and NPC if reported by look/move
 */
function updateSurroundings(actionResults) {
  if (!actionResults || actionResults.length === 0) return;

  actionResults.forEach((res) => {
    if (res.exits) {
      const exitsContainer = $("room-exits");
      exitsContainer.replaceChildren();

      const exitEntries = Object.entries(res.exits);
      if (exitEntries.length === 0) {
        exitsContainer.innerHTML = '<span class="empty-badge">None visible</span>';
      } else {
        exitEntries.forEach(([dir, dest]) => {
          const badge = document.createElement("button");
          badge.type = "button";
          badge.className = "exit-badge";
          badge.textContent = `${dir.toUpperCase()} → ${formatItemName(dest)}`;
          badge.title = `Move ${dir}`;
          badge.addEventListener("click", () => sendCommand(`go ${dir}`));
          exitsContainer.appendChild(badge);
        });
      }
    }

    if (res.npc) {
      $("room-npc").innerHTML = `<span class="npc-badge">👤 ${res.npc}</span>`;
    } else if (res.action && res.action.action === "look") {
      $("room-npc").innerHTML = '<span class="empty-badge">None</span>';
    }
  });
}

/**
 * Update recent action history list
 */
function updateHistory(actionResults) {
  const historyList = $("history");

  if (!actionResults || actionResults.length === 0) return;

  actionResults.forEach((entry) => {
    const action = entry.action || {};
    const actionName = action.action || "command";
    const target = action.direction || action.target || "";
    const label = target ? `${actionName} (${target})` : actionName;

    const li = document.createElement("li");
    li.className = "history-item";

    const textSpan = document.createElement("span");
    textSpan.textContent = label;

    const badge = document.createElement("span");
    badge.className = entry.success ? "badge-accepted" : "badge-rejected";
    badge.textContent = entry.success ? "ACCEPTED" : "REJECTED";

    li.appendChild(textSpan);
    li.appendChild(badge);

    // Keep history at max 10 entries
    if (historyList.children.length === 1 && historyList.children[0].classList.contains("empty-state")) {
      historyList.replaceChildren();
    }
    historyList.prepend(li);
    while (historyList.children.length > 10) {
      historyList.removeChild(historyList.lastChild);
    }
  });
}

/**
 * Update Developer Debug Panel
 */
function updateDebug(command, actions, state) {
  $("debug-last-cmd").textContent = command || "—";
  $("debug-actions").textContent = JSON.stringify(actions || [], null, 2);
  $("debug-state").textContent = JSON.stringify(state || {}, null, 2);

  const statusContainer = $("debug-results-status");
  statusContainer.replaceChildren();

  if (!actions || actions.length === 0) {
    statusContainer.textContent = "No actions executed.";
    return;
  }

  actions.forEach((res, i) => {
    const div = document.createElement("div");
    div.style.marginBottom = "4px";
    const statusText = res.success ? "✓ ACCEPTED" : "✗ REJECTED";
    const color = res.success ? "#4ade80" : "#f87171";
    div.innerHTML = `<strong style="color: ${color}">[${i + 1}] ${statusText}</strong>: ${res.message || ""}`;
    statusContainer.appendChild(div);
  });
}

/**
 * Modals
 */
function showVictoryModal(state) {
  $("modal-victory-turns").textContent = state.turn_count || 0;
  $("modal-victory-health").textContent = `${state.health || 0} HP`;
  $("modal-victory-coins").textContent = `${state.coins || 0} Coins`;
  $("victory-modal").classList.remove("hidden");
}

function showGameOverModal() {
  $("gameover-modal").classList.remove("hidden");
}

function closeModals() {
  $("victory-modal").classList.add("hidden");
  $("gameover-modal").classList.add("hidden");
}

/**
 * Start a brand-new game session
 */
async function startNewGame() {
  closeModals();
  $("ai-loading").classList.remove("hidden");
  $("loading-msg").textContent = "Creating a fresh adventure in the Lost Kingdom...";

  try {
    const res = await fetch(`${API}/new`, { method: "POST" });
    if (!res.ok) throw new Error("Could not initialize game on server.");

    const data = await res.json();
    sessionId = data.session_id;
    localStorage.setItem("gameSessionId", sessionId);

    // Reset UI
    $("story").replaceChildren();
    $("history").innerHTML = '<li class="empty-state">No actions taken</li>';
    updateState(data.state);

    appendStory("", "You awaken in the Quiet Village of the Lost Kingdom. The air is cool, and legends of the fabled Golden Crown stir in your mind.");

    // Initial look
    await sendCommand("look around");
  } catch (err) {
    appendStory("", `Error starting game: ${err.message}`);
  } finally {
    $("ai-loading").classList.add("hidden");
  }
}

/**
 * Resume or continue an existing session from localStorage
 */
async function loadExistingSession(id) {
  $("ai-loading").classList.remove("hidden");
  $("loading-msg").textContent = "Resuming your saved journey from local storage...";

  try {
    const res = await fetch(`${API}/session/${id}`);
    if (!res.ok) {
      // Session expired or not found on server
      localStorage.removeItem("gameSessionId");
      sessionId = null;
      $("session-badge").classList.add("hidden");
      return;
    }

    const data = await res.json();
    sessionId = data.session_id;
    updateState(data.state);
    appendStory("", "Saved journey resumed. Enter a command or click 'Look' to inspect your surroundings.");
    await sendCommand("look around");
  } catch (err) {
    console.warn("Could not resume session:", err);
  } finally {
    $("ai-loading").classList.add("hidden");
  }
}

/**
 * Execute player natural-language command
 */
async function sendCommand(commandText) {
  const command = (commandText || "").trim();
  if (!command) return;

  if (!sessionId) {
    appendStory("", "Please click 'New Game' to begin your adventure.");
    return;
  }

  if (isProcessing) return;
  isProcessing = true;
  $("send-command").disabled = true;
  $("ai-loading").classList.remove("hidden");
  $("loading-msg").textContent = "The AI Game Master is resolving your actions...";

  try {
    const res = await fetch(`${API}/turn`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: sessionId,
        command: command,
      }),
    });

    if (res.status === 404) {
      localStorage.removeItem("gameSessionId");
      sessionId = null;
      $("session-badge").classList.add("hidden");
      throw new Error("Your session was not found. Please click 'New Game' to restart.");
    }

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Server returned error (${res.status})`);
    }

    const data = await res.json();

    // Append to chronicle
    appendStory(command, data.narration);

    // Update state and UI
    updateState(data.state);
    updateSurroundings(data.actions);
    updateHistory(data.actions);
    updateDebug(command, data.actions, data.state);

  } catch (err) {
    appendStory(command, `An error occurred: ${err.message}`);
  } finally {
    isProcessing = false;
    $("send-command").disabled = false;
    $("ai-loading").classList.add("hidden");
  }
}

// Event Listeners
$("new-game").addEventListener("click", startNewGame);
$("modal-new-game-btn").addEventListener("click", startNewGame);
$("modal-gameover-restart-btn").addEventListener("click", startNewGame);

$("command-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $("command");
  const val = input.value;
  input.value = "";
  sendCommand(val);
});

// Quick action chips
document.querySelectorAll("[data-command]").forEach((btn) => {
  btn.addEventListener("click", () => {
    sendCommand(btn.dataset.command);
  });
});

// Auto-resume if saved session exists
if (sessionId) {
  loadExistingSession(sessionId);
}
