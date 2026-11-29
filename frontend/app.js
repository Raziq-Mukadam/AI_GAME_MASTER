// The Lost Kingdom — Parchment Manuscript Adventure Client Controller
const API = "/api";

let sessionId = localStorage.getItem("gameSessionId");
let isProcessing = false;
let latestState = null;
let lastRenderedEntry = null;

const $ = (id) => document.getElementById(id);

// Metadata for Rooms: Categories, Sensory Defaults, Descriptive Prose & Art
const ROOM_METADATA = {
  village: {
    title: "Quiet Village",
    category: "VALLEY OUTSKIRTS",
    description: "A tranquil hamlet nestled in the shadow of mist-shrouded hills. Stone cottages line a cobblestone path leading north toward the wildwoods and east to a bustling general store.",
    art: "/assets/rooms/village.svg",
    sound: "Distant mountain streams murmur gently, and the soft rustle of thatched eaves stirs in the breeze.",
    lighting: "Warm amber light filters through diamond-paned cottage windows onto the worn grey stones."
  },
  forest: {
    title: "Dark Forest",
    category: "FORBIDDEN WILDS",
    description: "Towering ancient pine trees blot out most of the sky. Moss-draped boughs creak in the wind. A narrow trail winds south back toward the village, east toward a rocky hillside, and north toward the silhouette of castle towers.",
    art: "/assets/rooms/forest.svg",
    sound: "The eerie hoot of a night owl and the brittle snap of dry twigs beneath the pine canopy.",
    lighting: "Pale shafts of silvery mist pierce the dense canopy, casting twisted shadows along the forest floor."
  },
  shop: {
    title: "Village Shop",
    category: "TRADING POST",
    description: "A warm, cluttered shop smelling of dried herbs and woodsmoke. Shelves are stocked with supplies, potions, and curious trinkets. Barnaby the shopkeeper stands behind a polished wooden counter.",
    art: "/assets/rooms/shop.svg",
    sound: "A cheerful brass bell tinkles over the oak door, accompanied by the gentle bubbling of an herb kettle.",
    lighting: "Cozy illumination from hanging brass lamps reflects off colorful rows of glass tincture bottles."
  },
  abandoned_mine: {
    title: "Abandoned Mine",
    category: "SUBTERRANEAN EXCAVATION",
    description: "A cavernous mine entrance carved into the mountainside. Old support beams creak under heavy rock. Broken ore carts sit on rusted iron rails leading deeper into the dark.",
    art: "/assets/rooms/abandoned_mine.svg",
    sound: "Drip... drip... water echoes rhythmically from deep fissures in the bedrock.",
    lighting: "Sparse, glittering phosphorescence from raw crystal veins gleams faintly in the pitch darkness."
  },
  ancient_library: {
    title: "Ancient Library",
    category: "SCHOLAR'S SANCTUM",
    description: "Vast concentric rows of mahogany bookshelves reach toward vaulted stone arches. Shafts of dust-mote light illuminate parchment scrolls and leather-bound tomes. Master Eldrin sits quietly at a reading desk.",
    art: "/assets/rooms/ancient_library.svg",
    sound: "The whisper of turning parchment and the faint hum of ancient warding runes.",
    lighting: "Dust motes dance in majestic beams of amber light streaming down through arched clerestory windows."
  },
  castle_gate: {
    title: "Castle Gate",
    category: "FORTRESS COURTYARD",
    description: "A colossal portcullis of black iron stands between two towering bastions of weathered stone. Statues of long-forgotten monarchs stand vigil along the battlements.",
    art: "/assets/rooms/castle_gate.svg",
    sound: "The mournful whistle of wind through cracked battlements and the fluttering of tattered royal pennants.",
    lighting: "Dramatic stormlight casts long, austere shadows across the cracked flagstones of the courtyard."
  },
  throne_room: {
    title: "Throne Room",
    category: "SEAT OF KINGS",
    description: "A cavernous hall of grand arches and banners of crimson and gold. At the far end stands an ornate throne carved from white stone, where the ancient kings once ruled.",
    art: "/assets/rooms/throne_room.svg",
    sound: "Solemn silence, broken only by the occasional flutter of birds nesting in the high stone vaulting.",
    lighting: "Brilliant shafts of kaleidoscopic light beam down from stained glass rose windows, illuminating golden flecks in the marble floor."
  },
  underground_sanctuary: {
    title: "Underground Sanctuary",
    category: "SACRED HOLLOW",
    description: "A hidden subterranean sanctuary carved from luminous quartz crystals. Pools of glowing water illuminate ancient carved pillars with an ethereal sapphire luminescence. Keeper Oakhaven kneels in quiet contemplation.",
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
 * Bold Narrator Voice Controller (Web Speech API)
 * Automatically discovers deep, commanding English male voices and tunes
 * baritone pitch and measured storytelling cadence.
 */
const NarratorVoice = {
  enabled: localStorage.getItem("narratorVoiceEnabled") !== "false",
  selectedVoice: null,

  init() {
    if (!("speechSynthesis" in window)) {
      if ($("voice-toggle")) $("voice-toggle").classList.add("hidden");
      return;
    }

    this.updateToggleUI();
    this.loadVoices();

    if (window.speechSynthesis.onvoiceschanged !== undefined) {
      window.speechSynthesis.onvoiceschanged = () => this.loadVoices();
    }

    const toggleBtn = $("voice-toggle");
    if (toggleBtn) {
      toggleBtn.addEventListener("click", () => this.toggle());
    }
  },

  loadVoices() {
    if (!("speechSynthesis" in window)) return;
    const voices = window.speechSynthesis.getVoices();
    if (!voices || voices.length === 0) return;

    // Preference hierarchy for bold, deep, dramatic narrator voices:
    // 1. Natural / Neural English male voices (e.g., "Natural", "Guy", "Ryan", "David", "George")
    // 2. Recognized deep English male voices
    // 3. Any English male voice
    // 4. Any English voice
    const candidates = [
      (v) => /natural/i.test(v.name) && /(male|guy|david|ryan|george|arthur|daniel)/i.test(v.name) && v.lang.startsWith("en"),
      (v) => /(david|ryan|george|mark|guy|arthur|oliver|daniel|richard)/i.test(v.name) && v.lang.startsWith("en"),
      (v) => /uk english male|english.*male/i.test(v.name),
      (v) => /en-gb/i.test(v.lang) && !/female|zira|susan|hazel/i.test(v.name),
      (v) => v.lang.startsWith("en-GB"),
      (v) => v.lang.startsWith("en-US") && !/female|zira|susan|hazel/i.test(v.name),
      (v) => v.lang.startsWith("en")
    ];

    for (const test of candidates) {
      const match = voices.find(test);
      if (match) {
        this.selectedVoice = match;
        break;
      }
    }

    if (!this.selectedVoice && voices.length > 0) {
      this.selectedVoice = voices[0];
    }
  },

  toggle() {
    this.enabled = !this.enabled;
    localStorage.setItem("narratorVoiceEnabled", this.enabled ? "true" : "false");
    this.updateToggleUI();

    if (!this.enabled && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    } else if (this.enabled) {
      this.speak("Narrator voice active.");
    }
  },

  updateToggleUI() {
    const btn = $("voice-toggle");
    const icon = $("voice-icon");
    const label = $("voice-label");
    if (!btn || !icon || !label) return;

    if (this.enabled) {
      btn.classList.remove("voice-muted");
      icon.textContent = "🔊";
      label.textContent = "Voice: ON";
      btn.title = "Narrator voice is ON (click to mute)";
    } else {
      btn.classList.add("voice-muted");
      icon.textContent = "🔇";
      label.textContent = "Voice: MUTED";
      btn.title = "Narrator voice is MUTED (click to enable)";
    }
  },

  cleanText(text) {
    if (!text) return "";
    return text
      .replace(/\[.*?\]/g, "")
      .replace(/\(.*?could.*?\)/gi, "")
      .replace(/[✦✧❖🧭📜👑🗝️🧪⚗️🌿🔥⛏️📖💎🛡️🔮⚜️✍️🔊🕯️]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  },

  speak(rawText) {
    if (!this.enabled || !("speechSynthesis" in window)) return;
    const text = this.cleanText(rawText);
    if (!text) return;

    try {
      window.speechSynthesis.cancel();

      const utterance = new SpeechSynthesisUtterance(text);
      if (this.selectedVoice) {
        utterance.voice = this.selectedVoice;
      }

      // Bold, deep Game Master tuning:
      // Lower pitch (0.82) creates an authoritative, resonant baritone tone
      utterance.pitch = 0.82;
      // Slightly measured pace (0.92) for clear, dramatic storytelling cadence
      utterance.rate = 0.92;
      utterance.volume = 1.0;

      utterance.onstart = () => {
        if ($("voice-toggle")) $("voice-toggle").classList.add("voice-speaking");
      };
      utterance.onend = () => {
        if ($("voice-toggle")) $("voice-toggle").classList.remove("voice-speaking");
      };
      utterance.onerror = () => {
        if ($("voice-toggle")) $("voice-toggle").classList.remove("voice-speaking");
      };

      window.speechSynthesis.speak(utterance);
    } catch (err) {
      console.warn("Voice narration error:", err);
    }
  }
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
 * Append entry to Adventure Chronicle Feed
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
  entryEl.className = "chronicle-entry";

  // Player Command Header
  let playerRow = null;
  if (command) {
    playerRow = document.createElement("div");
    playerRow.className = "entry-quill-command";

    const turnSpan = document.createElement("span");
    turnSpan.className = "entry-turn-tag";
    const currentTurn = latestState ? latestState.turn_count : 0;
    turnSpan.textContent = `Turn ${currentTurn}`;
    playerRow.appendChild(turnSpan);

    const cmdSpan = document.createElement("span");
    cmdSpan.className = "entry-cmd-text";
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
    // Add audio replay button
    if (playerRow) {
      const replayBtn = document.createElement("button");
      replayBtn.type = "button";
      replayBtn.className = "voice-replay-btn";
      replayBtn.title = "Listen to narration voice";
      replayBtn.innerHTML = "<span>🔊</span> Listen";
      replayBtn.addEventListener("click", () => NarratorVoice.speak(narration));
      playerRow.appendChild(replayBtn);
    }

    const proseCard = document.createElement("div");
    proseCard.className = `chronicle-prose ${narrativeClass}`;
    proseCard.textContent = narration;
    entryEl.appendChild(proseCard);

    // Speak automatically if bold voice is enabled
    NarratorVoice.speak(narration);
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
    description: "An unfamiliar territory unfolds before you in the Lost Kingdom.",
    art: "/assets/rooms/village.svg",
    sound: "The gentle murmur of the surrounding wilds.",
    lighting: "Ambient light illuminates your path."
  };

  // Header & Status
  $("location").textContent = meta.title;
  $("room-display-name").textContent = meta.title;
  if ($("room-tag-category")) {
    $("room-tag-category").textContent = meta.category;
  }
  if ($("room-prose-description")) {
    $("room-prose-description").textContent = meta.description;
  }

  // Sensory details
  $("sensory-sound-text").textContent = meta.sound;
  $("sensory-lighting-text").textContent = meta.lighting;

  // Active Quest Objective Update based on crown possession
  if (state.inventory && state.inventory.includes("golden_crown")) {
    if ($("active-quest-name")) $("active-quest-name").textContent = "The Sovereign Return";
    if ($("active-quest-desc")) $("active-quest-desc").textContent = "You bear the Golden Crown! Escape the fortress and return safely to the Quiet Village to restore the realm.";
  } else {
    if ($("active-quest-name")) $("active-quest-name").textContent = "The Sovereign Crown";
    if ($("active-quest-desc")) $("active-quest-desc").textContent = "Recover the fabled Golden Crown from the high throne room and deliver it safely to the Quiet Village.";
  }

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
  if (pct < 35) {
    healthBar.style.background = "linear-gradient(90deg, #dc2626, #b91c1c)";
    healthBar.classList.add("health-pulse-danger");
  } else if (pct < 65) {
    healthBar.style.background = "linear-gradient(90deg, #d97706, #b45309)";
    healthBar.classList.remove("health-pulse-danger");
  } else {
    healthBar.style.background = "linear-gradient(90deg, #059669, #047857)";
    healthBar.classList.remove("health-pulse-danger");
  }

  // Coins & Turns
  $("coins").textContent = `${state.coins ?? 0} Gold`;
  $("turn").textContent = `Turn ${state.turn_count ?? 0}`;

  // Quest / Status Pill
  const statusEl = $("game-status");
  if (state.game_won) {
    statusEl.textContent = "Victory!";
    statusEl.className = "parchment-quest-status";
    showVictoryModal(state);
  } else if (state.game_over) {
    statusEl.textContent = "Defeated";
    statusEl.className = "parchment-quest-status";
    showGameOverModal();
  } else {
    statusEl.textContent = "Exploring";
    statusEl.className = "parchment-quest-status";
  }

  // Inventory & Ground items
  renderInventory(state.inventory || []);
  renderGroundItems(state);

  // Update Adaptive Suggestions
  updateAdaptiveSuggestions(state);
}

/**
 * Render player inventory list with token cards matching reference rewards row
 */
function renderInventory(items) {
  const list = $("inventory");
  list.replaceChildren();

  $("inventory-count").textContent = `${items.length} item${items.length === 1 ? "" : "s"}`;

  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.className = "inventory-empty-note";
    li.innerHTML = '<span class="empty-tray-icon">👝</span><p>Your pack carries no relics</p>';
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
    li.className = "inventory-token-card";

    const discSpan = document.createElement("span");
    let discType = "token-disc-wrap";
    if (itemId.includes("gem")) discType += " disc-gem";
    else if (itemId.includes("potion")) discType += " disc-potion";
    else if (itemId.includes("salve")) discType += " disc-salve";
    else if (itemId.includes("amulet")) discType += " disc-amulet";
    else if (itemId.includes("shield")) discType += " disc-shield";
    discSpan.className = discType;
    discSpan.textContent = ITEM_ICONS[itemId] || "📦";
    li.appendChild(discSpan);

    const metaDiv = document.createElement("div");
    metaDiv.className = "token-meta";

    const nameSpan = document.createElement("span");
    nameSpan.className = "token-name";
    nameSpan.textContent = formatName(itemId);
    metaDiv.appendChild(nameSpan);

    const qtySpan = document.createElement("span");
    qtySpan.className = "token-qty";
    qtySpan.textContent = qty > 1 ? `x${qty}` : "1 relic";
    metaDiv.appendChild(qtySpan);

    li.appendChild(metaDiv);

    // "Use" / "Consume" button for usable items
    const useBtn = document.createElement("button");
    useBtn.type = "button";
    useBtn.className = "token-action-btn";
    useBtn.textContent = itemId.includes("potion") || itemId.includes("salve") ? "Consume" : "Use";
    useBtn.title = `Use ${formatName(itemId)}`;
    useBtn.addEventListener("click", () => sendCommand(`use ${itemId.replace(/_/g, " ")}`));
    li.appendChild(useBtn);

    list.appendChild(li);
  });
}

/**
 * Render ground items or shop wares in current room
 */
function renderGroundItems(state) {
  const container = $("room-items");
  container.replaceChildren();

  const subhead = $("room-items-subhead");
  const currentRoom = state ? state.current_room : "village";

  // If inside the shop, show Barnaby's wares ledger with prices and one-click buy buttons
  if (currentRoom === "shop") {
    if (subhead) subhead.textContent = "BARNABY'S WARES (FOR SALE)";
    const shopWares = [
      { id: "health_potion", name: "Health Potion", icon: "🧪", price: 10 },
      { id: "herbal_salve", name: "Herbal Salve", icon: "🌿", price: 5 },
      { id: "torch", name: "Torch", icon: "🔥", price: 5 },
      { id: "old_map", name: "Old Map", icon: "📜", price: 4 },
    ];
    shopWares.forEach((w) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "parchment-ground-chip";
      btn.textContent = `💰 ${w.icon} Buy ${w.name} (${w.price}g)`;
      btn.title = `Purchase ${w.name} for ${w.price} coins`;
      btn.addEventListener("click", () => sendCommand(`buy ${w.id.replace(/_/g, " ")}`));
      container.appendChild(btn);
    });
    return;
  }

  if (subhead) subhead.textContent = "GROUND RELICS";

  if (!state || !state.item_locations) {
    container.innerHTML = '<span class="faint-ink">No items on ground</span>';
    return;
  }

  const itemsInRoom = Object.entries(state.item_locations)
    .filter(([_, loc]) => loc === currentRoom)
    .map(([itemId]) => itemId);

  if (itemsInRoom.length === 0) {
    container.innerHTML = '<span class="faint-ink">No items on ground</span>';
    return;
  }

  itemsInRoom.forEach((itemId) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "parchment-ground-chip";
    const icon = ITEM_ICONS[itemId] || "✨";
    btn.textContent = `+ ${icon} Take ${formatName(itemId)}`;
    btn.title = `Pick up ${formatName(itemId)}`;
    btn.addEventListener("click", () => sendCommand(`take ${itemId.replace(/_/g, " ")}`));
    container.appendChild(btn);
  });
}

