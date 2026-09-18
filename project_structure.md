# AuraTable: Shōtei Sushiya — Project Structure & Architecture Guide

## 1. Project Overview & Objectives

* **Coursework:** CT029-3-2 Imaging and Special Effects Group Assignment (Level 2, APU 2026)
* **Weightage:** 60% of total module grade
* **Framework / Engine:** Python Arcade (Graphics & Engine) + Pillow (Image Processing)
* **Team Structure:** 4 members (Each member is strictly responsible for 1 distinct interactive scene)
* **Theme:** Interactive Digital Dining Experience (*AuraTable*)

### Narrative Premise
**Shōtei**, the dedicated owner of a small, cozy restaurant named **"Shōtei Sushiya"** located on a tranquil island, receives a letter from her family announcing an upcoming visit. Accompanying the letter is a parcel containing an island map and an essential ingredient list. To welcome them home, Shōtei embarks on a four-stage journey across the archipelago to gather fresh ingredients and prepare an authentic home-cooked sushi feast.

---

## 2. Scene Allocation & Workload Matrix

To satisfy the individual contribution criteria (CLO2 & CLO3), the game is divided into four distinct interactive stages:

| Scene | Member | Story Beat | Core Gameplay Mechanics | Special Effects (Visual & Audio) |
| :--- | :--- | :--- | :--- | :--- |
| **Scene 1: Home Restaurant** | Member 1 | Prologue: Receive letter, inspect pantry, obtain Map & Ingredient Checklist. | Exploration of sushi restaurant, object interaction, dialogue triggers. | • Cozy indoor ambient lighting & window glow<br>• Letter opening & UI popup animations<br>• Typewriter dialogue audio with character voice blips |
| **Scene 2: Fish Island** | Member 2 | Coastline: Catch fresh seafood and negotiate with the Dock Captain. | Top-down exploration, rod casting physics, timing-based fish catch encounter. | • Animated ocean wave crests & foam<br>• Water splashes, bite ripples, sand dust particles<br>• Flat JPEG checkerboard alpha-keying & collision masks |
| **Scene 3: Farm Island** | Member 3 | Agriculture: Harvest sushi rice and collect fresh farm eggs. | Sickle rice harvesting, chicken coop interaction, egg collection. | • Falling leaf / wind breeze particles<br>• Rustling crop movement & grass dust<br>• Chicken clucking, rustle audio & environmental ambient sound |
| **Scene 4: Kitchen & Feast** | Member 4 | Culmination: Prepare rice, slice fish, cook tamago, and serve the family. | Interactive culinary minigames: cutting board slicing, rice steaming, sushi plating. | • Dynamic knife slice trail & splatter particles<br>• Rising steam & simmering heat shader/effects<br>• Sizzling/chopping sound effects & victory fanfare |

---

## 3. Project Directory Structure

To eliminate Git merge conflicts and enforce shared mechanics across all 4 scenes, the project is organized into modular packages:

```text
Shotei-Sushiya/
├── main.py                     # Application entry point (initializes window & TitleScene)
├── run.py                      # Original Scene 2 prototype (preserved intact as reference)
├── player_controls.py          # Standalone input reference
├── requirements.txt            # Pinned dependencies (arcade==3.3.3, pillow==11.3.0, etc.)
├── .gitignore                  # Excludes .venv/, generated_assets/, __pycache__/
├── project_structure.md        # Architecture and design specification
│
├── core/                       # SHARED MECHANICS & FOUNDATION
│   ├── __init__.py
│   ├── constants.py            # Window dimensions, tile scales, color palettes, paths
│   ├── controls.py             # PlayerControls (WASD movement, Space hop, action keys)
│   ├── player.py               # Player sprite class & 8-direction walk/idle/action animations
│   ├── state.py                # GameState (Inventory: fish/rice/egg, quest flags, day tracker)
│   └── art.py                  # Digital Image Processing: checkerboard keying, collision masks, fallbacks
│
├── ui/                         # SHARED UI & DIALOGUE COMPONENTS
│   ├── __init__.py
│   ├── dialogue_box.py         # Typewriter text box with character avatar & choices
│   ├── voice.py                # Animalese speech synthesizer (pitch-adjusted voice audio)
│   └── hud.py                  # On-screen quest tracker (Ingredient Checklist & Map overlay)
│
├── effects/                    # SHARED AUDIO & VISUAL SPECIAL EFFECTS
│   ├── __init__.py
│   ├── particles.py            # Particle emitters (water splash, dust puffs, steam, leaves)
│   ├── transitions.py          # Screen transitions (Iris circle wipes, fades in/out)
│   └── audio.py                # Background music & sound effect managers
│
├── scenes/                     # INDIVIDUAL SCENES (1 dedicated file per team member)
│   ├── __init__.py
│   ├── base_scene.py           # Shared base view (manages transitions, HUD, pause)
│   ├── title_scene.py          # Main start menu, character selection, settings, guide
│   ├── scene1_restaurant.py    # [Member 1] Intro restaurant, letter, map & checklist
│   ├── scene2_fish_island.py   # [Member 2] Fish island exploration, rod casting, Dock Captain
│   ├── scene3_farm_island.py   # [Member 3] Farm island, rice harvesting, chicken coop
│   └── scene4_kitchen.py       # [Member 4] Kitchen preparation, slicing minigame, plating feast
│
├── tools/                      # DEVELOPER ART & BUILD PIPELINE UTILITIES
│   └── slice_fisherman_sheet.py # Offline sprite cutting & index generator tool
│
└── asset/                      # MEDIA ASSETS
    ├── audio/                  # BGM tracks, sound effects, animalese library
    ├── characters/             # Fisherman / Fisherwoman / Captain / Family sprites
    ├── backgrounds/            # Restaurant, Fish Island, Farm, Kitchen backgrounds
    └── items/                  # Ingredients (Fish, Rice, Egg, Soy Sauce, Sushi)
```

