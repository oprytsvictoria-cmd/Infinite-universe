# Software Design Document (SDD)
**Project Name:** RPG Character Catalog, Text Combat Engine & Structured Lore Editor  
**Version:** 1.2  
**Architecture Style:** Layered Architecture + Command / Template Method / Strategy / Observer / Memento / Visitor  

---

## 1. Purpose and Scope
This document describes the software architecture, business logic mechanics, local image buffering, game state persistence, and Command-Line Interface (CLI) design of a modular console application integrating three domains:
1. **Topic 1 — Character Catalog:** Synchronizing characters from `https://jmp.blue` (with offline fallback), downloading and caching character portraits locally (`storage/images/`) to reduce redundant server requests, creating custom characters, and persisting the catalog to JSON.
2. **Topic 2 — Text-Based Combat Game:** Selecting playable characters, running a turn-based combat loop with encapsulated mathematical formulas, dynamically switching combat strategies, saving active game states & custom characters (`save-game`), and resuming combat from the last save (`load-game`).
3. **Topic 3 — Custom Domain (Structured Text & Lore Editor):** Managing structured documents with undo history (`Memento`) and multi-format export (`Visitor`).

---

## 2. System Architecture & Project Structure

The project strictly follows **SOLID principles** and separates concerns across four layers:

```text
RPG_CLI_System/
├── core/                        # Domain Models & Business Logic (Zero I/O dependencies)
│   ├── characters.py            # Character, Warrior, Mage, Item, CombatMath, Strategy, Observer, GameEngine
│   └── text.py                  # Document, TextElements, DocumentBuilder, Visitor, Memento
├── infra/                       # External Integrations, Persistence, Image Cache & Console I/O
│   ├── display.py               # IConsoleDisplay & StandardConsoleDisplay
│   ├── data.py                  # ISerializer, JSONDataMapper & FileStorageRepository
│   └── remote.py                # GenshinHttpClient (API client, offline fallback & image cache)
├── cli/                         # Command-Line Interface & Presentation Layer
│   ├── commands.py              # Command, Interpreter (Template Method) & 3 Mode Interpreters
│   └── presenter.py             # GamePresenter & TextPresenter
├── tests/                       # Unit & Integration Tests
│   └── test_cli_full.py         # Automated tests for Catalog, Image Cache, Save/Load Game, and Editor
├── DESIGN_DOCUMENT.md           # This architectural specification
├── README.md                    # Quickstart & repository overview
└── main.py                      # Application Entry Point & Mode Router
```

### Layer Responsibilities
* **Core Layer (`core/`):** Contains pure domain entities (`Warrior`, `Mage`, `Item`, `Weapon`, `Armor`, `Document`), stateless combat mathematics (`CombatMath`), and behavioral design patterns (`IAttackStrategy`, `IDocumentVisitor`, `DocumentMemento`, `GameEventManager`). It has zero direct dependencies on console I/O, HTTP clients, or file paths.
* **Infrastructure Layer (`infra/`):** Abstracts external dependencies behind interfaces (`IConsoleDisplay`, `ISerializer`). Handles JSON persistence (`storage/characters.json`, `storage/game_save.json`, `storage/game_results.json`), disk-based portrait caching (`storage/images/`), and HTTP requests to `https://jmp.blue` with an automatic offline fallback generator.
* **Presentation & CLI Layer (`cli/`):** Implements the **Command** and **Template Method** patterns. `Interpreter` manages the REPL loop, while dedicated `Presenter` classes format domain objects and observer events for console output.

---

## 3. Detailed CLI & Business Logic Specification

### 3.1 Mode 1: Character Catalog (`CatalogInterpreter`)

| Command | Arguments | Action Description |
| :--- | :--- | :--- |
| `list` | none | Displays all available characters (built-in, API-synced, and user-created). |
| `sync` | none | Fetches remote character data via `GenshinHttpClient`, downloads portraits to `storage/images/` (skipping already cached files), and registers characters. |
| `info` | `<char_id>` | Outputs full character dossier: stats, description, remote `image_url`, and `local_image_path`. |
| `create` | none | Interactive wizard creating a custom `Warrior` or `Mage` and caching its portrait locally. |
| `save` | none | Serializes all current characters (including user-created ones and cached paths) to `storage/characters.json`. |
| `load` | none | Restores saved characters from `storage/characters.json`. |

### 3.2 Mode 2: Text-Based Combat Game (`GameInterpreter`)

