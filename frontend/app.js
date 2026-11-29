// The Lost Kingdom — Premium RPG Client Controller
const API = "/api";

let sessionId = localStorage.getItem("gameSessionId");
let isProcessing = false;
let latestState = null;
let lastRenderedEntry = null;

const $ = (id) => document.getElementById(id);

// Metadata for Rooms: Categories, Sensory Defaults & Art
const ROOM_METADATA = {
  village: {
    title: "Quiet Village",
    category: "VALLEY OUTSKIRTS",
    art: "/assets/rooms/village.svg",
    sound: "Distant mountain streams murmur gently, and the soft rustle of thatched eaves stirs in the breeze.",
    lighting: "Warm amber light filters through diamond-paned cottage windows onto the worn grey stones."
  },
  forest: {
    title: "Dark Forest",
    category: "FORBIDDEN WILDS",
    art: "/assets/rooms/forest.svg",
    sound: "The eerie hoot of a night owl and the brittle snap of dry twigs beneath the pine canopy.",
    lighting: "Pale shafts of silvery mist pierce the dense canopy, casting twisted shadows along the forest floor."
  },
  shop: {
    title: "Village Shop",
    category: "TRADING POST",
    art: "/assets/rooms/shop.svg",
    sound: "A cheerful brass bell tinkles over the oak door, accompanied by the gentle bubbling of an herb kettle.",
    lighting: "Cozy illumination from hanging brass lamps reflects off colorful rows of glass tincture bottles."
  },
  abandoned_mine: {
    title: "Abandoned Mine",
    category: "SUBTERRANEAN EXCAVATION",
    art: "/assets/rooms/abandoned_mine.svg",
    sound: "Drip... drip... water echoes rhythmically from deep fissures in the bedrock.",
    lighting: "Sparse, glittering phosphorescence from raw crystal veins gleams faintly in the pitch darkness."
  },
  ancient_library: {
    title: "Ancient Library",
    category: "SCHOLAR'S SANCTUM",
    art: "/assets/rooms/ancient_library.svg",
    sound: "The whisper of turning parchment and the faint hum of ancient warding runes.",
    lighting: "Dust motes dance in majestic beams of amber light streaming down through arched clerestory windows."
  },
  castle_gate: {
    title: "Castle Gate",
    category: "FORTRESS COURTYARD",
    art: "/assets/rooms/castle_gate.svg",
    sound: "The mournful whistle of wind through cracked battlements and the fluttering of tattered royal pennants.",
    lighting: "Dramatic stormlight casts long, austere shadows across the cracked flagstones of the courtyard."
  },
  throne_room: {
    title: "Throne Room",
    category: "SEAT OF KINGS",
    art: "/assets/rooms/throne_room.svg",
    sound: "Solemn silence, broken only by the occasional flutter of birds nesting in the high stone vaulting.",
    lighting: "Brilliant shafts of kaleidoscopic light beam down from stained glass rose windows, illuminating golden flecks in the marble floor."
  },
  underground_sanctuary: {
    title: "Underground Sanctuary",
    category: "SACRED HOLLOW",
    art: "/assets/rooms/underground_sanctuary.svg",
    sound: "The melodic, crystalline chime of subterranean waterfalls cascading into still, glowing pools.",
    lighting: "Bioluminescent teal and azure moss bathes the cavern in an ethereal, soothing glow."
  }
};

// Item Icons Map
const ITEM_ICONS = {
  rusty_key: "🗝️",
  silver_key: "🗝️",
  golden_crown: "👑",
  health_potion: "🧪",
  greater_healing_potion: "⚗️",
  herbal_salve: "🌿",
  old_map: "📜",
  torch: "🔥",
  mining_pick: "⛏️",
  ancient_tome: "📖",
  glowing_gem: "💎",
  iron_shield: "🛡️",
  sacred_amulet: "🔮"
};

/**
 * Convert snake_case or ids to Title Case
 */
