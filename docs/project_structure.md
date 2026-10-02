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
│   └── art.py                  # Digital Image Processing: collision masks, island backdrops
│
├── ui/                         # SHARED REUSABLE UI COMPONENTS
│   ├── menu.py                 # Button column widget (Main menu, Back, in-game PauseOverlay)
│   ├── dialogue_box.py         # Typewriter dialogue box with choices, nameplate & HoldPrompt
│   └── showcase.py             # Wood frames, brass corners, and developer banner cards
│
├── scenes/                     # GAME SCENES & TESTING SANDBOX
│   ├── main_menu.py            # Complete start menu: Title ("Shōtei Sushiya"), Settings (Audio & Display), Guide
│   ├── character_select.py     # Protagonist picker: Female (Shōtei) / Male (Iketei)
│   ├── about.py                # About tabs: game introduction and four-developer hover showcase
│   ├── playground.py           # Reusable movement & interaction sandbox testbed
│   ├── scene1_restaurant.py    # [Member 1] Intro restaurant, boat delivery, letter & parcel
│   ├── scene2_fish_island.py   # [Member 2] Momoshima island, fishing & netting, Captain Hook
│   ├── scene3_farm_island.py   # [Member 3] Farm island, rice station, coop & cattle quest
│   └── scene4_kitchen.py       # [Member 4] Kitchen prep, Kama/Hangiri rice, 3-dish cooking & feast
│
├── tools/                      # DEVELOPER ART & BUILD PIPELINE UTILITIES
│   ├── slice_fisherman_sheet.py # Offline sprite cutting & index generator tool
│   ├── slice_settings_sheet.py  # Slicing pipeline for Settings UI into generated_assets/ui
│   └── check_about.py           # Verification harness & visual previews for About screen
│
├── assets/                     # MEDIA ASSETS
│   ├── audio/                  # BGM tracks, sound effects, animalese voice library
│   ├── characters/             # Shōtei, Postman, Captain Hook, Barn Keeper, Parents, team/ developer portraits
│   ├── backgrounds/            # Restaurant, Momoshima Coast, Farm & Barn, Kitchen Counter, about-restaurant
│   └── items/                  # Ingredients (Fish, Mythical Fish, Rice, Egg, Veg, Beef), Dishes, Tools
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

# =============================================
# 2. WINDOW & DISPLAY SETTINGS
# =============================================
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080  # Fixed virtual canvas (art, masks & coordinate space)
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720   # Fixed window size (resizable=False, just like scene2)
SCREEN_TITLE = "AuraTable: Shōtei Sushiya"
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

### 4.3. Digital Image Processing Engine (`core/art.py`)
Extracts the assignment's digital image processing techniques so all scenes can reuse them:
* `key_checkerboard(path)`: Replaces baked checkerboard pixels with genuine transparent alpha.
* `IslandBackdrop`: Analyzes background images to generate collision and water masks.
* `procedural_fallbacks`: Creates pixel art textures with Pillow when art files are missing.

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
illustration is stored in `assets/backgrounds/about-restaurant.png` and shown on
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