| Command | Arguments | Action Description |
| :--- | :--- | :--- |
| `roster` | none | Lists available characters for battle. |
| `select` | `<p1_id> <p2_id>` | Assigns Player 1 and Player 2 fighters. |
| `start` | none | Initializes active match state, resets HP to max, and starts the turn-based session. |
| `attack` | none | Executes the active fighter's `IAttackStrategy`, updates HP, logs the turn, and switches turns. |
| `strategy` | `<melee\|shield\|pyroblast>` | Dynamically swaps the active fighter's combat algorithm (`Strategy` pattern). |
| `status` | none | Displays current HP, ATK, ARM, active turn, and match status. |
| `save-game` | none | Saves the complete active battle state (exact HP, active turn, strategies, combat log, and custom characters) to `storage/game_save.json`. |
| `load-game` | none | Restores the last saved game state from `storage/game_save.json` so the match can immediately continue from the exact saved turn. |
| `save-result` | none | Appends completed match summary and log to `storage/game_results.json`. |

#### Combat Mechanics & Mathematical Model (`CombatMath` & `Strategy`)
1. **Effective Stats:**
   * $\text{Total ATK} = \text{Base ATK} + \text{Weapon Bonus}$
   * $\text{Total ARM} = \text{Base ARM} + \text{Armor Bonus}$
   * $\text{HP Clamping}: \text{HP}_{\text{new}} = \max(0, \min(\text{HP}_{\text{current}} - \text{Damage}, \text{Max HP}))$
2. **Attack Strategies (`IAttackStrategy`):**
   * **Melee (`MeleeAttackStrategy`):** $\text{Damage} = \max(1, \text{ATK}_{\text{attacker}} - \text{ARM}_{\text{target}})$
   * **Shield Slam (`ShieldSlamStrategy`):** $\text{Damage} = \max(1, (\text{ATK}_{\text{attacker}} + \lfloor \text{ARM}_{\text{attacker}} / 2 \rfloor) - \text{ARM}_{\text{target}})$
   * **Pyroblast (`PyroblastAttackStrategy`):** $\text{Magic Damage} = \text{ATK}_{\text{attacker}} \times 2$, $\text{Self Recoil} = \lfloor \text{Magic Damage} / 3 \rfloor$

### 3.3 Mode 3: Structured Text & Lore Editor (`TextInterpreter`)
Supports `add-h <level> <text>`, `add-p <text>`, `add-img <alt> <url>`, `undo` (`Memento`), `render [md|plain]` (`Visitor`), and `export-doc <filename>`.

---

## 4. Data Persistence & Image Buffering Architecture

### 4.1 Local Image Caching System (`GenshinHttpClient.download_and_cache_image`)
To minimize HTTP requests to `https://jmp.blue` and prepare local graphical assets for the future GUI component, the system implements a disk-based image buffer in `storage/images/`:
1. **Cache Hit Check (Buffering):** Before making an HTTP request for a portrait, `download_and_cache_image()` checks whether `storage/images/<character_name>.png` already exists on disk. If present, the local file path is returned immediately without contacting the remote server.
2. **Download & Local Storage:** On a cache miss, the client fetches the binary image from `image_url` and writes it to `storage/images/<character_name>.png`.
3. **Offline Resilience:** If the network is unavailable or a test URL is supplied, the client generates a valid fallback PNG binary on disk so `Character.local_image_path` always points to an existing local file.

### 4.2 Game State Save & Resume Architecture (`save-game` / `load-game`)
Unlike archival match logs (`storage/game_results.json`), the active game persistence mechanism (`storage/game_save.json`) captures a complete runtime snapshot so a battle can be paused and resumed seamlessly from the last save:
1. **Serialization (`GameEngine.export_game_state` & `Character.to_dict`):**
   * Saves the full character catalog (preserving user-created characters and their `local_image_path`).
   * Serializes both active fighters (`player1`, `player2`) including their exact remaining `current_health` and active `IAttackStrategy` class name (`MeleeAttackStrategy`, `ShieldSlamStrategy`, or `PyroblastAttackStrategy`).
   * Stores `active_turn` (`1` or `2`), `game_started`, `winner`, and the step-by-step `battle_log`.
2. **Deserialization & Continuation (`GameEngine.import_game_state` & `Character.from_dict`):**
   * Reconstructs all `Character` objects (`Warrior`/`Mage`), restores their exact HP and combat strategies, and reactivates the `GameEngine` turn loop.
   * Once `load-game` completes, the player immediately continues the battle from the exact saved turn using `attack` or `strategy`.
