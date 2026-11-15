# Gameplay mechanics and artwork notes

Implementation details retained during the October 2026 source reorganization. See [project_structure.md](project_structure.md) for package ownership, launch commands, and current integration status.

### Game font and in-game UI style

Player-facing text uses **Fredoka** (`assets/fonts/Fredoka-Variable.ttf`, SIL Open Font License in `Fredoka-OFL.txt`), mostly in its bold weight. `game/shared/text.py` loads it lazily (`game_font()`), builds text in it (`label()`), draws outlined text for words placed straight on the artwork (`draw_outlined()`, cached per string), and draws location titles (`draw_location_title()`). Fredoka is a variable font; Arcade's Windows text engine draws its bold weight correctly, other platforms are untested. Developer overlays (F1/F3/F4/F6, collider editor) keep the default font on purpose. The kitchen (Scene 4) draws its panel and HUD text in the same font, through `draw_label()` in `game/locations/kitchen/panel.py`, and uses `game/screens/showcase.py` for its panel frames. The title, character select, Settings, Guide, pause and About screens all use the same style (below).

`game/shared/widgets/panel.py` holds the shared shapes: rounded panels (soft shadow, timber border, light rim, warm paper), capsules, and keyboard keycaps, all drawn as single polygons so translucent fills never double up. In-game elements built from them:
- **Hold E prompt** (`interaction.py`): an E keycap inside a ring that fills as the key is held, beside a paper capsule label.
- **Control hints** (`widgets/hints.py`): `draw_key_hints(FOOTER)` turns a scene's footer string ("WASD walk - Hold E to interact - ESCAPE pause") into keycap + word pairs on a dark strip; developer keys F1-F10 are hidden from the player but still work. Used by every scene and menu screen; the plain `draw_footer` is left only for the F4 collider editor.
- **Objective card** (restaurant): a rounded card with a coral "!" badge that slides in whenever the objective changes (real-time clock, so it also animates while a document is open).
- **Collection banner**: Fredoka with a thick outline.
- **Buttons** (`panel.draw_button`, used by `Menu` on the title screen, pause menu and Guide, and by Settings' Back): capsules that turn honey, lift and glow when picked, with a nudging coral pointer. Headings use `panel.draw_ribbon`, a banner with notched tails.
- **Title screen**: the "Shōtei Sushiya" logo is drawn as chunky 3D lettering (cream face, orange underside, thick dark outline) that floats gently, with twinkling sparkles and the subtitle on a ribbon.
- **Settings**: a rounded paper panel with a "Settings" ribbon (the painted board image is no longer used); the bamboo sliders, coin/shell knobs and lantern stay; the selected row gets a honey band, values sit in pills, and Display is a sliding Windowed/Fullscreen switch.
- **Guide**: a "Controls" page listing the controls as keycaps in up to five groups (Getting around, Conversations, Fishing, Your journal, Game). Opened from a scene's pause menu it lists only that scene's: each row names the key it needs, and shows only if the scene's hint bar (`FOOTER`) lists that key, so the fishing rod appears on the fishing island alone and Shift to run wherever there is walking. Opened from the title screen it lists everything. A scene with more rows than the panel holds has them drawn a little closer together.
- **About**: a rounded paper frame with a ribbon heading, a sliding pill switch for the two pages, and a capsule Back button. Developer cards keep their slanted shape and hover behaviour. Their artwork is pre-painted with Pillow in `game/screens/card_art.py` (cached once per run, about half a second): rounded corners, a border in a deep shade of the member's colour, a light-to-rich gradient, a soft spotlight behind the portrait, a faint seigaiha wave pattern that strengthens towards the bottom, and a thin inner frame with corner diamonds. The hovered card crossfades to a golden-framed version with a soft pulsing glow and sparkles; the others are slightly dimmed. Shadows and glows are blurred copies of the card outline (`halo_texture`). Name plates are tinted to each member's colour, with outlined names and a number badge. The Game page frames the restaurant picture in a rounded panel and puts each of the four stages on its own card. All text and hit areas are unchanged.
- **Character select**: a ribbon heading with an outlined subtitle, and two upright cards painted by the same `card_art.py` painter as the About cards (`geom=UPRIGHT`; teal for Iketei, coral for Shōtei). Each card has the name, a coloured Male/Female pill, the character on a soft ground shadow, and a capsule button ("Embark as …" when chosen). The chosen card lifts, glows gold and sparkles; the other is dimmed.
- Every front screen draws its `FOOTER` as keycap hints (`FrontScene.on_draw`; character select calls it in its own `on_draw`), so footer text must read "KEY action - KEY action".

### Shared speaking dialogue presentation

`game/shared/dialogue/box.py` uses a centered 1440-pixel-wide rounded paper panel raised
110 pixels above the canvas bottom, with a timber border. The speaker's name sits on a
coloured tab across the top edge (colour per speaker: postman blue, player coral, others
from a small palette). Body text is Fredoka bold, 25-point, with 44-pixel line spacing.
A finished line shows a bobbing coral arrow. Choices sit in a matching
rounded panel above the box's right end, with a honey highlight and a coral pointer.
The class's `PAPER`/`SHADE`/`INK`/`PICKED` colours are unchanged because the menus
borrow them. Complete messages are word-wrapped once using actual font metrics;
cached `arcade.Text` objects reveal each line at fixed positions to prevent
overlap or changing word positions during typewriter playback. Panel height
expands for additional lines. Choice labels have larger text and measured
widths, and their mouse hit areas follow the displayed rows.

### Scene 1 perimeter and manual obstacles

Scene 1 keeps view lifecycle, input, story progression, boat/postman movement,
and effect orchestration in `game/locations/restaurant/scene.py`. Its narrative content
is defined in `game/locations/restaurant/story.py`; delivery sprite-sheet slicing is in
`game/locations/restaurant/art.py`. These helpers remain scene-specific, while reusable mechanics and interface components remain in `game/shared/`.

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

### Frame Animation (`game/shared/animation.py`) & Livestock (`game/locations/farm/animals.py`)
* `Clip`: a run of frames at a fixed seconds-per-frame, advanced by **elapsed time** (not frame count) so playback speed is independent of frame rate. Loops, or plays once and reports `finished`.
* `ActionSet`: the clips one animal kind has, loaded from `<root>/<action>/<action>_<facing>_<n>.png`. An action drawn facing one way only is **mirrored** for the other; mirroring flips the whole frame canvas, which is why the slicer centres each frame's feet. Textures are cached per file and shared across every animal of a kind.
* `WanderingAnimal`: state machine `IDLE → WALK → STOP → PECK/CROW → IDLE`, with every duration drawn from a range so a flock never synchronises. Stationary throughout `PECK`/`CROW`. Carries a footprint (`blocks`, `footprint_at`) so a scene can make it solid, and a contact shadow with **no vertical bob** so it sits flat on the ground. Subclasses `Hen` (pecks) and `Rooster` (crows).
  * Behaviour state and animation clip are **separate**: `STOP` is a beat of behaviour with no artwork of its own and plays the idle clip.
* Frames live in `assets/items/chicken/{white,rooster}/{idle,walk,peck|crow}/`, as `<action>_<facing>_<n>.png`. They were cut from a source animation sheet offline and are committed as art; each frame of an animal shares one canvas with its **feet centred**, which is what keeps a walk cycle from sliding and lets a mirrored pose line up exactly.

### The Tilled Plot (`game/locations/farm/farming.py`)
* `PlotTile`: one bed's state - `EMPTY → GROWING → READY`, plus its own growth timer (`STAGE_SECONDS` per stage, mirroring `game/locations/farm/animals.py`'s `Hen.egg_cooldown`), a 1-4 `stage`, and its own `watered` flag. `plant(crop)` takes a key from `CROPS` (a list of `CropInfo(key, label, inventory_field)`, not an enum, since the crop picker `DialogueBox` wants label strings directly and a harvest needs to know which `Inventory` field to add to) and starts the bed dry. `water()` wets it - only the seed stage (stage 1) ever needs this, since `watered` is never cleared again until `harvest()`, so one watering carries a tile all the way to `READY`. `update(dt)` only counts the stage timer while `watered` is True; a planted, never-watered tile simply waits at stage 1 indefinitely. `harvest()` returns the tile's `CropInfo`, resets the bed to `EMPTY` **and dry** - taken **before** the reset, the same take-then-celebrate order `FarmIslandScene._collect_egg` uses for eggs.
* Four growth stages, from two art sources. Stage 1 is `assets/items/plant/seed.png` - a real, hand-drawn seed icon, shared by every crop since a seed does not look different per crop before it has sprouted. Stages 2-4 are sliced from `assets/items/plant/plant_stage.png` (a 4-crop x 3-column sheet) by `tools/slice_plant_stages.py` into `assets/items/plant/stages/`: one shared `plant_stage1.png` for stage 2 (the sheet's own sprout column, also nearly identical per crop), then each crop's own `<crop>_stage2.png`/`<crop>_stage3.png` for stages 3 and 4 (`READY` is stage 4). `PlotTile.texture()` returns the right one for the tile's current state. The finished, harvested icon per crop (`assets/items/plant/<crop>.png`) is separate art, already drawn - `harvested_texture()` loads it for the collection banner.
* Four crops (`onion`, `paddy`, `corn`, `carrot`) map to their actual inventory counters: `onion`, `paddy_rice`, `corn` and `carrot`. `Inventory.add_crop` records each harvested item once.
* Scene 3's plot bed is drawn in with the F4 collider editor as its own solid obstacle (`assets/data/farm_obstacles.json`, id `tree-06`) rather than a hand-measured `Footprint` - `game.locations.farm.colliders.PLOT_BODY` reads that same rectangle back out so retuning it in game and reading it here can never disagree. `PLOT_TILES` splits `PLOT_BODY` into a 2x2 grid for the tending-mode cursor. Because the bed has open grass on every side rather than one paved approach like the barn door, the `Hold E` prompt is offered by proximity - `plot_in_range()` measures the player's feet against `PLOT_BODY`'s nearest edge, the same shape `game/locations/farm/animals.py`'s `Hen.in_range` uses for a point - so tending works from any side of the bed, not just one fixed strip.
* **Tending mode** (`FarmIslandScene`): holding `E` at the plot freezes the player and hands the movement keys to a cursor moving between the four tiles instead of walking him - there is nowhere to walk to, the cursor does the moving. `E` on the highlighted tile opens that tile's own action menu as a `DialogueBox`: `Plant`/`Cancel` when empty, `Water`/`Cancel` while at the unwatered seed stage, `Cancel` only while growing and already watered, `Harvest`/`Cancel` once `READY`. Choosing `Plant` opens a second menu to pick a crop from `CROPS`; `Water` wets the seed and starts the whole run to `READY`; `Harvest` adds to the inventory and shows the collection banner immediately. `ESCAPE` backs out one layer at a time - out of a menu back to the cursor, out of the cursor back to walking - mirroring how a conversation and the collider editor already give the keyboard back in layers rather than all at once. Tiles keep ticking (or waiting, if never watered) during exploration and tending mode. Dialogue menus, pause, and the collider editor suspend these updates. A watered tile gets a small dark, damp circle (`FarmIslandScene.WATERED_SOIL_TINT`/`WATERED_SOIL_RADIUS`) drawn over its own soil, round rather than covering the whole tile, until `harvest()` dries it back out.
* **The rice mill's grind station** (`FarmIslandScene._use_rice_mill`): holding `E` at `game.locations.farm.colliders.RICE_MILL_ZONE` - a fixed paved forecourt in front of the mill, the same one-sided shape as `BARN_DOOR_ZONE` rather than the plot's any-side proximity check - turns one `state.inventory.paddy_rice` into one `state.inventory.processed_rice` right away. Unlike the harvest/egg banners, which celebrate something that already happened, the mill's "Rice Collected!" banner (`game.locations.farm.farming.rice_texture()`) is held back until its own "machine running" animation finishes: the mill's overlay sprite jitters a few pixels for `MILL_RUN_DURATION` seconds (`_update_mill_vibrate`) while a handful of tan dust puffs rise and fade off the grinding cluster (`_spawn_mill_dust`/`_update_mill_dust`/`_draw_mill_dust`, the same list-of-dicts-with-a-`born`-timestamp shape the watering splash already uses), the grinding SFX is cut short to that same length via `SoundEffect.play`'s `stop_after`, and only once `self.elapsed` reaches `_milling_until` does `_mill_pending_popup` in `on_update` fire the banner - so the SFX, the shake/dust and the banner all read as one beat rather than three independent ones. Holding `E` with no paddy on hand gets a one-line flavour message instead (the same `_say()` chatbox convention the rooster/cooldown-hen lines use) and changes nothing - no SFX, no effect, no inventory change.

### Static Obstacles & Object Types (`game/shared/world/collision.py`)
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
* Edited in game via `dev/collider_editor.py` (`ColliderEditor`, F4) — draw, move, resize, retype (`T`/`F`/`B`/`P`), cycle overlay art (`O`), delete, undo and save with the mouse.

### Foreground Overlays (`game/shared/world/overlays.py`)
`OverlayLibrary` turns an object's `overlay` reference into a `SpriteList`, caching textures per file. Two layouts:
* `full_map` — a transparent copy of the whole 1672×941 map with one object at its own position; sized to the canvas it aligns by construction.
* `sprite` — a cropped sprite carrying its own `overlay_x` / `overlay_y` (y downwards) and `overlay_scale`.

A scene registers one depth layer per overlay-bearing object, each sorting against **its own** ground line, so a canopy hides the player only when he is behind that particular tree.

Collision sources are kept separate and all must agree: the painted mask and `OBSTACLES` in `game/shared/world/backdrop.py`, a scene's own building `Footprint`s, and this layer.

### Image processing and backdrops
Generic texture/mask helpers live in `game/shared/art.py`; terrain rendering lives in `game/shared/world/backdrop.py`. Location-specific subclasses live in each location's `backdrop.py`:
* `key_checkerboard(path, native)`: Replaces baked checkerboard pixels with genuine transparent alpha.
* `build_texture(name, grid, palette, scale)`: Creates pixel art textures with Pillow when art files are missing.
* `Backdrop`: Analyzes a painted top-down map to generate collision and water masks. One shared mechanism per map — cover-crop onto the 1920x1080 canvas, flood-fill the border-connected water (so landlocked ponds never count as open sea), grow the cliff face out of that water (below), subtract the map's own `OBSTACLES` rectangles, then grow the walkable area out from `START`.
* **Cliff stage** (`_cliff_mask`, opt-in via `CLIFF_REACH`): on a map whose shore is rock rather than sand, the water mask stops at the waterline and leaves the cliff face standable. This grows outward *from the detected sea* into rock-coloured pixels (`_rock_like`: low chroma, mid value), one ring at a time, bounded by `CLIFF_REACH`. Because it is seeded at the sea and advances only through rock, inland boulders, stone paths and grey roofs are never reached however rocky they look. `CLIFF_SEED_GAP` lets the seed step across a beach to find the cliff's foot; `CLIFF_KEEP` rectangles carve stairs back out, since a step cut into a cliff is the same colour as the cliff. `_water_mask()` and its border flood are untouched by this stage. Exposes `is_land(x, y)` / `is_sea(x, y)` (the `can_stand` contract scenes hand to `DirectionalCharacter.walk()`), `nearest_land` / `nearest_sea` for safe spawns, animated surf via `draw(elapsed)`, and `blocked_overlay()` for checking collision against the art in game.
* Per-map subclasses, each supplying one picture plus its own obstacle rectangles:
  * `IslandBackdrop` — Scene 2's fishing island (`get_island_backdrop()`)
  * `FarmBackdrop` — Scene 3's farming island (`get_farm_backdrop()`)

### About Showcase & Developer Cards (`game/screens/about.py` & `game/screens/card_art.py`)

The title menu includes an **About** button. `game/screens/about.py` extends the shared
`FrontScene`, preserving its GameState, music, and 1920x1080 canvas. It opens on
Meet the Team; The Game tab introduces the planned four-stage adventure.
Developer cards support mouse hover and A/D or arrow selection, smooth scaling
and pose crossfades; Tab switches pages and Escape/Back returns to the title.
Slanted hit areas stay fixed while card artwork animates. Characters are aligned
by their feet so expressive gestures do not shift their bodies sideways.
The frame, tabs and buttons use the shared shapes in `game/shared/widgets/panel.py`;
the developer cards are painted by `game/screens/card_art.py`. The supplied restaurant
illustration is stored in `assets/backgrounds/scene1.png` and shown on
The Game tab.

Permanent reference sheets live in `assets/characters/team/*-clean.png`.
Transparent `<name>-poses.png` atlases contain two equal cells: idle on the left,
expressive hover on the right (names: edwin, joanne, hongyi, jack). They are sliced
and alpha-bounds-trimmed in memory; the game needs all four atlases. The `-clean.png`
sheets are kept only as references. `about.TEAM` keeps its crop fractions for other
scenes' plans, although the About page no longer uses them.
Generation prompts are documented in `assets/characters/team/README.md`.
Developer roles and individual biographies are pending; the screen displays
names and a shared team introduction.
`tools/check_about.py` exercises navigation, stable hover state, transparency,
keyboard wrap, fullscreen and Back, and renders all four selected cards plus
idle and game previews into `generated_assets/about-preview/` for visual checks.

---

### Family letter artwork

The family letter is drawn on pixel-art paper from `game/shared/journal/letter_art.py`. Pillow paints the sheet once at one-third resolution and upscales it with nearest-neighbour sampling: a warm vignette with grain and fibres, deckled edges, a dashed inner border, a cherry-blossom sprig, a postage stamp of the home island with a postmark, and a scalloped wax seal with ribbon tails. `documents.py` sets all document text in the game font, Fredoka (greeting, body, "With love," and the signature with a pixel heart). The archipelago map uses the same paper without the stamp and seal (`letter_paper(..., keepsakes=False)`), the same red title with a diamond divider, and a timber frame with gold corner brackets around the map picture. The ingredient checklist uses the same paper and title too (below).

### Archipelago map artwork

The map document (`game/shared/journal/documents.py`) draws `assets/backgrounds/archipelago_map.png` inside its parchment frame. The image (1120×550, drawn 1:1 on the canvas) combines the three island paintings (`scene1.png`, `island.jpeg`, `farm_island.png`) on one pixel-art sea. When `island.jpeg` is repainted, `python tools/map_fishing_island.py` cuts Momoshima's copy from it anew and puts it in the old one's place, at the same size. Its outline (the white rim and the shallows) is drawn in the map's two-pixel blocks like the others', and the island inside it one map pixel to a pixel, sharpened, as the farm and the restaurant are drawn; in two-pixel blocks it looked blurred beside them. Label positions come from `MAP_ISLANDS` in `documents.py`; if the image is replaced, adjust them to match where its islands sit. Pressed M, the map is simple: the island names and a "You are here" pin on `GameState.island`, so the pin moves with the player from island to island. Once the player can travel it opens in travel mode (below).

### Scene 1 delivery artwork

The active boat sheet is the original `assets/characters/postman/postman-boat-sheet.png`. Scene 1 renders the combined boat and sailor at 75% scale, including empty-boat frames, and scales its hull and onboard jump anchors accordingly.

`assets/characters/postman/postman-sheet.png` and `postman-boat-sheet.png` are permanent transparent source sheets. `game/locations/restaurant/art.py` slices and aligns them in memory with nearest-neighbour scaling. Scene 1 uses shared `game.shared.animation.Clip` playback for rowing, standing up, and sitting down; separate jump frames follow an arc between boat and dock. The combined boat is shown only when the postman is aboard; the empty boat accompanies his dock interaction. Departure mirrors the rowing frames.

Scene 1 also slices `assets/effects/boat-water-sheet.png` into six-frame bow, wake and docking clips in `game/locations/restaurant/art.py`. The scene draws sailing effects below the hull, mirrors them on departure, and plays the docking splash once. Shared `Clip` timing stops naturally with pause/editor/dialogue updates.

Scene 1's morning light lives in `game/locations/restaurant/lighting.py` (`Sunbeams`): a warm wash over the scene, a soft glow in the top-left where the sun is, and five soft light shafts drawn from a pre-painted gradient texture with additive blending, so they brighten what is under them. Each beam sways, drifts sideways and brightens and dims on its own rhythm; a slow cloud shadow passes over them in turn, and dust motes float down inside them. Strength and speed are `STRENGTH` / `SPEED` at the top of the file.

Scene 1's sea foam uses the shared surf in `game/shared/world/backdrop.py` with three settings on `RestaurantBackdrop`: stronger, quicker waves (`SURF_ALPHA`, `SURF_SPEED`) and `SURF_AVOID_LEAVES`. The surf is cut along every edge of the sea, and the north shore's tree tops are painted over the water, so without that setting foam rings every tree. With it, the foam fades out within `LEAF_CLEARANCE` pixels of leafy green (green clearly above red and blue); rock, sand and the teal sea never count as leaves. It is off by default, so the other islands are unchanged.

`dev/scene1_lab.py` runs the real Scene 1 with each of these effects (waves, sunbeams, wash, lantern glow, waterfalls, mist, footstep dust, beam motes, clouds) on a number key or a click, for checking them one at a time.

Scene 1 waterfall overlays use `assets/effects/waterfall-sheet.png`. `game/locations/restaurant/art.py` extracts bright aqua/white highlights from the generated coloured matte and slices four six-frame clips with consistent bounds: small/tall flow and small/large foam. `game/locations/restaurant/scene.py` positions them over both painted waterfalls and advances shared `Clip` playback with environment effects. Existing mist and saved collision data are preserved.

Shared player movement plays `assets/audio/footstep_grass.mp3` through `game/shared/audio.py` on successful grounded steps at the walking stride cadence. Blocked movement, idle and jumping do not trigger footsteps. Short playback segments avoid a continuing walking loop during menus or dialogue and follow the Sound settings volume.

`game/shared/audio.py` provides reusable `LoopingSoundEffect` activity playback with explicit start/stop ownership. Scene 1 loops `assets/audio/boat_sail.mp3` during boat arrival/departure only, follows Sound volume, and stops on docking, pause, editor, presentations or leaving the scene.

### Music and the Settings volume

Each place has one looping track, created with `get_music(path, base_volume)` in `game/shared/audio.py`. The base volume evens out how loudly each file was mastered, so that every track plays at about -40 dBFS at the Music slider's default - level with the footsteps, and about 6.5 dB over the fishing island's sea - rather than drowning them (the measured table is above `ISLAND_BGM` in `game/app/constants.py`; the kitchen's track is set the same way in `game/locations/kitchen/sounds.py`). Scene 1 plays `assets/audio/main_island.mp3` (`get_restaurant_music()`); the title, character select, Settings, Guide and About play `main_menu.mp3`.

`play_music(track)` stops every other track and starts that one, so moving between the menus and Scene 1 never overlaps two songs. Settings and Guide opened from a scene's pause menu (they have a `return_view`) leave that scene's music playing.

The Settings "Music" slider calls `set_music_volume(level)`. The slider starts at `MUSIC_SLIDER_DEFAULT` (10), and every track is set to `base_volume * level / 10`, so the balance between tracks is kept and tracks loaded later start at the current level. Scenes that still call `track.start()` directly (the farm and barn) do not stop other music; switch them to `play_music()` when they are connected to the story.

### Sound effect volumes and the Settings "Sound" slider

Every sound effect has its own base volume in `game/app/constants.py` (0-100): click `CLICK_SFX_VOLUME` 15, footsteps `FOOTSTEP_VOLUME` 63 (grass; sand 50, wood 10 - all three level with the music), Animalese speech `VOICE_VOLUME` 40, boat sailing `BOAT_SAIL_VOLUME` 12, "Collected!" chime 55, watering 45, rice mill 70, the catching net 45, a punch on a hooked fish `PUNCH_SFX_VOLUME` 25 (its file opens on two seconds of silence, skipped with `PUNCH_SFX_START` 2.03 s), the stun `STUN_SFX_VOLUME` 40 (`stun.mp3`, silent until the file is added). Change one number to rebalance one sound without affecting the others.

The "Sound" slider calls `set_sound_volume(level)` in `game/shared/audio.py`. Like the Music slider, it reads in the click's own scale (default 15) and sets every effect to `base * level / 15` (capped at 100), so the balance between sounds is kept and 0 mutes them all. Effects are created through `_effect()`, which registers them so the slider reaches them, including sounds created later such as Scene 1's boat. Speech reads `voice_level()` fresh on every letter. The kitchen's own "ding" copies the click's volume, so it follows the slider too.

### Travel between islands

`game/app/travel.py` lists the islands (`ISLANDS`): each one's name, scene class, optional arrival spot, and a `warm` function that loads its slow parts (its backdrop masks). `travel_to(scene, "farming")` snapshots the current island and opens the sailing cutscene (`game/screens/sailing.py`):

1. A circle closes onto the player on the island being left (0.5 s), then the archipelago map fades in (0.25 s) with a "Sailing to ..." ribbon.
2. The empty boat from the postman's boat sheet sails from the open water beside the origin's dock to beside the destination's. The route is worked out on the map picture itself (`sea_route()` in `game/screens/sailing.py`): sea-blue pixels count as water, an A* search finds the way through them, steps close to land cost more so it keeps to open water, and the result is smoothed into curves and followed at an even pace. It never crosses an island, and it takes under 0.1 s per trip. Along the way: the wake from `boat-water-sheet.png`, an evenly spaced dotted trail, drifting cloud shadows, seagulls and `boat_sail.mp3`. The music stops while sailing.
3. A splash at the destination dock. If the island is still loading, the boat bobs there until it is ready; the destination scene is then built while the map is still showing.
4. The map fades to black (0.25 s), the destination scene opens and `GameWindow.iris_open()` grows a circle from the player to the whole screen (0.5 s, `game/shared/iris.py`). The destination's own music starts as it opens.

ENTER, SPACE, ESC or a click skips to the arrival. `GameState.island` records where the player is.

Loading: the farm's backdrop takes about 9 s to build the first time in a run (cached afterwards). `warm_up(key)` runs it in a background thread, started when the travel map opens and again (shared, never twice) when the cutscene starts. The backdrop loaders hold a lock, so anything else that needs the same backdrop meanwhile waits for that build instead of starting a second one. On the very first trip of a run the boat may wait at the dock for 2-4 s; later trips do not wait. `Backdrop` sprite lists are created with `lazy=True` so they can be built off the main thread.

Travel is from the map: press M anywhere on an island and the archipelago map opens in travel mode (`DocumentPopup(MAP, state, on_travel=...)`). Hovering an island draws a golden ring; every island you can sail to says "Click to sail"; the "You are here" pin follows `GameState.island`. Click an island, or use A/D (or the arrows) and Enter; the first other island starts highlighted. A "Sail to ...?" question (Set sail / Not yet) confirms, then the cutscene plays. Esc or a right-click closes the map. In Scene 1 travel unlocks once the postman's delivery story is finished; before that, M shows the same map just to look. There is no dock sign or "Hold E to set sail" prompt. Arrivals still land at each island's dock: the farm at (1330, 380), the top of its pier beside the lantern post (its pier is not walkable yet, and the spot is clear of the barn door's prompt), and Scene 1 at (1205, 192) (`ISLANDS[...].arrival`). Scene 1 built with `spawn_at` (arriving by boat) skips the opening story. Test a trip directly with `python -m dev.run_travel` (add `home` to sail back to Scene 1, or `--from`).

### Map and checklist in every location

`game/shared/journal/hotkeys.py` gives a location the journal shortcuts with one object: `Journal(scene)`. M opens the map and Tab/I the ingredient checklist (once `has_map` / `has_menu` are set), using the same popups as Scene 1. An open document is modal and freezes the scene; Esc closes it any time, and E, Enter or the same key close it after the minimum reading time. `Journal(scene, travel=True)` makes M open the travel map, and the journal asks "Sail to ...?" and starts the trip itself. The farm and barn use it; Scene 1 keeps its own document code because its story delivers the documents. The farm launcher (`python -m dev.run_farm`) starts as if the player had sailed there: on the farm, with the letter, map and checklist.

### Doors: the restaurant and the kitchen

Once Scene 1's delivery story is finished, "Hold E to enter" appears at the restaurant's front door (`Scene1RestaurantScene.DOOR_SPOT`, radius 55, on the top step). The door stays locked until every ingredient on the checklist is collected (`ingredients_collected()` in `game/shared/journal/documents.py`, counted exactly like the checklist footer); until then, holding E makes the player say they need every ingredient first, with the have / need count and a reminder that TAB opens the list. Once everything is collected, the door takes the player into the kitchen (Scene 4). Inside, "Hold E to go outside" on the kitchen's entrance landing (`layout.ENTRANCE_OUTSIDE`, `KitchenScene.EXIT_RANGE` 90) brings them back out, standing just below the front door (`travel.RESTAURANT_DOOR_OUTSIDE`, clear of the door prompt) with the story skipped. `GameState.island` stays "home" throughout.

Both use `through_door(scene, build)` in `game/app/travel.py` and `DoorTransition` in `game/screens/doorway.py`: a circle closes on the player (0.45 s), the next scene is built, and a circle opens on the player there (0.45 s). Music is stopped in between, so each side starts only its own track. The kitchen takes about 1.8 s to load the first time; standing at the unlocked door starts loading it in the background (`warm_kitchen()`), and the transition waits for that load rather than building a second copy. Re-entering builds a new kitchen, so its cooking progress restarts (the pantry top-up runs again).

Story note: the door opens after the delivery for now, which keeps the kitchen testable before the other islands exist. The story-accurate rule (only once the ingredients are collected) is still to do.

### Ingredient checklist

Tab / I opens the ingredient checklist (`DocumentPopup(MENU, ...)` in `game/shared/journal/documents.py`): the letter paper with the red title, two columns (Momoshima Fishing Island, Farming Island). Each row shows the item's picture, where to get it, and how many you have of how many you need ("1 / 2"); collected rows turn green with a tick, and each island has a "2 / 3" count with a progress bar. A footer counts the total, then says "Everything's ready - head home to cook!". Mythical Fish is a separate Quest line (done once caught or traded to Captain Hook). Kitchen dishes are not listed. The rows and amounts live in `DocumentPopup.CHECKLIST` (the kitchen's pantry minimums). Pictures are resized once with a sharp filter and drawn 1:1, so they stay crisp.

Farm ingredient stock: `carrot`, `onion`, `corn`, `paddy_rice` and `processed_rice` are separate counters. Each harvest adds once to its crop; the mill exchanges one raw paddy for one processed rice. Cooking consumes processed rice and the individual vegetables. The fishing island keeps its existing aggregate counter, while main's kitchen consumes fish by kind. Normal kitchen entry never tops up ingredients; only the developer launcher seeds stock.

### Barn Keeper: brushing the cows

Hold E near the Barn Keeper and choose **Brush the cows**. In the popup,
click and hold on the cow, then sweep across its coat. Each cow requires
1200 canvas pixels of brushing; individual cursor jumps count for at most
65 pixels. Stroke movement produces dust and sparkles and plays the
amplified brushing sound. Release the mouse, stop moving, or leave the
coat to stop the sound. Each completed cow gets floating hearts and a moo
for 1.8 seconds before a fade to the next cow. The popup uses Pixelify Sans,
the supplied brush artwork and its painted progress-bar frame.

After both cows are brushed, the final celebration closes the popup and
the Barn Keeper thanks the player. Dismissing his thanks adds one beef,
sets `GameState.cattle_cared` and plays the collection banner. Returning to the Barn Keeper
shows his acknowledgement. Esc or the close button cancels without a reward;
reopening starts the brushing again. Barn movement is paused while the popup
is open. Feeding is not part of this interaction.

### Farm waterfall animation

The farm's upper pond waterfall and lower stream outlet have descending
highlights, expanding foam rings and light mist. The bright flowing textures are clipped to traced waterfall shapes and
water colours on the painting, converted with the same cover-crop scale.
Sixteen-frame loops animate the downward flow. Broken landing arcs and mist
use the shared ParticleField with an 80-particle cap. All motion is driven by dt and pauses with farm simulation.
