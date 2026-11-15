# Phase 01 — Walkable kitchen

**Goal:** `KitchenScene` shows `kitchen.jpg`. The player walks on the floor only, drawn at 1.5× with correct depth against the furniture. A developer launcher and a graphical check tool exist.

**Depends on:** nothing (first phase).

> **As built (2026-11-13).** Two deliberate changes from the tasks below:
> 1. **Big furniture collision.** The counter, table and folding screen footprints are polygons in `kitchen_outline.json` → `blocked_regions`, not rectangles in `kitchen_obstacles.json`. Their footprints are diagonal. The obstacles file holds only the small props, which you can edit with F4.
> 2. **Depth pieces.** These are cut at load time by `game/locations/kitchen/depth.py` from outlines in `layout.py`, instead of PNGs from a `tools/cut_kitchen_overlays.py` attached to obstacle ids. Each piece sorts against a front *line*, because the shared one-ground-line test (`Collider.behind`) puts the player behind the counter while he stands at the cutting board.
>
> `geometry.py` holds the pure maths. `tests/test_kitchen_layout.py` checks the floor, reachability and depth without a window.
**Requirement IDs:** S4-F01 (launcher part), S4-F02, S4-F03, S4-F04, S4-F24 (pause), S4-F25 (variant art), S4-T01, S4-T02 (manifest skeleton), S4-T03, S4-T06, S4-D01 (partial).

## Read first

- `docs/kitchen/README.md` — agent ground rules
- `docs/kitchen/proposal.md` §4 (environment, camera and scale, coordinate estimates), §15.1–15.3
- `docs/gameplay_mechanics.md` — "Scene 1 perimeter and manual obstacles", "Static Obstacles & Object Types", "Foreground Overlays"
- Code:
  - `game/gameplay.py` (`GameplayScene`)
  - `game/locations/restaurant/scene.py` — `__init__`, `_foot_box` / `_standable` / `_can_stand`, editor wiring (F1/F4), `on_draw`
  - `game/locations/restaurant/backdrop.py` and `game/shared/world/backdrop.py` (`LAND_OUTLINE`, cover-crop, `is_land`, `nearest_land`, `blocked_overlay`)
  - `game/shared/world/collision.py` (`ColliderLayer`, kinds, `ground_y`, `behind`) and `game/shared/world/overlays.py` (`OverlayLibrary`, `full_map` vs `sprite`)
  - `game/locations/farm/scene.py` — how `object_overlays = overlay_art.layers_for(obstacles)` is built (around line 480) and drawn against the player's feet (around lines 1530–1550)
  - `game/locations/farm/barn.py` (an interior scene), `dev/run_farm.py`, `tools/check_gameplay.py` (window and preview pattern)
  - `game/shared/player/character.py` (`DirectionalCharacter`) and `game/shared/player/art.py` (`get_character_art`, `SHEET_UPSCALE = 2`)
- Data formats: `assets/data/scene1_outline.json` (outline: image pixels, y down, `reference_size`) and `assets/data/farm_obstacles.json` (colliders: canvas pixels, y down).

## Tasks

1. **Asset manifest skeleton** — `game/locations/kitchen/art.py`
   - `KITCHEN_IMAGES`: a dict from logical name to path. For now: `"kitchen"` → `assets/backgrounds/kitchen.jpg`. Later phases add entries.
   - `texture(name)`: a cached `arcade.Texture`. If the file is missing, return a procedural stand-in (a labelled checker or flat shape) and print one line.
   - `prop_texture(name, height)`: loads with Pillow, trims transparent margins (alpha bounding box), scales with `Image.NEAREST` to the target height, then caches. Several sources (e.g. `beef.png` 1536×1024) have huge empty margins.
   - Nothing loads at import time.
2. **Backdrop** — `game/locations/kitchen/backdrop.py`
   - `KitchenBackdrop(Backdrop)` with:
     - `PATH` = `kitchen.jpg`
     - `CACHE = "kitchen"`
     - `LAND_OUTLINE` = `assets/data/kitchen_outline.json`
     - `SURF_BANDS = 0` (no animated foam: the pond and sea are outside)
     - `START` = the inside entry point
   - `get_kitchen_backdrop()`, cached the way `get_restaurant_backdrop()` is.
3. **Walkable data**
   - `assets/data/kitchen_outline.json`:
     - the perimeter of the wooden floor and the entrance ramp/veranda
     - excludes walls, outside grass, the pond and the sea
     - uses `"reference_size": [2752, 1536]` (the native image) and the same keys as `scene1_outline.json`
   - `assets/data/kitchen_obstacles.json`:
     - colliders in canvas pixels, y down
     - `building` kind for big furniture that needs an overlay: cutting counter (diagonal — use several rectangles), dining table, stove row, rice platforms and kama bench
     - `prop` kind for jars, barrels, shelves and the folding screen
     - a stable `id` and a readable `label` for each
4. **Depth overlays** — `tools/cut_kitchen_overlays.py`
   - Cut the front faces of the counter, table, stove row and rice platforms from `kitchen.jpg` using polygons in image coordinates.
   - Save them as transparent PNGs `assets/items/overlays/kitchen_<name>_overlay.png`, in whichever `OverlayLibrary` layout fits best (read the `full_map` / `sprite` notes in `overlays.py`).
   - Attach each overlay to its obstacle `id` in `kitchen_obstacles.json`.
   - The script is deterministic and re-runnable.
