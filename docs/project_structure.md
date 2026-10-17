# Shōtei Sushiya — Project Structure & Architecture Guide

## 1. Project Overview & Objectives

* **Coursework:** CT029-3-2 Imaging and Special Effects Group Assignment (Level 2, APU 2026)
* **Weightage:** 60% of total module grade
* **Framework / Engine:** Python Arcade (Graphics & Engine) + Pillow (Image Processing)
* **Team Structure:** 4 members (Each member is strictly responsible for 1 distinct interactive scene)
* **Theme:** Interactive Dining Experience (*Shōtei Sushiya*)

### Narrative Premise
Far away on a tranquil island, **Shōtei** runs her beloved little restaurant, **"Shōtei Sushiya"**. One morning, a postman arrives by boat delivering a surprise letter from her family announcing an upcoming visit: *"Make sure you prepare plenty of delicious food for us!"* Accompanying the letter is a package containing an archipelago map and a culinary checklist of essential ingredients.

To welcome her parents with an unforgettable feast (**Nigiri Sushi**, **Gyudon**, and **Golden Fried Rice**), Shōtei embarks on an island-hopping adventure across **Momoshima Fishing Island**, the **Farming Island**, and back home to her **Restaurant Kitchen**.

---

## 2. Scene Allocation & Workload Matrix

Each member has full ownership of one complete scene from start to finish:

| Scene | Member | Story Beat | Core Gameplay Mechanics | Special Effects (Visual & Audio) |
| :--- | :--- | :--- | :--- | :--- |
| **Scene 1: Home Restaurant (Adventure Opening)** | Member 1 | **The Call to Adventure:** Shōtei is at her restaurant. A postman arrives at the shore by boat, delivers the parents' letter, island map, and ingredient checklist parcel. | • Top-down restaurant & dock navigation<br>• Postman boat arrival animation<br>• Letter opening & parcel unboxing popup UI<br>• Quest journal initialization | • Warm morning restaurant lighting & window sunbeams<br>• Water ripples around postman's docking boat<br>• UI parcel pop/unfold scale animations<br>• Typewriter dialogue audio + Shōtei/Postman Animalese voice blips |
| **Scene 2: Momoshima Island (Fishing & Dock Captain)** | Member 2 | **The Seafood Harvest:** Shōtei arrives at Momoshima Island. Captain Hook demands the rare rainbow "Mythical Fish" in exchange for a travel ticket. | • Shoreline exploration & rod casting<br>• Fishing choice: Manual aiming vs. Random shallows<br>• Hook minigame: Catch or Run (release)<br>• Netting minigame: 5 swing attempts to secure catch<br>• Trade Mythical Fish $\rightarrow$ Boat Ticket with Captain Hook | • Dynamic ocean wave crests, foam, and surf lines<br>• Mythical Fish rainbow shimmering shader/palette effect<br>• Water splashes, bite alert ripples, sand step particles<br>• Reel tension audio, splash sounds & Captain Hook deep voice blips |
| **Scene 3: Farming Island (Agriculture & Livestock)** | Member 3 | **The Land's Bounty:** Shōtei arrives by boat at the farm jetty to collect rice, vegetables, eggs, and fresh beef. | • Farmland seed planting & crop growth timer<br>• Sickle vegetable harvesting<br>• Rice station: input paddy $\rightarrow$ output processed rice<br>• Chicken coop egg gathering<br>• Barn Keeper quest: feed & brush cattle $\rightarrow$ rewarded with Fresh Beef | • Falling leaf / wind breeze environmental particles<br>• Crop growth animation & soil dust puffs<br>• Machine spinning/grinding visual effect for rice station<br>• Chicken clucking, cattle mooing & sickle swish audio FX |
| **Scene 4: Kitchen Preparation & Feast (The Culmination)** | Member 4 | **The Homecoming Feast:** Shōtei returns to her restaurant kitchen to cook 3 signature dishes and serve her visiting parents. | • **Foundation:** Boil rice in traditional Kama pot $\rightarrow$ transfer to Hangiri tub $\rightarrow$ fan cooling minigame<br>• **Dish 1 (Nigiri Sushi):** Cutting board sashimi slicing $\rightarrow$ hand-moulding over rice<br>• **Dish 2 (Gyudon):** Sizzle beef in pan $\rightarrow$ crack egg $\rightarrow$ bowl plating<br>• **Dish 3 (Fried Rice):** Wok toss egg, vegetables & rice<br>• Serve completed dishes to parents | • Cutting board knife slash trails & fluid splatter particles<br>• Realistic steam rising from Kama pot & Hangiri tub<br>• Hot pan sizzling smoke & simmering heat distortion<br>• Sizzling, chopping, fan whoosh audio & victory dining fanfare |