function formatName(str) {
  if (!str) return "";
  return str
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * Append entry to Adventure Journal Feed
 */
function appendJournalEntry(command, narration, actionResults = []) {
  if (!narration && !command) return;

  // Prevent exact duplicate consecutive entries
  const entryKey = `${command}|${narration}`;
  if (lastRenderedEntry === entryKey) return;
  lastRenderedEntry = entryKey;

  const feed = $("story");

  // Remove initial welcome screen if present
  const welcome = feed.querySelector(".journal-welcome-entry");
  if (welcome) {
    feed.removeChild(welcome);
  }

  const entryEl = document.createElement("div");
  entryEl.className = "journal-entry";

  // Player Command Header
  if (command) {
    const playerRow = document.createElement("div");
    playerRow.className = "entry-player-wrap";

    const turnSpan = document.createElement("span");
    turnSpan.className = "turn-badge";
    const currentTurn = latestState ? latestState.turn_count : 0;
    turnSpan.textContent = `Turn ${currentTurn}`;
    playerRow.appendChild(turnSpan);

    const cmdSpan = document.createElement("div");
    cmdSpan.className = "player-quill-cmd";
    cmdSpan.textContent = `> ${command}`;
    playerRow.appendChild(cmdSpan);

    entryEl.appendChild(playerRow);
  }

  // Determine narrative style classification
  let narrativeClass = "narrative-normal";
  if (latestState && latestState.game_won) {
    narrativeClass = "narrative-victory";
  } else if (actionResults.some((r) => r.action && r.action.action === "talk")) {
    narrativeClass = "narrative-dialogue";
  } else if (actionResults.some((r) => r.action && r.action.action === "take" && r.success)) {
    narrativeClass = "narrative-discovery";
  } else if (actionResults.length > 0 && actionResults.every((r) => !r.success)) {
    narrativeClass = "narrative-rejected";
  }

  if (narration) {
    const proseCard = document.createElement("div");
    proseCard.className = `narrator-prose-card ${narrativeClass}`;
    proseCard.textContent = narration;
    entryEl.appendChild(proseCard);
  }

  feed.appendChild(entryEl);
  feed.scrollTop = feed.scrollHeight;
}

/**
 * Update UI with latest game state
 */
function updateState(state) {
  if (!state) return;
  latestState = state;

  // Session badge
  if (sessionId) {
    $("session-badge").classList.remove("hidden");
    $("session-indicator-text").textContent = `Session: ${sessionId.slice(0, 8)}...`;
  }

  // Room Metadata & Artwork
  const roomId = state.current_room || "village";
  const meta = ROOM_METADATA[roomId] || {
    title: formatName(roomId),
    category: "THE REALM",
    art: "/assets/rooms/village.svg",
    sound: "The gentle murmur of the surrounding wilds.",
    lighting: "Ambient light illuminates your path."
  };

  // Header & Status
  $("location").textContent = meta.title;
  $("room-display-name").textContent = meta.title;
  $("room-tag-category").textContent = meta.category;

  // Sensory details
  $("sensory-sound-text").textContent = meta.sound;
  $("sensory-lighting-text").textContent = meta.lighting;

  // Update Artwork
  const artImg = $("room-art-img");
  if (artImg.getAttribute("src") !== meta.art) {
    artImg.style.opacity = "0.3";
    artImg.src = meta.art;
    artImg.onload = () => {
      artImg.style.opacity = "1";
    };
    artImg.onerror = () => {
      artImg.src = "/assets/rooms/village.svg";
      artImg.style.opacity = "1";
    };
  }

  // Health
  const health = state.health ?? 100;
  const maxHealth = state.max_health ?? 100;
  $("health-ratio").textContent = `${health} / ${maxHealth}`;
  const pct = Math.max(0, Math.min(100, (health / maxHealth) * 100));
  const healthBar = $("health-bar");
  healthBar.style.width = `${pct}%`;
  if (pct < 30) {
    healthBar.style.background = "linear-gradient(90deg, #ef4444, #dc2626)";
  } else if (pct < 60) {
    healthBar.style.background = "linear-gradient(90deg, #f59e0b, #d97706)";
  } else {
    healthBar.style.background = "linear-gradient(90deg, #10b981, #059669)";
  }

  // Coins & Turns
  $("coins").textContent = `${state.coins ?? 0} Gold`;
  $("turn").textContent = `Turn ${state.turn_count ?? 0}`;

  // Quest / Status Pill
  const statusEl = $("game-status");
  if (state.game_won) {
    statusEl.textContent = "Victory!";
    statusEl.className = "quest-pill quest-won";
    showVictoryModal(state);
  } else if (state.game_over) {
    statusEl.textContent = "Defeated";
    statusEl.className = "quest-pill quest-lost";
    showGameOverModal();
  } else {
    statusEl.textContent = "Exploring";
    statusEl.className = "quest-pill quest-active";
  }

  // Inventory & Ground items
  renderInventory(state.inventory || []);
  renderGroundItems(state);

  // Update Adaptive Suggestions
  updateAdaptiveSuggestions(state);
}

/**
 * Render player inventory list with cards and action buttons
 */
function renderInventory(items) {
  const list = $("inventory");
  list.replaceChildren();

  $("inventory-count").textContent = `${items.length} item${items.length === 1 ? "" : "s"}`;

  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.className = "inventory-empty-state";
    li.innerHTML = '<span class="empty-backpack-icon">👝</span><p>Your pack is currently empty</p>';
    list.appendChild(li);
    return;
  }

  // Group item counts
  const counts = {};
  items.forEach((item) => {
    counts[item] = (counts[item] || 0) + 1;
  });

  Object.entries(counts).forEach(([itemId, qty]) => {
    const li = document.createElement("li");
    li.className = "inventory-item-card";

    const info = document.createElement("div");
    info.className = "item-info";

    const icon = document.createElement("span");
    icon.className = "item-avatar-icon";
    icon.textContent = ITEM_ICONS[itemId] || "📦";
    info.appendChild(icon);

    const nameText = document.createElement("span");
    nameText.className = "item-name-text";
    nameText.textContent = formatName(itemId);
    info.appendChild(nameText);

    if (qty > 1) {
      const qtyTag = document.createElement("span");
      qtyTag.className = "item-qty-tag";
      qtyTag.textContent = `(x${qty})`;
      info.appendChild(qtyTag);
    }
    li.appendChild(info);

    const btns = document.createElement("div");
    btns.className = "item-btns";

    // "Use" button for usable items
    const useBtn = document.createElement("button");
    useBtn.type = "button";
    useBtn.className = "item-action-tiny";
    useBtn.textContent = itemId.includes("potion") || itemId.includes("salve") ? "Consume" : "Use";
    useBtn.title = `Use ${formatName(itemId)}`;
    useBtn.addEventListener("click", () => sendCommand(`use ${itemId.replace(/_/g, " ")}`));
    btns.appendChild(useBtn);

    li.appendChild(btns);
    list.appendChild(li);
  });
}

