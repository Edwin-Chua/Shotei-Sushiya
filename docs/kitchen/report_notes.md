# Scene 4 — Report notes

Raw material for the individual CLO2 report (3–4 pages). Each phase adds one section using the template below. In Phase 20, the "Top techniques" summary at the top is filled in so the strongest material is easy to find.

Screenshots referenced here live in `generated_assets/kitchen-preview/`. That folder is ignored by git, so copy the ones you use in the report somewhere safe.

## Top techniques (filled in Phase 20)

1. …

---

## Template

```markdown
## Phase NN — <title> (<date>)

- **What was built:** one or two sentences a reader can picture.
- **Techniques:** name each technique precisely (e.g. "render-to-texture at 1/3 resolution with nearest-neighbour upscaling").
- **Arcade / Python features used:** e.g. `arcade.Camera2D` zoom, `SpriteList` batching, `ctx.framebuffer`, GLSL fragment shader.
- **Effect → brief category:** e.g. "steam blown by fan strokes → steam or smoke; triggered by user input".
- **Requirement IDs:** S4-…
- **Files:** main files created or changed.
- **Screenshots:** `generated_assets/kitchen-preview/NN_….png`
- **Problems and fixes:** what went wrong and how it was solved (good report material).
- **Numbers:** measured frame time, particle counts, tuning values worth quoting.
```

---

<!-- Phases append below this line. -->

## Phase 01 — Walkable kitchen (2026-11-13)

- **What was built:** The painted kitchen fills the 1920×1080 canvas. The player walks only on the wooden floor and the entrance landing, drawn half as large again as on the islands. He disappears correctly behind the counter, the table, the folding screen, the posts and the jars, and never while standing in front of them. F1 shows the walkable mask and every layout point; F4 edits the small props.
- **Techniques:**
  - **Cover-crop.** The 2752×1536 painting is scaled to cover the virtual canvas and cropped (zoom 0.703125, 7 px trimmed from the left), the same transform every location uses.
  - **Polygon walkable mask.** The floor perimeter and the furniture footprints are polygons in picture coordinates, rasterised once into a boolean mask (Pillow `ImageDraw.polygon` → numpy). Each step tests a five-point foot box against it, so the boots, not the hat, decide where the player fits.
  - **Tracing tool chain.** No image library was available in the build shell, so the painting was decoded with a small pure-Python baseline-JPEG decoder (Huffman tables, DC prediction, a separable 8×8 inverse DCT, 4:2:0 chroma). It was re-rendered in canvas coordinates under a labelled grid, and the outlines were traced against it. Each outline was then drawn back over the art to verify the fit before any game code ran.
  - **Line-sorted depth.** Furniture the player can walk behind is cut from the painting at load time (polygon alpha mask) and drawn over him when his feet are above the piece's front line at his own x. A single horizontal ground line, as the farm uses, gets diagonal furniture wrong. With it, the player standing at the cutting board counts as "behind" the counter.
  - **Scaled character without touching shared code.** The shared player is wrapped so every measurement taken off a pose (boot offset, ground drop, shadow width) is multiplied by the same 1.5 as the sprite. Collision, the shadow and depth stay consistent, and the art is drawn with nearest-neighbour sampling (`pixelated=True`).
- **Arcade / Python features used:** `arcade.Camera2D` canvas camera, `SpriteList.draw(pixelated=True)`, `arcade.Texture` from Pillow images, a `Backdrop` subclass with `LAND_OUTLINE` and `blocked_regions`, `ColliderLayer` / `ColliderEditor`, a `GameplayScene` subclass with the shared pause overlay.
- **Effect → brief category:** groundwork for effects. Correct depth sorting is what makes later steam and lighting read as part of the room.
- **Requirement IDs:** S4-F01 (launcher), S4-F02, S4-F03, S4-F04, S4-F24, S4-F25, S4-T01–T03, S4-T06, S4-D01.
- **Files:**
  - `game/locations/kitchen/{scene,layout,geometry,backdrop,depth,character,art}.py`
  - `assets/data/kitchen_outline.json`, `assets/data/kitchen_obstacles.json`
  - `dev/run_kitchen.py`, `tools/check_kitchen.py`, `tests/test_kitchen_layout.py`