---

## 3. Project Directory Structure

To eliminate Git merge conflicts and enforce shared mechanics across all 4 scenes, the project is organized into modular packages:

```text
Shotei-Sushiya/ 
├── main.py                     # Application entry point (initializes window & TitleScene)
├── .gitignore                  # Excludes .venv/, generated_assets/, __pycache__/
│
├── core/                       # SHARED REUSABLE ENGINE FOUNDATION
│   ├── constants.py            # Window dimensions, tile scales, color palettes, paths
│   ├── render.py               # Canvas camera scaling (1920x1080 -> 1280x720) & mouse unproject
│   ├── audio.py                # Background music & sound effect managers
│   ├── voice.py                # Animalese speech synthesizer (NumPy PCM resampler & WAV cache)
│   ├── controls.py             # PlayerControls (WASD movement, Space hop, Q rod, E hold-interact)
│   ├── player.py               # DirectionalCharacter (8-way animation, physics, shadow, sheet pipeline)
│   ├── npc.py                  # Pure generic NPC entity base class (feet, footprint, range, shadow)
│   ├── state.py                # GameState (@dataclass: full inventory, quest flags, day tracker)
│   ├── art.py                  # Digital Image Processing: collision masks, island backdrops
│   ├── colliders.py            # Object-type registry + JSON-backed static obstacle layer
│   ├── overlays.py             # Foreground overlay art (full-map & cropped sprite modes)
│   ├── animation.py            # Frame clips & per-action animation sets (time-based)
│   └── animals.py              # Wandering livestock state machine (hens, rooster)
│
├── ui/                         # SHARED REUSABLE UI COMPONENTS
│   ├── menu.py                 # Button column widget (Main menu, Back, in-game PauseOverlay)
│   ├── dialogue_box.py         # Typewriter dialogue box with choices, nameplate & HoldPrompt
│   ├── collider_editor.py      # In-game mouse editor for collision rectangles (F4)
│   └── showcase.py             # Wood frames, brass corners, and developer banner cards
│
├── scenes/                     # GAME SCENES & TESTING SANDBOX
│   ├── main_menu.py            # Complete start menu: Title ("Shōtei Sushiya"), Settings (Audio & Display), Guide
│   ├── character_select.py     # Protagonist picker: Female (Shōtei) / Male (Iketei)
│   ├── about.py                # About tabs: game introduction and four-developer hover showcase
│   ├── playground.py           # Reusable movement & interaction sandbox testbed
│   ├── scene1_restaurant.py    # [Member 1] Intro restaurant, boat delivery, letter & parcel
│   ├── scene1_story.py         # [Member 1] Dialogue/document beat definitions for the opening
│   ├── scene1_art.py           # [Member 1] Postman/boat sheet slicing and lazy texture cache
│   ├── scene2_fish_island.py   # [Member 2] Momoshima island, fishing & netting, Captain Hook
│   ├── farm_island.py          # [Member 3] Farm island, rice station, coop & cattle quest
│   ├── farm_colliders.py       # [Member 3] Scene 3's hand-authored collision footprints (data only)
│   └── scene4_kitchen.py       # [Member 4] Kitchen prep, Kama/Hangiri rice, 3-dish cooking & feast
│
├── tools/                      # DEVELOPER ART & BUILD PIPELINE UTILITIES
│   ├── slice_fisherman_sheet.py # Offline sprite cutting & index generator tool
│   ├── slice_settings_sheet.py  # Slicing pipeline for Settings UI into generated_assets/ui
│   ├── check_scene1_cleanup.py  # Before/after mask, story, and saved-data verification
│   └── check_about.py           # Verification harness & visual previews for About screen
│
├── assets/                     # MEDIA ASSETS
│   ├── data/                   # Hand-authored level data (collision rectangles, as JSON)
│   ├── audio/                  # BGM tracks, sound effects, animalese voice library
│   ├── characters/             # Shōtei, Postman, Captain Hook, Barn Keeper, Parents, Cattle/Chickens, team/ developer portraits
│   ├── backgrounds/            # Restaurant, Momoshima Coast, Farm & Barn, Kitchen Counter, scene1
│   ├── items/                  # Ingredients (Fish, Mythical Fish, Rice, Egg, Veg, Beef), Dishes, Tools
│   └── fonts/                  # Display faces bundled with the game (e.g. PixelifySans, SIL OFL)
│
├── generated_assets/           # RUNTIME PROCEDURAL & SLICED CACHE (.gitignore)
│   ├── scaled/                 # Character animation cutouts (DirectionalCharacter)
│   ├── voice/                  # Synthesized animalese WAV files
│   ├── ui/                     # Sliced Settings UI sprites (Board, bamboo sliders, coin/shell knobs, lantern)
│   └── about-preview/          # Test render snapshots from check_about.py
│
└── docs/                       # COURSEWORK DOCUMENTATION
    ├── proposal.md             # Phase 1 Proposal
    ├── srs.md                  # Software Requirements Specification
    ├── analysis_and_breakdown.md
    └── project_structure.md    # Architecture and design specification
```