5. **Map coordinates** — `game/locations/kitchen/layout.py`
   - Constants in canvas coordinates (y up):
     - entrance outside and inside spawns
     - each station's map anchor and stand spot (`kama`, `hangiri`, `counter`, `stove_gyudon`, `stove_fried`)
     - the pass, the table centre, the serve spot, the three dish spots
     - the two parent seats, the lanterns, the left shoji window rectangle
   - Start from proposal §4.3, then correct each value against the F1 preview. Every stand spot must be walkable.
6. **Character at 1.5×** — `game/locations/kitchen/character.py`
   - `KitchenCharacter(DirectionalCharacter)` with `SCALE = 1.5`. It must handle:
     - the sprite scale
     - foot anchors (`place_feet`, `feet`, the `can_stand` foot check)
     - shadow size
     - walk speed (about ×1.25, tuned so crossing the room feels right)
   - The scene draws its `SpriteList` with `pixelated=True`.
   - Do **not** edit the shared class.
7. **Scene** — `game/locations/kitchen/scene.py`: replace the placeholder with `KitchenScene(GameplayScene)`:
   - Lifecycle: `on_show_view` / `on_hide_view`.
   - Walking: WASD through `self.controls`. Space hop is allowed.
   - `_can_stand`: a foot box, as in the restaurant, combining `obstacles.opens` → `obstacles.blocks` → `backdrop.is_land`.
   - Depth: draw the player against the overlays using each collider's `behind(feet_y)`, like the farm.
   - **F1** toggles the mask overlay (`blocked_overlay()`) plus debug markers: station anchors (circle), stand spots (cross), the pass, the table, seats, lanterns and labels.
   - **F4** toggles `ColliderEditor(self.obstacles, default_kind=PROP)` with the same input routing as the restaurant; CTRL+S saves `kitchen_obstacles.json`.
   - Esc pause through the inherited `self.pause`. Everything freezes while paused.
   - Character art from `get_character_art(self.state.character)`.
8. **Launcher** — `dev/run_kitchen.py`
   - Run as `python -m dev.run_kitchen [--male] [--stage NAME] [--no-shaders]`.
   - Seeds a `GameState`:
     - `character` (female unless `--male`)
     - `has_letter`, `has_map`, `has_menu` = `True`
     - inventory `processed_rice=1`, `sushi_fish=3`, `beef=1`, `eggs=2`, `carrot=1`, `onion=1`, `corn=1`
   - `--stage` and `--no-shaders` are accepted now and print "available from Phase 03 / 05" until then.
   - Uses `GameWindow`, like `dev/run_farm.py`.
9. **Check tool** — `tools/check_kitchen.py`
   - Opens `GameWindow` and shows `KitchenScene` for both variants.
   - Asserts that every stand spot is standable.
   - Walks a scripted path by calling `on_update` with held keys, and asserts the player cannot pass through the table or counter.
   - Exercises pause and resume, as `check_pause` in `tools/check_gameplay.py` does.
   - Saves `generated_assets/kitchen-preview/01_walkable.png` and `01_mask.png` (F1 view).
   - Structure it so later phases can add their checks (e.g. a `--phase NN` filter and one function per phase).
10. **Docs**
    - `docs/project_structure.md`: Kitchen row "walkable kitchen, launcher and check tool"; new files in the layout tree; the launcher in "Running and verifying".
    - `docs/README.md`: the launcher command, plus a link to `docs/kitchen/README.md`.

## Out of scope

Stations, HUD, effects, parents and audio. Leave the scene silent, or quietly reuse no music at all.

## Acceptance checks

- [ ] `python -m unittest discover -s tests -v` passes (including `test_all_runtime_modules_import`).
- [ ] `python -m dev.run_kitchen` shows the kitchen filling the window. The player is about 130 px tall.
- [ ] The player can walk:
  - from the entrance to every station stand spot
  - to the pass
  - to the serve spot
- [ ] The player cannot walk:
  - through walls
  - onto the grass outside
  - into the pond
  - through furniture
- [ ] Walking behind the counter, table and stove row hides the player correctly. Walking in front does not.
- [ ] F1 shows the blocked area and the labelled markers; F4 edits and saves obstacles; Esc pauses and resumes.
- [ ] `python -m dev.run_kitchen --male` shows Iketei.
- [ ] `python tools/check_kitchen.py` writes `01_walkable.png` and `01_mask.png` and prints PASS lines.

## Human steps (you)

- Fine-tune the obstacles with F4 (CTRL+S), and check the F1 mask.
- If 1.5× feels too big or too small, change `KitchenCharacter.SCALE`.

## Report notes

Add "Phase 01" to `report_notes.md`. Cover:
- cover-crop of the background onto the virtual canvas
- the rasterised polygon walkable mask plus rectangle obstacles
- depth-sorted overlays cut from the painting (the ground-line test)
- nearest-neighbour scaling for pixel art
- why the player is drawn at 1.5×