/**
 * Render ground items in current room
 */
function renderGroundItems(state) {
  const container = $("room-items");
  container.replaceChildren();

  if (!state || !state.item_locations) {
    container.innerHTML = '<span class="faint-italic">No items on the ground</span>';
    return;
  }

  const currentRoom = state.current_room;
  const itemsInRoom = Object.entries(state.item_locations)
    .filter(([_, loc]) => loc === currentRoom)
    .map(([itemId]) => itemId);

  if (itemsInRoom.length === 0) {
    container.innerHTML = '<span class="faint-italic">No items on the ground</span>';
    return;
  }

  itemsInRoom.forEach((itemId) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "ground-item-chip";
    const icon = ITEM_ICONS[itemId] || "✨";
    btn.textContent = `+ ${icon} Take ${formatName(itemId)}`;
    btn.title = `Pick up ${formatName(itemId)}`;
    btn.addEventListener("click", () => sendCommand(`take ${itemId.replace(/_/g, " ")}`));
    container.appendChild(btn);
  });
}

/**
 * Update Surroundings: Exits & NPC
 */
function updateSurroundings(actionResults) {
  if (!actionResults || actionResults.length === 0) return;

  actionResults.forEach((res) => {
    // Exits
    if (res.exits) {
      const exitsContainer = $("room-exits");
      exitsContainer.replaceChildren();

      const exitEntries = Object.entries(res.exits);
      if (exitEntries.length === 0) {
        exitsContainer.innerHTML = '<span class="faint-italic">No exits visible</span>';
      } else {
        exitEntries.forEach(([dir, dest]) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "pathway-chip";
          const dirArrow = dir === "north" ? "↑" : dir === "south" ? "↓" : dir === "east" ? "→" : "←";
          btn.textContent = `${dirArrow} ${dir.toUpperCase()} (${formatName(dest)})`;
          btn.title = `Move ${dir} toward ${formatName(dest)}`;
          btn.addEventListener("click", () => sendCommand(`go ${dir}`));
          exitsContainer.appendChild(btn);
        });
      }
    }

    // NPC
    if (res.npc) {
      $("room-npc").innerHTML = `<button type="button" class="npc-chip" id="npc-talk-btn">💬 Speak with ${res.npc}</button>`;
      $("npc-talk-btn").addEventListener("click", () => sendCommand("talk"));
    } else if (res.action && res.action.action === "look") {
      $("room-npc").innerHTML = '<span class="faint-italic">Nobody here</span>';
    }

    // Sensory details from look
    if (res.sound) $("sensory-sound-text").textContent = res.sound;
    if (res.lighting) $("sensory-lighting-text").textContent = res.lighting;
  });
}