---

## 4. Shared Systems & Component Specifications

### Shared speaking dialogue presentation

`ui/dialogue_box.py` uses a centered 1440-pixel-wide parchment panel raised
115 pixels above the canvas bottom, with a layered timber frame, brass accents,
and a separate speaker nameplate. Body text is 24-point with 44-pixel line
spacing. Complete messages are word-wrapped once using actual font metrics;
cached `arcade.Text` objects reveal each line at fixed positions to prevent
overlap or changing word positions during typewriter playback. Panel height
expands for additional lines. Choice labels have larger text and measured
widths, and their mouse hit areas follow the displayed rows.

### Scene 1 perimeter and manual obstacles

Scene 1 keeps view lifecycle, input, story progression, boat/postman movement,
and effect orchestration in `scenes/scene1_restaurant.py`. Its narrative content
is defined in `scenes/scene1_story.py`; delivery sprite-sheet slicing is in
`scenes/scene1_art.py`. These helpers remain scene-specific, while shared engine
mechanics remain in `core/` and reusable UI remains in `ui/`.

`Backdrop._outline_mask()` handles polygon rasterization separately from the
colour-derived movement branch. Old restaurant cliff/pond rectangle tuning has
been removed; farm and fishing masks retain their existing configuration.
`tools/check_scene1_cleanup.py --baseline` captures collision-array hashes,
saved obstacle/outline file hashes, and both character story variants before a
refactor; running it without the flag compares them and exercises rendering and
delivery cancellation/resumption. Its snapshot is kept in `generated_assets/`.

`RestaurantBackdrop` uses `assets/data/scene1_outline.json` as its explicit
outer walkable perimeter and named `blocked_regions` polygons for cliff
faces, ponds, the stream, both waterfalls, and water below the dock. The
outline includes the island shore, beach, and dock; offshore rocks are excluded.
The bridge and both stair routes remain open. Points use image coordinates (y down) at
the JSON reference size and follow the same cover/center-crop transform as
the backdrop. The shared `Backdrop.LAND_OUTLINE` option rasterizes this
polygon instead of using colour-derived water/cliff masks for movement.
Colour detection remains available for water effects; other scenes retain
their existing movement masks.

Press **F1** in Scene 1 to see the blocked exterior. Use **F4** to add smaller
obstacles (buildings, trees, rocks, and props) in
`assets/data/scene1_obstacles.json`. Existing editor rectangles are preserved
and retain their current blocked/walkable override behavior.