- **Screenshots:** `generated_assets/kitchen-preview/01_walkable.png`, `01_mask.png`, `01_front_female.png`, `01_behind_female.png`, and the `_male` versions.
- **Problems and fixes:**
  - The phase plan expected PNG overlays sorted by the shared ground-line test. That puts the player behind the diagonal counter at the cutting board, so it was replaced by front-line sorting.
  - The first traced serve spot stood on the table top, and the first entrance spawn put the foot box over the landing's edge. Both were found by drawing the spots over the art and testing the foot box, then moved.
- **Numbers:**
  - The player is about 130 px tall (86 px × 1.5); the foot box is 44 × 19 px.
  - The reachability search covers about 7,400 grid points (8 px apart) of floor from the door.
  - There are 12 depth pieces, 3 furniture footprints and 9 props.

## Phase 02 — Station framework (2026-11-13)

- **What was built:** Stations glow with a pulsing golden ring and sparkles. Holding E at one zooms the camera in on it while the room darkens, then a wooden close-up panel pops up. The panel plays its steps one by one: a ghost hand shows what to do, each step ends with 1–3 stars landing with rising dings, and a summary closes it. A practice station (press Space, click a target) stands in at the kama.
- **Techniques:**
  - **State machine.** A visit runs entering → running → result → summary → exiting → closed, all timed from frame dt, so pausing freezes it.
  - **Camera zoom.** A second `Camera2D` eases from 1.0× to 1.8× onto the station, kept inside the painting so no black edge shows. The window's own camera stays untouched, so mouse clicks keep their canvas coordinates.
  - **Observer pattern.** Stations announce events (step finished, station closed) on a small event bus, so later reactions (parents, sound, lighting) need no changes to station code.
  - **Easing.** Smoothstep for the camera, ease-out-back for the star pop.
  - **Procedural pixel art.** The ghost hand and the stand-in backdrop are drawn pixel by pixel in code and scaled with nearest-neighbour.
- **Effect → brief category:** animated transitions (zoom and dim into a station); glowing (station rings); sound (rising star dings).
- **Files:**
  - `game/locations/kitchen/{events,scoring,camera,panel,presenter}.py`
  - `game/locations/kitchen/stations/{base,demo}.py`
  - `scene.py` and `art.py` (updated)
  - `tests/test_kitchen_stations.py`, `tools/check_kitchen.py` (phase 02 check)
- **Screenshots:** `generated_assets/kitchen-preview/02_glow.png`, `02_zoom.png`, `02_panel_space.png`, `02_result.png`, `02_panel_target.png`, `02_summary.png`

## Phase 03 — Progress, HUD and scoring (2026-11-13)

- **What was built:**
  - **Cooking order.** Stations open in order: rice at the kama, then the hangiri, then the three dishes in any order, then dusk. Only the station that is next glows.
  - **Ingredients.** Each finished station uses its ingredients from the shared inventory and adds its dish, with a "Gyudon complete!" banner showing the dish's stars.
  - **HUD.** The HUD shows the objective, the three dishes with stars, the rice left and the pantry counts. Tab opens the family checklist.
- **Gamification model:**
  - Step stars feed a rice-quality score.
  - Each dish's stars are its own steps averaged together with the rice (halves round up, in the player's favour).
  - The three dishes add up to a Happiness score of 3–9, which picks the Feast Rank.
  - Four hidden badges are earned by perfect steps.
- **Techniques:** pure-logic modules (scoring, progress) tested without a window; a stage machine; a HUD that slides the objective in and flicks a count when it changes.
- **Files:**
  - `game/locations/kitchen/{scoring,progress,hud,banner}.py`
  - `scene.py` (updated)
  - `tests/test_kitchen_progress.py`, `tools/check_kitchen.py` (phase 03 check)
- **Screenshots:** `03_hud_start.png`, `03_banner.png`, `03_hud_mid.png`, `03_hud_dusk.png`, `03_checklist.png`

## Phase 04 — Pixel effects layer (2026-11-13)