/**
 * Update Surroundings: Exits, NPC & Sensory Prose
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
        exitsContainer.innerHTML = '<span class="faint-ink">No exits visible</span>';
      } else {
        exitEntries.forEach(([dir, dest]) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "parchment-path-chip";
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
      $("room-npc").innerHTML = `<button type="button" class="parchment-npc-chip" id="npc-talk-btn">💬 Speak with ${res.npc}</button>`;
      $("npc-talk-btn").addEventListener("click", () => sendCommand("talk"));
    } else if (res.action && res.action.action === "look") {
      $("room-npc").innerHTML = '<span class="faint-ink">Nobody here</span>';
    }

    // Sensory details & dynamic prose from look/move
    if (res.description && $("room-prose-description")) {
      $("room-prose-description").textContent = res.description;
    }
    if (res.sound && $("sensory-sound-text")) {
      $("sensory-sound-text").textContent = res.sound;
    }
    if (res.lighting && $("sensory-lighting-text")) {
      $("sensory-lighting-text").textContent = res.lighting;
    }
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
    btn.className = "parchment-suggestion-chip";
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
    addChip("💬 Talk to Barnaby", "talk to shopkeeper");
    addChip("🧪 Buy Health Potion (10g)", "buy health potion");
    addChip("🌿 Buy Herbal Salve (5g)", "buy herbal salve");
    addChip("🔥 Buy Torch (5g)", "buy torch");
    addChip("📜 Buy Old Map (4g)", "buy old map");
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
    li.className = "deed-ink-row";

    const textSpan = document.createElement("span");
    textSpan.className = "deed-text";
    textSpan.textContent = label;

    const badge = document.createElement("span");
    badge.className = `deed-badge ${entry.success ? "badge-ok" : "badge-err"}`;
    badge.textContent = entry.success ? "ACCEPTED" : "REJECTED";

    li.appendChild(textSpan);
    li.appendChild(badge);

    const emptyChild = historyList.querySelector(".faint-ink");
    if (emptyChild) {
      historyList.removeChild(emptyChild);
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
    const color = res.success ? "#166534" : "#991b1b";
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
  $("loading-msg").textContent = "Weaving a fresh journey in the chronicle...";

  try {
    const res = await fetch(`${API}/new`, { method: "POST" });
    if (!res.ok) throw new Error("Could not initialize game on server.");

    const data = await res.json();
    sessionId = data.session_id;
    localStorage.setItem("gameSessionId", sessionId);

    // Reset UI
    $("story").replaceChildren();
    $("history").innerHTML = '<li class="faint-ink">No deeds recorded yet</li>';
    lastRenderedEntry = null;

    updateState(data.state);
    appendJournalEntry(
      "",
      "You awaken upon the time-worn flagstones of the Quiet Village. The morning mist carries the scent of mountain pine and peat smoke. Whispers of the ancient Golden Crown stir within your heart."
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
    appendJournalEntry("", "Your chronicled journey has been restored from parchment. Survey your surroundings or forge onward.");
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
    appendJournalEntry("", "Click 'New Journey' above to begin your quest.");
    return;
  }

  if (isProcessing) return;
  isProcessing = true;
  $("send-command").disabled = true;
  $("ai-loading").classList.remove("hidden");
  $("loading-msg").textContent = "The Chronicler records your deed...";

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
      throw new Error("Your session was not found. Please click 'New Journey' to restart.");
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
NarratorVoice.init();

if (sessionId) {
  loadExistingSession(sessionId);
}