### 4.1. Global Constants & Path Resolution (`core/constants.py`)
All global settings and system-independent file paths are defined here:
```python
from pathlib import Path

# =============================================
# 1. FILE & DIRECTORY PATHS
# =============================================
ROOT_DIR = Path(__file__).resolve().parent.parent

# Auto-detect 'assets' or legacy 'asset' directory
_possible_assets = ROOT_DIR / "assets"
ASSETS_DIR = _possible_assets if _possible_assets.exists() else (ROOT_DIR / "asset")

AUDIO_DIR = ASSETS_DIR / "audio"
CHARACTERS_DIR = ASSETS_DIR / "characters"
BACKGROUNDS_DIR = ASSETS_DIR / "backgrounds"
ITEMS_DIR = ASSETS_DIR / "items"
FONTS_DIR = ASSETS_DIR / "fonts"

# =============================================
# 2. WINDOW & DISPLAY SETTINGS
# =============================================
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080  # Fixed virtual canvas (art, masks & coordinate space)
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720   # Fixed window size (resizable=False, just like scene2)
SCREEN_TITLE = "Shōtei Sushiya"
FPS = 60
TEX_SCALE = 6

# =============================================
# 3. COLOR PALETTE TOKENS (RGB Tuples)
# =============================================
WOOD_DARK = (58, 38, 24)
INK_COLOR = (24, 20, 16)
PARCHMENT_BG = (250, 246, 232)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
```

### 4.2. Shared Game State (`core/state.py`)
A single `@dataclass` instance is passed through all scenes, carrying complete inventory, story flags, and cooking stages:
```python
from dataclasses import dataclass, field

@dataclass
class Inventory:
    # Scene 2 (Momoshima Fishing Island)
    sushi_fish: int = 0         # Standard catch for the sushi counter
    mythical_fish: int = 0      # Rare rainbow fish traded to Captain Hook
    boat_ticket: bool = False   # Ticket received from Captain Hook
    
    # Scene 3 (Farming Island)
    paddy_rice: int = 0         # Raw harvested paddy
    processed_rice: int = 0     # Processed rice from the station
    vegetables: int = 0         # Harvested farm vegetables
    eggs: int = 0               # Collected from the chicken coop
    beef: int = 0               # Reward from the barn keeper
    
    # Scene 4 (Culinary Preparations & Completed Dishes)
    hangiri_cooled_rice: bool = False
    sashimi_slices: int = 0
    dish_nigiri_sushi: int = 0
    dish_gyudon: int = 0
    dish_fried_rice: int = 0

@dataclass
class GameState:
    character: str = "female"       # 'female' (Shōtei) or 'male'
    day: int = 1
    
    # Scene 1 Story Progression
    has_letter: bool = False        # Received family letter
    has_map: bool = False           # Received archipelago map
    has_menu: bool = False          # Received recipe checklist
    
    # Scene 2 & 3 Island Progression
    captain_unlocked: bool = False  # Traded ticket with Captain Hook
    cattle_cared: bool = False      # Fed and brushed cattle for Barn Keeper
    
    # Full Inventory
    inventory: Inventory = field(default_factory=Inventory)
    
    # Audio Settings
    music_volume: float = 0.7
    sfx_volume: float = 0.8
```

### 4.2a. Frame Animation (`core/animation.py`) & Livestock (`core/animals.py`)
* `Clip`: a run of frames at a fixed seconds-per-frame, advanced by **elapsed time** (not frame count) so playback speed is independent of frame rate. Loops, or plays once and reports `finished`.
* `ActionSet`: the clips one animal kind has, loaded from `<root>/<action>/<action>_<facing>_<n>.png`. An action drawn facing one way only is **mirrored** for the other; mirroring flips the whole frame canvas, which is why the slicer centres each frame's feet. Textures are cached per file and shared across every animal of a kind.
* `WanderingAnimal`: state machine `IDLE → WALK → STOP → PECK/CROW → IDLE`, with every duration drawn from a range so a flock never synchronises. Stationary throughout `PECK`/`CROW`. Carries a footprint (`blocks`, `footprint_at`) so a scene can make it solid, and a contact shadow with **no vertical bob** so it sits flat on the ground. Subclasses `Hen` (pecks) and `Rooster` (crows).
  * Behaviour state and animation clip are **separate**: `STOP` is a beat of behaviour with no artwork of its own and plays the idle clip.
* Frames live in `assets/items/chicken/{white,rooster}/{idle,walk,peck|crow}/`, as `<action>_<facing>_<n>.png`. They were cut from a source animation sheet offline and are committed as art; each frame of an animal shares one canvas with its **feet centred**, which is what keeps a walk cycle from sliding and lets a mirrored pose line up exactly.