---

## 4. Shared Systems & Component Specifications

### 4.1. Global Constants (`core/constants.py`)
All global settings are defined here to ensure visual consistency:
```python
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 620
SCREEN_TITLE = "AuraTable: Shōtei Sushiya"
TEX_SCALE = 6

# Color palette tokens
WOOD_DARK = (58, 38, 24)
INK_COLOR = (24, 20, 16)
PARCHMENT_BG = (250, 246, 232)
```

### 4.2. Shared Game State (`core/state.py`)
A single `GameState` instance is passed through all scenes, carrying inventory and progression:
```python
class GameState:
    def __init__(self):
        self.character = "female"       # 'female' (Shōtei) or 'male'
        self.day = 1
        
        # Quest progression flags
        self.has_map = False            # Obtained in Scene 1
        self.has_checklist = False      # Obtained in Scene 1
        self.captain_unlocked = False   # Paid captain in Scene 2
        
        # Ingredient counts across islands
        self.inventory = {
            "fish": 0,                  # Target: 1+ (Scene 2)
            "rice": 0,                  # Target: 1+ (Scene 3)
            "egg": 0,                   # Target: 1+ (Scene 3)
        }
        
        # Volume settings
        self.music_volume = 0.7
        self.sfx_volume = 0.8
```

### 4.3. Digital Image Processing Engine (`core/art.py`)
Extracts the assignment's digital image processing techniques so all scenes can reuse them:
* `key_checkerboard(path)`: Replaces baked checkerboard pixels with genuine transparent alpha.
* `IslandBackdrop`: Analyzes background images to generate collision and water masks.
* `procedural_fallbacks`: Creates pixel art textures with Pillow when art files are missing.

### 4.4. Universal Player Controls (`core/controls.py`)
Standardizes 8-way movement and input buffering across all top-down exploration scenes:
* `W`, `A`, `S`, `D`: 8-directional movement with vector normalization.
* `Space`: Hop / Jump obstacle.
* `E` or `Enter`: Interact with NPCs, items, or doors.
* `Q`: Action toggle (e.g. Equip / Unequip tool like Rod or Sickle).
* `Tab` / `I`: Toggle on-screen Ingredient Checklist HUD.

### 4.5. Character Dialogue with Animalese Voice (`ui/voice.py` & `ui/dialogue_box.py`)
Provides animated typewriter text combined with procedural speech blips:
* Each character has a distinct vocal pitch:
  * **Shōtei (Protagonist):** Medium-high pitch (`1.20`)
  * **Dock Captain:** Deep / low pitch (`0.75`)
  * **Family Members:** Varying medium/warm pitches (`1.00` – `1.35`)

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

---

## 5. Coursework Assessment Criteria Alignment

| Rubric Component | Max Marks | Targeted Implementation in this Architecture |
| :--- | :---: | :--- |
| **CLO3: Solution (Environment, Mechanics & Scene Integration)** | 20 | • 4 distinct interactive stages with logical narrative continuity.<br>• Clean scene switching passing `GameState`.<br>• Collision masking, obstacle physics, and custom minigames. |
| **CLO3: Solution (Audio & Visual Special Effects)** | 20 | • Custom particle systems (splashes, dust, steam, leaves).<br>• Lighting effects, screen iris wipes, and fade transitions.<br>• Dynamic audio, sound effects, and Animalese speech engine. |
| **CLO2: Technical Report & Workflow** | 20 | • Phase 1: Clear workload matrix, storyboards, asset catalog.<br>• Phase 2: Detailed 3-4 page individual reports explaining each member's scene implementation and special effects. |

---

## 6. Git Workflow Guidelines for the Team

1. **Branch-Per-Member:** Each member works on their designated branch (`feat/scene1-intro`, `feat/scene2-fishing`, `feat/scene3-farm`, `feat/scene4-kitchen`).
2. **Never Commit Media via Default Git:** Keep large raw video/heavy binary files out of the main repository, or configure Git LFS properly.
3. **Keep `.venv/` and `generated_assets/` ignored:** Never push local virtual environments or runtime generated caches.
4. **Merge to `main` via PR / Review:** Before merging scene branches into `main`, test scene transitions using the shared `GameState`.