/**
 * Update dynamic adaptive suggestions based on state and surroundings
 */
function updateAdaptiveSuggestions(state) {
  const container = $("adaptive-chips");
  container.replaceChildren();

  const addChip = (text, cmd) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "rpg-chip";
    btn.textContent = text;
    btn.dataset.command = cmd;
    btn.addEventListener("click", () => sendCommand(cmd));
    container.appendChild(btn);
  };

  addChip("👁️ Look", "look around");
  addChip("🎒 Inventory", "check inventory");
  addChip("📊 Status", "check status");

  const room = state.current_room;

  // Contextual actions per room
  if (room === "shop") {
    addChip("💬 Talk to Shopkeeper", "talk to shopkeeper");
    addChip("💰 Buy Health Potion (10g)", "buy health potion");
    addChip("⬅️ Go West (Village)", "go west");
  } else if (room === "ancient_library") {
    addChip("💬 Talk to Master Eldrin", "talk to scholar");
    addChip("➡️ Go East (Forest)", "go east");
  } else if (room === "underground_sanctuary") {
    addChip("💬 Talk to Keeper Oakhaven", "talk to hermit");
    addChip("⬇️ Go South (Library)", "go south");
  } else if (room === "village") {
    addChip("⬆️ Go North (Forest)", "go north");
    addChip("➡️ Go East (Shop)", "go east");
  } else if (room === "forest") {
    addChip("⬇️ Go South (Village)", "go south");
    addChip("⬅️ Go West (Library)", "go west");
    addChip("➡️ Go East (Mine)", "go east");
    addChip("⬆️ Go North (Castle Gate)", "go north");
  } else if (room === "throne_room") {
    addChip("👑 Take Golden Crown", "take golden crown");
    addChip("⬇️ Go South (Castle Gate)", "go south");
  } else if (room === "castle_gate") {
    addChip("⬆️ Go North (Throne Room)", "go north");
    addChip("⬇️ Go South (Forest)", "go south");
  } else if (room === "abandoned_mine") {
    addChip("⬅️ Go West (Forest)", "go west");
  }

  // Suggest picking up items present in room
  if (state.item_locations) {
    Object.entries(state.item_locations)
      .filter(([_, loc]) => loc === room)
      .slice(0, 2)
      .forEach(([itemId]) => {
        addChip(`+ Take ${formatName(itemId)}`, `take ${itemId.replace(/_/g, " ")}`);
      });
  }
}