### 4.2b. The Tilled Plot (`core/farming.py`)
* `PlotTile`: one bed's state - `EMPTY → GROWING → READY`, plus its own growth timer (`STAGE_SECONDS` per stage, mirroring `core/animals.py`'s `Hen.egg_cooldown`), a 1-4 `stage`, and its own `watered` flag. `plant(crop)` takes a key from `CROPS` (a list of `CropInfo(key, label, inventory_field)`, not an enum, since the crop picker `DialogueBox` wants label strings directly and a harvest needs to know which `Inventory` field to add to) and starts the bed dry. `water()` wets it - only the seed stage (stage 1) ever needs this, since `watered` is never cleared again until `harvest()`, so one watering carries a tile all the way to `READY`. `update(dt)` only counts the stage timer while `watered` is True; a planted, never-watered tile simply waits at stage 1 indefinitely. `harvest()` returns the tile's `CropInfo`, resets the bed to `EMPTY` **and dry** - taken **before** the reset, the same take-then-celebrate order `FarmIslandScene._collect_egg` uses for eggs.
* Four growth stages, from two art sources. Stage 1 is `assets/items/plant/seed.png` - a real, hand-drawn seed icon, shared by every crop since a seed does not look different per crop before it has sprouted. Stages 2-4 are sliced from `assets/items/plant/plant_stage.png` (a 4-crop x 3-column sheet) by `tools/slice_plant_stages.py` into `assets/items/plant/stages/`: one shared `plant_stage1.png` for stage 2 (the sheet's own sprout column, also nearly identical per crop), then each crop's own `<crop>_stage2.png`/`<crop>_stage3.png` for stages 3 and 4 (`READY` is stage 4). `PlotTile.texture()` returns the right one for the tile's current state. The finished, harvested icon per crop (`assets/items/plant/<crop>.png`) is separate art, already drawn - `harvested_texture()` loads it for the collection banner.
* Four crops (`onion`, `paddy`, `corn`, `carrot`) but only two `Inventory` fields (`vegetables`, `paddy_rice`) - the schema was never grown for one counter per vegetable, so each `CropInfo.inventory_field` says which bucket a harvest adds to: paddy → `paddy_rice`, the other three → `vegetables`. The crop picker still offers all four by name.
* Scene 3's plot bed is drawn in with the F4 collider editor as its own solid obstacle (`assets/data/farm_obstacles.json`, id `tree-06`) rather than a hand-measured `Footprint` - `scenes/farm_colliders.PLOT_BODY` reads that same rectangle back out so retuning it in game and reading it here can never disagree. `PLOT_TILES` splits `PLOT_BODY` into a 2x2 grid for the tending-mode cursor. Because the bed has open grass on every side rather than one paved approach like the barn door, the `Hold E` prompt is offered by proximity - `plot_in_range()` measures the player's feet against `PLOT_BODY`'s nearest edge, the same shape `core/animals.py`'s `Hen.in_range` uses for a point - so tending works from any side of the bed, not just one fixed strip.
* **Tending mode** (`FarmIslandScene`): holding `E` at the plot freezes the player and hands the movement keys to a cursor moving between the four tiles instead of walking him - there is nowhere to walk to, the cursor does the moving. `E` on the highlighted tile opens that tile's own action menu as a `DialogueBox`: `Plant`/`Cancel` when empty, `Water`/`Cancel` while at the unwatered seed stage, `Cancel` only while growing and already watered, `Harvest`/`Cancel` once `READY`. Choosing `Plant` opens a second menu to pick a crop from `CROPS`; `Water` wets the seed and starts the whole run to `READY`; `Harvest` adds to the inventory and shows the collection banner immediately. `ESCAPE` backs out one layer at a time - out of a menu back to the cursor, out of the cursor back to walking - mirroring how a conversation and the collider editor already give the keyboard back in layers rather than all at once. Tiles keep ticking (or waiting, if never watered) whether tending mode is open or not, checked once per frame from `on_update` either way. A watered tile gets a small dark, damp circle (`FarmIslandScene.WATERED_SOIL_TINT`/`WATERED_SOIL_RADIUS`) drawn over its own soil, round rather than covering the whole tile, until `harvest()` dries it back out.
* **The rice mill's grind station** (`FarmIslandScene._use_rice_mill`): holding `E` at `scenes/farm_colliders.RICE_MILL_ZONE` - a fixed paved forecourt in front of the mill, the same one-sided shape as `BARN_DOOR_ZONE` rather than the plot's any-side proximity check - turns one `state.inventory.paddy_rice` into one `state.inventory.processed_rice` right away. Unlike the harvest/egg banners, which celebrate something that already happened, the mill's "Rice Collected!" banner (`core/farming.rice_texture()`) is held back until its own "machine running" animation finishes: the mill's overlay sprite jitters a few pixels for `MILL_RUN_DURATION` seconds (`_update_mill_vibrate`) while a handful of tan dust puffs rise and fade off the grinding cluster (`_spawn_mill_dust`/`_update_mill_dust`/`_draw_mill_dust`, the same list-of-dicts-with-a-`born`-timestamp shape the watering splash already uses), the grinding SFX is cut short to that same length via `SoundEffect.play`'s `stop_after`, and only once `self.elapsed` reaches `_milling_until` does `_mill_pending_popup` in `on_update` fire the banner - so the SFX, the shake/dust and the banner all read as one beat rather than three independent ones. Holding `E` with no paddy on hand gets a one-line flavour message instead (the same `_say()` chatbox convention the rooster/cooldown-hen lines use) and changes nothing - no SFX, no effect, no inventory change.

### 4.3a. Static Obstacles & Object Types (`core/colliders.py`)
The long tail of small collision shapes — tree trunks, fence sections, crates — as editable data rather than code, since a map has dozens of them:
* **Object-type registry** (`OBJECT_TYPES`): each kind declares what it *does*, so scenes never branch on `kind == "tree"`.
  * `tree` — trunk collision + optional overlay (canopy drawn over the player)
  * `fence` — collision only (a rail is too thin to hide anyone behind)
  * `building` — ground-level collision + optional overlay
  * `prop` — collision only (crates, rocks)
  * An unknown kind still collides but gets no overlay: losing collision is worse than losing art.
* `Collider`: one solid rectangle (canvas pixels, y **downwards**, matching `Backdrop.OBSTACLES`), plus a stable unique `obj_id`, an `overlay` reference, and `overlay_mode`. `contains()` for collision, `lrbt` for drawing, `ground_y` / `behind()` for depth sorting off the player's **feet**.
* `ColliderLayer`: `load()` / `save()` JSON, `blocks(x, y)` (registry-driven) for the `can_stand` contract, `pick()` / `add()` / `replace()` for editing, `by_id()`, and `with_overlays()` returning overlay-bearing objects back-to-front. Unique ids are assigned and de-duplicated on load, because overlay art is attached to an **id**, not to a kind — two objects sharing an id would share a canopy.
* Data lives in `assets/data/`, e.g. `farm_obstacles.json` for Scene 3. Overlay references are stored as bare file names relative to `assets/items/overlays/`.
* Edited in game via `ui/collider_editor.py` (`ColliderEditor`, F4) — draw, move, resize, retype (`T`/`F`/`B`/`P`), cycle overlay art (`O`), delete, undo and save with the mouse.

### 4.3b. Foreground Overlays (`core/overlays.py`)
`OverlayLibrary` turns an object's `overlay` reference into a `SpriteList`, caching textures per file. Two layouts:
* `full_map` — a transparent copy of the whole 1672×941 map with one object at its own position; sized to the canvas it aligns by construction.
* `sprite` — a cropped sprite carrying its own `overlay_x` / `overlay_y` (y downwards) and `overlay_scale`.

A scene registers one depth layer per overlay-bearing object, each sorting against **its own** ground line, so a canopy hides the player only when he is behind that particular tree.

Collision sources are kept separate and all must agree: the painted mask and `OBSTACLES` in `core/art.py`, a scene's own building `Footprint`s, and this layer.

### 4.3. Digital Image Processing Engine (`core/art.py`)
Extracts the assignment's digital image processing techniques so all scenes can reuse them:
* `key_checkerboard(path, native)`: Replaces baked checkerboard pixels with genuine transparent alpha.
* `build_texture(name, grid, palette, scale)`: Creates pixel art textures with Pillow when art files are missing.
* `Backdrop`: Analyzes a painted top-down map to generate collision and water masks. One shared mechanism per map — cover-crop onto the 1920x1080 canvas, flood-fill the border-connected water (so landlocked ponds never count as open sea), grow the cliff face out of that water (below), subtract the map's own `OBSTACLES` rectangles, then grow the walkable area out from `START`.
* **Cliff stage** (`_cliff_mask`, opt-in via `CLIFF_REACH`): on a map whose shore is rock rather than sand, the water mask stops at the waterline and leaves the cliff face standable. This grows outward *from the detected sea* into rock-coloured pixels (`_rock_like`: low chroma, mid value), one ring at a time, bounded by `CLIFF_REACH`. Because it is seeded at the sea and advances only through rock, inland boulders, stone paths and grey roofs are never reached however rocky they look. `CLIFF_SEED_GAP` lets the seed step across a beach to find the cliff's foot; `CLIFF_KEEP` rectangles carve stairs back out, since a step cut into a cliff is the same colour as the cliff. `_water_mask()` and its border flood are untouched by this stage. Exposes `is_land(x, y)` / `is_sea(x, y)` (the `can_stand` contract scenes hand to `DirectionalCharacter.walk()`), `nearest_land` / `nearest_sea` for safe spawns, animated surf via `draw(elapsed)`, and `blocked_overlay()` for checking collision against the art in game.
* Per-map subclasses, each supplying one picture plus its own obstacle rectangles:
  * `IslandBackdrop` — Scene 2's fishing island (`get_island_backdrop()`)
  * `FarmBackdrop` — Scene 3's farming island (`get_farm_backdrop()`)

### 4.4. Universal Player Controls (`core/controls.py`)
Standardizes 8-way movement and input buffering across all top-down exploration scenes:
* <kbd>W</kbd>, <kbd>A</kbd>, <kbd>S</kbd>, <kbd>D</kbd>: 8-directional movement with vector normalization.
* <kbd>Space</kbd>: Hop / Jump obstacle.
* <kbd>E</kbd> or <kbd>Enter</kbd>: Interact with NPCs, items, or doors.
* <kbd>Q</kbd>: Action toggle (Equip / Unequip tool: Rod, Sickle, or Hand Fan).
* <kbd>Tab</kbd> / <kbd>I</kbd>: Toggle on-screen Ingredient Checklist HUD.

### 4.5. Character Dialogue with Animalese Voice (`ui/voice.py` & `ui/dialogue_box.py`)
Provides animated typewriter text combined with procedural speech blips:
* Each character has a distinct vocal pitch:
  * **Shōtei (Protagonist):** Bright, high pitch (`1.25`)
  * **Postman:** Friendly, medium pitch (`1.05`)
  * **Captain Hook:** Deep, grizzled pitch (`0.70`)
  * **Barn Keeper:** Warm, earthy pitch (`0.90`)
  * **Parents:** Gentle, mature pitch (`0.95` – `1.15`)

### 4.6. Base Scene Architecture (`scenes/base_scene.py`)
Every interactive scene inherits from `BaseScene` (an extension of `arcade.View`), ensuring consistent lifecycle hooks and transition support:
```python
import arcade

class BaseScene(arcade.View):
    def __init__(self, state):
        super().__init__()
        self.state = state
        self.elapsed = 0.0

    def transition_to(self, next_scene_class):
        """Executes an Iris wipe transition to the next stage."""
        self.window.show_view(next_scene_class(self.state))
```

### 4.7. About Showcase & Developer Cards (`scenes/about.py` & `ui/showcase.py`)

The title menu includes an **About** button. `scenes/about.py` extends the shared
`FrontScene`, preserving its GameState, music, and 1920x1080 canvas. It opens on
Meet the Team; The Game tab introduces the planned four-stage adventure.
Developer cards support mouse hover and A/D or arrow selection, smooth scaling
and pose crossfades; Tab switches pages and Escape/Back returns to the title.
Slanted hit areas stay fixed while card artwork animates. Characters are aligned
by their feet so expressive gestures do not shift their bodies sideways.
`ui/showcase.py` draws the wooden frames, parchment, brass corners and angled
banners, reusing texture regions from the Settings board. The supplied restaurant
illustration is stored in `assets/backgrounds/scene1.png` and shown on
The Game tab.

Permanent reference sheets live in `assets/characters/team/*-clean.png`.
Transparent `<name>-poses.png` atlases contain two equal cells: idle on the left,
expressive hover on the right (names: edwin, joanne, hongyi, jack). They are sliced
and alpha-bounds-trimmed in memory. Optional `<name>-idle.png` / `<name>-hover.png`
files override the atlas cells; the original references remain as a fallback.
Generation prompts are documented in `assets/characters/team/README.md`.
Developer roles and individual biographies are pending; the screen displays
names and a shared team introduction.
`tools/check_about.py` exercises navigation, stable hover state, transparency,
keyboard wrap, fullscreen and Back, and renders all four selected cards plus
idle and game previews into `generated_assets/about-preview/` for visual checks.

---

## 5. Coursework Assessment Criteria Alignment

| Rubric Component | Max Marks | Targeted Implementation in this Architecture |
| :--- | :---: | :--- |
| **CLO3: Solution (Environment, Mechanics & Scene Integration)** | 20 | • 4 distinct interactive stages with logical narrative continuity.<br>• Clean scene switching passing `GameState`.<br>• Collision masking, obstacle physics, and custom minigames (Netting, Rice station, Cooking). |
| **CLO3: Solution (Audio & Visual Special Effects)** | 20 | • Custom particle systems (splashes, dust, steam, leaves, knife splatter).<br>• Rainbow shimmer shader for Mythical Fish, morning sunbeams, heat distortion.<br>• Dynamic audio, sound effects, and Animalese speech engine for all 5 NPC types. |
| **CLO2: Technical Report & Workflow** | 20 | • Phase 1: Clear workload matrix, storyboards, asset catalog.<br>• Phase 2: Detailed 3-4 page individual reports explaining each member's scene implementation and special effects. |

---

## 6. Git Workflow Guidelines for the Team

1. **Branch-Per-Member:** Each member works on their designated branch (`feat/scene1-intro`, `feat/scene2-fishing`, `feat/scene3-farm`, `feat/scene4-kitchen`).
2. **Never Commit Media via Default Git:** Keep large raw video/heavy binary files out of the main repository, or configure Git LFS properly.
3. **Keep `.venv/` and `generated_assets/` ignored:** Never push local virtual environments or runtime generated caches.
4. **Merge to `main` via PR / Review:** Before merging scene branches into `main`, test scene transitions using the shared `GameState`.

### Scene 1 delivery artwork

The active boat sheet is the original `assets/characters/postman/postman-boat-sheet.png`. Scene 1 renders the combined boat and sailor at 75% scale, including empty-boat frames, and scales its hull and onboard jump anchors accordingly.

`assets/characters/postman/postman-sheet.png` and `postman-boat-sheet.png` are permanent transparent source sheets. `scenes/scene1_art.py` slices and aligns them in memory with nearest-neighbour scaling. Scene 1 uses shared `core.animation.Clip` playback for rowing, standing up, and sitting down; separate jump frames follow an arc between boat and dock. The combined boat is shown only when the postman is aboard; the empty boat accompanies his dock interaction. Departure mirrors the rowing frames.

Scene 1 also slices `assets/effects/boat-water-sheet.png` into six-frame bow, wake and docking clips in `scene1_art.py`. The scene draws sailing effects below the hull, mirrors them on departure, and plays the docking splash once. Shared `Clip` timing stops naturally with pause/editor/dialogue updates.

Scene 1 waterfall overlays use `assets/effects/waterfall-sheet.png`. `scene1_art.py` extracts bright aqua/white highlights from the generated coloured matte and slices four six-frame clips with consistent bounds: small/tall flow and small/large foam. `scene1_restaurant.py` positions them over both painted waterfalls and advances shared `Clip` playback with environment effects. Existing mist and saved collision data are preserved.

Shared player movement plays `assets/audio/footstep_grass.mp3` through `core/audio.py` on successful grounded steps at the walking stride cadence. Blocked movement, idle and jumping do not trigger footsteps. Short playback segments avoid a continuing walking loop during menus or dialogue and follow the Sound settings volume.

`core/audio.py` provides reusable `LoopingSoundEffect` activity playback with explicit start/stop ownership. Scene 1 loops `assets/audio/boat_sail.mp3` during boat arrival/departure only, follows Sound volume, and stops on docking, pause, editor, presentations or leaving the scene.