- **What was built:** A particle toolkit for every later effect: steam, steam jets, smoke, black smoke, oil splatter, juice, rice grains, dice cubes, sparks, flame, petals, hearts, glints, dust motes and foam. It also adds screen shake, a 50 ms hit freeze, pop-up text ("Perfect!") and F5 to switch every effect off and on for a before/after demo.
- **What it does now:** dust drifts round the stations still to do. Practice steps throw sparks and glints and pop their grade. A Perfect freezes for a moment and shakes. A finished dish bursts petals and hearts, and "Rice ready!" puffs steam.
- **Techniques:**
  - **Procedural particle art.** 24 pixel-art particles are drawn in code and saved as a sheet: the clouds are unions of discs with a rim only on the outer edge.
  - **Pixel-consistent rendering.** Textures are scaled 3× with nearest-neighbour and positions snap to the 3-px grid, so effects match the painted pixel art.
  - **Particle physics.** Explicit Euler steps with gravity, drag, a decaying wind gust field and floor bounce with restitution.
  - **Batching and blending.** All particles of a layer draw in one SpriteList call; sparks, flames and glints use additive blending so they glow.
  - **Juice.** Decaying shake applied as a camera offset; hit-stop by giving the game a zero time-step for a few frames.
- **Effect → brief category:** particle effects, steam/smoke, glowing (additive sparks and glints).
- **Files:**
  - `game/locations/kitchen/particle_art.py`
  - `game/locations/kitchen/fx/{__init__,particles,presets,textures,juice}.py`
  - `tools/make_kitchen_fx_textures.py`
  - `assets/effects/kitchen/particles.png` and `.json`
  - `scene.py`, `presenter.py`, `stations/demo.py` (updated)
- **Screenshots:** `04_particles.png` (every preset), `04_fx_off.png`.
- **Numbers:** the cap is 600 particles per layer. `check_kitchen.py` prints the measured ms per frame; copy it here.

## Phase 05 — Shader layer (2026-11-13)

- **What was built:**
  - The room shimmers with heat above the stove row and over hot panels.
  - Bright spots glow (bloom), stronger for a moment after a Perfect.
  - The whole room gets a warm afternoon colour grade and darkened edges (vignette).
  - The room blurs behind an open station panel.
  - F6 switches the shaders alone; there is a fallback for computers without shader support.
- **Techniques:**
  - **Render-to-texture pipeline:** the room → `world_fbo`; a 1/8-size soft copy → `small_fbo`; the WORLD shader → `frame_fbo`; panels on top; the FINAL shader → screen.
  - **Bloom:** a bright-pass, `max(colour - threshold, 0)`, taken from the small copy with a 3×3 weighted blur and added back.
  - **Panel blur:** a mix towards the soft small copy, ramped with the camera zoom.
  - **Colour grade and vignette:** multiply tint × brightness; smoothstep darkening by distance from the centre, corrected for aspect ratio.
  - **Point lights (plumbing only):** up to 16 pools with quadratic falloff, added in the WORLD shader. Nothing uses them until Phase 14.
  - **Heat haze:** UV displacement by travelling sine waves, masked per region with smoothstep edges, so the air ripples upwards.
  - **Graceful fallback:** setup in try/except. Without shaders, lanterns are additive radial-gradient sprites and evening is a translucent wash.
- **Effect → brief category:** lighting (grade, vignette), glowing (bloom), steam/heat (haze), animated transitions (blur with the zoom).
- **Problems and fixes:** a flickering light pool round every lantern was tried and dropped. The pools are added over the finished room, player included, and the brightest sat by the entrance where the player starts, so in daylight they just washed the player out. Lantern light waits for the night scene (Phase 14), when the room around it is dark.
- **Files:**
  - `game/locations/kitchen/post.py`
  - `camera.py`, `scene.py`, `presenter.py`, `stations/base.py`, `dev/run_kitchen.py` (updated)
- **Screenshots:** `05_shaders_on.png`, `05_shaders_off.png`, `05_panel_blur.png`, `05_fallback.png`
- **Numbers:** `check_kitchen.py` prints the frame time with and without shaders; copy it here.