/**
 * Update Recent Deeds Log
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
    li.className = "deed-row";

    const textSpan = document.createElement("span");
    textSpan.className = "deed-label";
    textSpan.textContent = label;

    const badge = document.createElement("span");
    badge.className = entry.success ? "badge-accepted-pill" : "badge-rejected-pill";
    badge.textContent = entry.success ? "ACCEPTED" : "REJECTED";

    li.appendChild(textSpan);
    li.appendChild(badge);

    if (historyList.children.length === 1 && historyList.children[0].classList.contains("deeds-empty-state")) {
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
    statusContainer.textContent = "No actions processed.";
    return;
  }

  actions.forEach((res, i) => {
    const div = document.createElement("div");
    div.style.marginBottom = "4px";
    const statusText = res.success ? "✓ ACCEPTED" : "✗ REJECTED";
    const color = res.success ? "#34d399" : "#f87171";
    div.innerHTML = `<strong style="color: ${color}">[${i + 1}] ${statusText}</strong>: ${res.message || ""}`;
    statusContainer.appendChild(div);
  });
}

/**
 * Modal Handlers
 */
function showVictoryModal(state) {
  $("modal-victory-turns").textContent = `${state.turn_count || 0} Turns`;
  $("modal-victory-health").textContent = `${state.health || 0} HP`;
  $("modal-victory-coins").textContent = `${state.coins || 0} Gold`;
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
 * Start New Game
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
    $("history").innerHTML = '<li class="deeds-empty-state">No deeds recorded yet</li>';
    lastRenderedEntry = null;

    updateState(data.state);
    appendJournalEntry(
      "",
      "You awaken upon the time-worn stones of the Quiet Village in the Lost Kingdom. The air smells of sweet pine and woodsmoke. Whispers of the ancient Golden Crown stir within your heart."
    );

    // Look around automatically
    await sendCommand("look around");
  } catch (err) {
    appendJournalEntry("", `Error starting game: ${err.message}`);
  } finally {
    $("ai-loading").classList.add("hidden");
  }
}

/**
 * Continue / Resume Saved Session
 */
async function loadExistingSession(id) {
  $("ai-loading").classList.remove("hidden");
  $("loading-msg").textContent = "Restoring your journey from the chronicles...";

  try {
    const res = await fetch(`${API}/session/${id}`);
    if (!res.ok) {
      localStorage.removeItem("gameSessionId");
      sessionId = null;
      $("session-badge").classList.add("hidden");
      $("continue-game").classList.add("hidden");
      return;
    }

    const data = await res.json();
    sessionId = data.session_id;
    $("continue-game").classList.remove("hidden");
    updateState(data.state);
    appendJournalEntry("", "Your chronicled journey has been restored. Survey your surroundings or forge onward.");
    await sendCommand("look around");
  } catch (err) {
    console.warn("Could not resume session:", err);
  } finally {
    $("ai-loading").classList.add("hidden");
  }
}

/**
 * Send player command to backend API
 */
async function sendCommand(commandText) {
  const command = (commandText || "").trim();
  if (!command) return;

  if (!sessionId) {
    appendJournalEntry("", "Click 'New Game' above to begin your quest.");
    return;
  }

  if (isProcessing) return;
  isProcessing = true;
  $("send-command").disabled = true;
  $("ai-loading").classList.remove("hidden");
  $("loading-msg").textContent = "The Game Master is weaving your fate...";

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

    // Update state first
    updateState(data.state);

    // Append to chronicle
    appendJournalEntry(command, data.narration, data.actions);

    // Update Surroundings, History & Debug Trace
    updateSurroundings(data.actions);
    updateHistory(data.actions);
    updateDebug(command, data.actions, data.state);

  } catch (err) {
    appendJournalEntry(command, `An obstacle halts your progress: ${err.message}`);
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

if ($("continue-game")) {
  $("continue-game").addEventListener("click", () => {
    if (sessionId) loadExistingSession(sessionId);
  });
}

$("command-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $("command");
  const val = input.value;
  input.value = "";
  sendCommand(val);
});

// Initial boot check
if (sessionId) {
  loadExistingSession(sessionId);
}
