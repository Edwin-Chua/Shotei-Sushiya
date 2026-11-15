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

## Phase 06 — Kama visit: "Choro-choro, pappa" (2026-11-13)

- **What was built:** the first real station. Drag two scoops of rice into the kama, then pour water up to one knuckle above the rice. Next comes twenty seconds on the gas knob following the traditional rhyme: gentle flame, then let it roar, then off. Last, the hard part: leave the lid on for eight seconds while Mum and Dad tempt you to peek. Waiting is rewarded with a steam reveal of glossy cooked rice.
- **The rhyme as a mechanic:** *Hajime choro-choro, naka pappa, akago naitemo futa toruna* ("start gently, then let it roar, and even if the baby cries, never lift the lid") is how Japanese grandmothers teach kama rice. Each line becomes a band on a timeline, and the score is the share of time the flame stays in its band.
- **Techniques:**
  - **First-order lag boil model:** `boil += (flame − boil) × 0.6 × dt`. The pot takes time to come up to the boil and to calm down, like a heavy iron pot. Everything reads from that one number:
    - steam rate
    - lid-rattle jitter (above 0.75)
    - heat-haze shader strength
    - the boil sound's volume
  - **Boil-over:** too much flame for 2 s spills foam particles over the rim and caps the step at 2★.
  - **"Anti-input" temptation:** the last step is won by doing nothing. Timed baits (a hard lid rattle, a 2 px shake, a speech bubble, a flashing "[E] Lift lid?") pull the player towards the wrong input.
  - **Food transformation:** the lid tweens up and aside while a steam burst, a bloom flash and glints play. The rice colour lerps from raw to glossy cooked white.
  - **Procedural gas fire ("Doom fire" cellular automaton):**
    - an 80×22 grid of heat values
    - the bottom row is fuel along a row of burner jets
    - each tick (30 a second), every cell takes the heat of the cell below it, randomly cooled by 0–3 and nudged one cell sideways, so heat rises, fades and splits into flickering tongues
    - heat is mapped through a six-colour palette with blue for the bottom two rows (a gas flame), and the top rows fade out
    - the grid is written into a texture in the atlas every tick and drawn at 4 px per cell with nearest-neighbour, so it matches the pixel art
    - the fuel follows the knob, so the flames visibly grow when the player turns up the gas and die away when it goes off
  - **Fitting the generated art (2026-11-14):** the pot, lid, jug, scoop, finger and backdrop are generated images, lined up by measuring them rather than by eye:
    - the open pot and its lid were generated in the same frame, so the lid sits on the rim when both are drawn at the same spot; the pot is placed so its lowest pixel rests on the burner painted into the backdrop
    - the rice and water are still drawn in code inside the painted opening, so the raw-to-cooked change stays an effect
    - the finger is scaled so its knuckle line lands exactly on the gauge's target mark
    - the jug's spout tip and the scoop's bowl are stored as fractions of each picture, so the water stream and the rice heap follow the jug as it tilts and the scoop as it is dragged
  - **Sound that follows the simulation:** the boil loop's volume follows the boil, and a second loop, the lid rattle, fades in from three-quarters boil, so the pot sounds as hard-pressed as it looks. Each star's ding is played a little higher than the last.
  - **Music:** the kitchen's own track starts when the scene opens, at the Music setting's level, and stops the other scenes' tracks.
- **Effect → brief category:** steam/smoke (boil steam, reveal, early-lift jet), particles (grains bouncing on the rim, water drops, foam spill, flame), lighting/glow (bloom flash, additive flame), heat haze (shader), sound (pour, ignite, rattle loop, hiss, thunk, pitched star dings, music); triggered by user input and by the boil model.
- **Files:**
  - `game/locations/kitchen/stations/kama.py`, `stations/kama_rules.py`, `sounds.py`, `fire.py`, `fx/fire.py`
  - `scene.py`, `panel.py`, `stations/base.py`, `events.py`, `art.py` (updated)
  - `tests/test_kitchen_steps.py`, `tests/test_kitchen_fire.py`, `tools/check_kitchen.py` (phase 06 check)
- **Screenshots:** `06_kama_pour.png`, `06_kama_heat.png`, `06_kama_reveal.png`
- **Problems and fixes:**
  - **Check steering:** the check tool's steering first parked the flame at 0.053, just outside the 0.00–0.05 "off" band, because its ±0.03 dead band was wider than the band itself. A tighter ±0.02 fixed it. It also showed that the off band is narrow, though easy for a player, who just holds A down to zero.
  - **Fire clipping:** in an 18-row grid, full flame reached the top row and would have looked cut off flat. Measuring the flame "body" (rows with 4+ burning cells) gave typical heights of 5 rows (gentle), 14 (roar) and 16 (full). The grid became 22 rows, and the top 4 rows fade out, so the rare wisp that reaches the top dissolves instead of ending in a hard edge.
  - **A painted knob that turns:** the backdrop's gas knob is a shaded brass cylinder, so spinning a cut-out of it would have spun its highlights too. Instead its painted pointer is covered with the face colour and a pointer is drawn turning on top. At "off" it looks exactly as painted.
  - **Sound files longer than their moment:** the lid-rattle file is 3 s long and was played every 0.3 s while the pot boiled hard, which would have stacked about ten copies. It became a loop whose volume follows the boil. The gas-ignite file runs 16 s, so only its first 2.5 s are played.
  - **Fitting the pot on the burner:** with the pot on the painted burner there was no room above it for the rhyme banner and timeline, so both moved to the clear wall and worktop on the right, and the water gauge moved to the left.
  - **Fake transparency:** the jug first arrived as a JPG with a checkerboard painted where the transparency should be. It was re-exported as a PNG with real transparency.
- **Code effects vs generated art:** objects, backgrounds and icons come from generated images; every effect (fire, steam, splashes, glow, shimmer, transitions) is made in code, because the effects themselves are what is being assessed.
- **Numbers:** water target 62 % (±3 for 3★, ±8 for 2★); pour rate 25 %/s; a key-steered run keeps the flame in band about 92 % of the time; a run that roars at full flame for 2.2 s keeps 89 % in band but boils over, so 3★ becomes 2★.

## Phase 07 — Hangiri visit and Rice Ready (2026-11-14)

- **What was built:** the second rice station. Carry the cooked rice out of the kama on a wooden paddle: three scoops of sushi rice into the hangiri, two of plain rice into the ohitsu. Hurry and the rice falls off. Then season the sushi rice with vinegar and fan it down to skin-warm while the steam blows sideways. "Rice ready!" then opens the three dishes.
- **The split as a resource mechanic:** as in a real kitchen, the rice is split two ways. Sushi rice is seasoned and fanned in the wooden hangiri; plain rice is kept warm in the lidded ohitsu. The HUD then shows one portion of sushi rice (for the nigiri) and two of plain rice (for the gyudon and the fried rice).
- **Techniques:**
  - **Wind-impulse particle field:** each fan stroke adds ±220 px/s of wind to the panel's particle layer, which dies away over about a second. Every steam particle is pushed by it, so the steam visibly blows the way the fan swings: the player's rhythm moves the effect.
  - **Temperature model and rhythm scoring:**
    - the rice starts at 70 °C; a stroke cools it by 1.6 °C, a frantic one (under 0.18 s after the last) by 3.2 °C
    - every gap between strokes is sorted into frantic, normal or steady (0.25–0.5 s)
    - the share of steady gaps is the rice's gloss
    - three stars need the skin-warm band (hitohada, 30–38 °C) and at least 70 % steady strokes
  - **Steam that follows the temperature:** the steam rate is (T − 30) / 40 of its maximum, so the rice visibly stops steaming as it cools.
  - **Gloss glint:** steady fanning (gloss 0.8 or more) sends a bright band sweeping across the rice, kept inside the mound's oval. It is a reward effect.
  - **Speed spill:** the paddle's speed is measured every frame and smoothed over 0.05 s. Above 1600 px/s the clump falls off as bouncing grain particles.
  - **Sound that follows input:** the fan's whoosh plays faster and higher for quicker strokes.
  - **Procedural pixel rice:** the rice in each tub is generated pixel by pixel. Its surface is the tub's opening sunk below the rim, so the far wall shows above it, and it is clipped to the opening, so the near rim hides its front edge. A darker line where it meets the wall, a shade by the near wall, a highlight and scattered grains make it read as rice. Each scoop raises it towards the rim, and the same generator draws it on the map (in 3 px pixels, like the painting) and in the banner icon.
  - **Fitting the art:** the openings and depths of the hangiri and the ohitsu were measured on their pictures. The ohitsu lid is scaled to the rim's measured width and lands on it with an ease-out-back bounce.
- **Effect → brief category:** steam (carry trail, landing puffs, the rice cooling, the wisp under the lid, the rice on the map), particles (spilt grains, vinegar droplets), light (glints on the vinegar stream, the gloss sheen), physics (the wind field), sound (scoop, thunk, hiss, pour, pitched fan whoosh).
- **Files:**
  - `game/locations/kitchen/stations/hangiri.py`, `stations/hangiri_rules.py`
  - `scene.py`, `layout.py`, `sounds.py`, `art.py`, `stations/kama.py` (updated)
  - `tests/test_kitchen_steps.py`, `tools/check_kitchen.py` (phase 07 check)
- **Screenshots:** `07_split.png`, `07_fan.png`, `07_rice_ready.png`
- **Problems and fixes:**
  - **Overlapping drop areas:** the ohitsu stands just behind the hangiri, so a scoop let go between them matched both. The nearer opening now wins.
  - **No shamoji image:** the delivered rice scoop already looks like a paddle, so it doubles as the shamoji instead of asking for another image.
  - **Map rice that looked like a lid:** the first version was a smooth white oval, and it was centred on the tub's back wall rather than its opening, so it covered the rim and read as a white lid. A zoomed crop of the painting showed where the inner rim really is; the rice was then redrawn as pixel art lying below the rim, inside the opening.
- **Numbers:** a gentle carry (about 720 px/s) never spills; a flick (about 3000 px/s) always does. 22 steady strokes take the rice from 70 °C to 34.8 °C in about 7.4 s. Frantic fanning (0.1 s apart) reaches room temperature in about 3 s.

## Phase 08 — Cutting counter: Slice (2026-11-14)

- **What was built:** cutting the fish caught in the fishing scene into sashimi. Each fish arrives whole: cut off its head and tail and slice along its back, and it becomes a block. The knife is the pointer; swipe it along each dashed line in one stroke. The salmon block shows all three lines, the red tuna block shows its three lines one at a time, and the white tuna block puts a 2.5 s timer on each of its four lines. Every cut splits the piece, and each finished block turns into its plate of slices.
- **Techniques:**
  - **Swipe recognition:** a stroke is resampled every 4 px along its length, then projected onto the nearest visible line. Coverage is how much of the line the projection spans (at least 80 %, in either direction); the mean perpendicular distance then sets the grade: 8 px or less is Perfect, 18 Great, 30 Good, anything else a miss.
  - **Slash trail:** the last 0.35 s of the stroke is drawn as a line that thins and fades with age, white over an aqua edge. It is drawn with Pillow into a quarter-size picture and shown four times bigger with crisp pixels and additive light, so the streak is chunky pixels like the art, and the gaps between the points of a fast swipe are bridged.
  - **Game feel:** every cut has juice droplets in the fish's colour, the knife sound pitched a few percent up or down, and a 3 px shake for 0.12 s. A Perfect adds a 50 ms freeze-frame (hit-stop), a glint and a "Perfect!" pop.
  - **The block is really cut:** the block picture is split along the cut lines with polygon masks (Pillow), and the strips slide 8 px apart with an ease-out, so the cut you made is the cut you see.
  - **Food transformation, twice:** after the head, tail and back cuts, the head and tail slide away while the body crossfades into a clean block (whole fish to saku); a fully cut block then crossfades into its plate of slices, which slides into its place in a row.
  - **Difficulty ramp:** relaxed (every line shown), then sequential (one line at a time), then sequential with more lines (the white tuna). A timer ring per line was tried on the white tuna and removed, since it was the only block that had one.
  - **Scoring:** the line grades averaged, one star off for three or more misses; Knife Master needs every line Perfect and no miss.
- **Effect → brief category:** particles (juice droplets, glints), motion (slash trail, strips sliding, block arriving, slices moving), game feel (shake, hit-stop, pop text), transformation (block to slices), sound (pitched knife slice).
- **Files:**
  - `game/locations/kitchen/stations/counter.py`, `stations/counter_rules.py`, `fx/trail.py`
  - `scene.py`, `progress.py`, `stations/base.py`, `sounds.py`, `art.py` (updated)
  - `tests/test_kitchen_steps.py`, `tests/test_kitchen_progress.py`, `tools/check_kitchen.py` (phase 08 check)
- **Screenshots:** `08_slice_trail.png`, `08_slices_done.png`
- **Problems and fixes:**
  - **Strokes are not evenly sampled:** mouse events come faster on slow parts of a stroke, so averaging raw points let a stroke that crawled along the line hide a part that strayed. Resampling the stroke every 4 px fixed it.
  - **Lines moving with the strips:** after a cut the strips slide apart, so the uncut lines are drawn, and judged, where their strip has moved to.
  - **The last cut not opening up:** the strips stopped sliding the moment the block began turning into slices; they now keep sliding while they fade.
- **Numbers:** clean strokes along every line score 19 Perfects: 9 fillet cuts and 10 slices (Knife Master). Strokes swinging 22 px either side of the line grade Great, 40 px Good. Three short swipes cost a star.

## Phase 09 — Cutting counter: Mould and Nigiri complete (2026-11-14)

- **What was built:** the second half of the counter visit. For each fish a ball of sushi rice pops onto the board. An approach ring closes on it twice; press Space (or click) as it touches the rice. Then drag that fish's slices onto the ball, and it squashes, turns into a nigiri and slides onto the geta. With all three on the board, "Nigiri Sushi complete!" shows the platter, the dish tracker fills in, and the platter waits at the pass on the map.
- **Techniques:**
  - **Approach-ring timing:** each ring takes 1.2 s, then 1.0 s, then 0.85 s to close, so the rhythm tightens piece by piece. A press within 0.06 s of the beat is Perfect, within 0.13 s Great, anything else Good; a ring left 0.2 s past the beat scores Good on its own, so the visit never stalls.
  - **Judging at the moment of input:** the step keeps its own clock, moved on once a frame; a press adds the time since that frame, so it is judged when it happened rather than up to a frame late.
  - **Squash and stretch:** every press squashes the rice (1.2 wide, 0.8 tall, springing back over 0.15 s) with a puff of grains; the topped piece squashes and stretches as it becomes a nigiri, then slides onto the geta with a soft placing sound.
  - **Ingredients to dish:** fish to slices (Phase 08), then rice plus slices to nigiri, then three nigiri to a platter composited from the geta and the sushi pictures with Pillow.
  - **Map state that persists:** the finished platter is drawn at the pass from the evening's progress, glinting now and then (no steam: sushi is served cool), and stays drawn in front of the player even when he walks behind the counter.
  - **Dish stars:** the nigiri's stars are the rice quality (kama and hangiri), the slice and the mould averaged, rounding halves up.
- **Effect → brief category:** particles (rice puffs, glints), motion (approach rings, squash and stretch, slides), transformation (rice and slices to nigiri, nigiri to platter), sound (press, placing).
- **Files:**
  - `game/locations/kitchen/stations/counter.py` (`MouldStep`, the platter), `stations/counter_rules.py` (`ApproachRing`, `MouldScore`)
  - `scene.py`, `layout.py`, `progress.py`, `stations/base.py`, `art.py` (updated)
  - `tests/test_kitchen_steps.py`, `tests/test_kitchen_progress.py`, `tools/check_kitchen.py` (phase 09 check)
- **Screenshots:** `09_mould_ring.png`, `09_nigiri_done.png`, `09_map_pass.png`
- **Problems and fixes:**
  - **Fish used twice:** once the slice step used up the fish, the counter's own consume still took them too. Now the slice takes the fish and the finished counter only turns the slices into the nigiri.
  - **A press right on the edge:** 3.06 - 3.0 is 0.06000000000000005 in floating point, so a press exactly on the Perfect edge scored Great; the windows now allow a hair's breadth.
  - **The platter hidden behind the counter:** the counter is re-drawn over the player when he stands behind it, which would cover the platter too, so the platter is drawn again after it.
- **Numbers:** six presses on the beat give 3 stars; two rings left to run out, two pressed 0.2 s off and two 0.1 s off give 1 star, and with 3-star rice and slicing the nigiri comes out at 2 stars.

## Phase 10 — Stove: Gyudon (2026-11-14)

- **What was built:** the gyudon stove, three steps around one frying pan. Drag three slices of beef from the plate into the pan; each browns at its own pace and is flipped with a click when its ring reaches the gold, or it chars and flips itself. The sauce jug then slides in, and pouring it gives the biggest burst of steam so far. Next an egg hovers over the pan: press Space as the needle crosses the middle and it drops in, its white setting from clear to opaque. Last, the empty bowl fills with rice; drag the pan over it, hold until the tilt reaches the gold and let go, and everything slides along an arc into the bowl, which pops into the gyudon. "Gyudon complete!" follows, and the bowl waits steaming at the pass.
- **Techniques:**
  - **Browning by colour multiply:** every slice is the same raw picture multiplied by a colour worked out from its doneness: white (raw) to (150, 95, 70) by 0.85, then on towards (60, 40, 35) when charred. The side facing up browns at half the rate; the flip squashes the slice flat (scale y 1 → 0 → 1 over 0.25 s) and the seared side appears at the middle of it. The sauce then multiplies everything by a darker glaze.
  - **A doneness model per slice:** 0.22 a second. A flip in the gold zone (0.70–0.88) scores 3, at 0.55–0.70 or 0.88–0.95 it scores 2; at 1.0 the slice chars, flips itself, scores 1, puffs black smoke and fires `beef_charred`. The second side then cooks for 2 s. The step's stars are the three flips averaged.
  - **Sound that follows the state:** the sizzle loop's volume is the share of slices still cooking; the sauce makes it surge and die back over 1.5 s.
  - **An event spike:** the sauce hitting the pan bursts 60 steam-jet particles and 30 steam puffs, shakes the screen and fires `sauce_poured`, which the scene answers with a bloom flash.
  - **The egg white setting:** the white is an uneven pixel blob drawn in code (a circle whose edge is wobbled by three sine waves of random phase), tinted from clear blue at alpha 120 to opaque white over 2 s while tiny bubbles rise on it. A Perfect crack keeps the yolk round; a poor one smears it.
  - **Timing on a steady needle:** the needle crosses the bar at a constant speed, there and back in 1.1 s. Within 0.08 of the middle is Perfect, within 0.20 Great. The press is judged at the moment it happened, as with the mould's rings.
  - **Tilt and a Bézier arc:** holding the pan over the bowl tips it from level to full over 1.6 s (0.55–0.75 scores 3; past 0.90 the sauce splashes). On release the slices and the egg fly as one group along a quadratic Bézier curve with ease-in, shrinking into the bowl, and the bowl pops into the gyudon (scale 0.6 → 1.12 → 1.0) with glints.
  - **Pixel fire and heat haze:** the kama's cellular-automaton flame burns under the pan, and the shader's heat shimmer sits over the burner while it is lit.
- **Effect → brief category:** transformation (beef browning and charring, the egg white setting, ingredients into the finished bowl), steam and smoke (sizzle smoke, black smoke, the sauce explosion, steam at the pass), particles (oil spits, sauce drops, shell bits, bubbles), glow (bloom flash), heat (flames, heat haze), motion (flip squash, flying shell halves, the Bézier slide, the pop), sound (a sizzle that follows the pan, the crack, oil pops).
- **Files:**
  - `game/locations/kitchen/stations/gyudon.py`, `stations/gyudon_rules.py` (new)
  - `scene.py`, `layout.py`, `art.py`, `sounds.py`, `events.py` (updated)
  - `tests/test_kitchen_steps.py`, `tools/check_kitchen.py` (phase 10 check)
- **Screenshots:** `10_sear.png`, `10_egg.png`, `10_gyudon_done.png`, `10_map_pass.png`
- **Problems and fixes:**
  - **Rings that would overlap:** a ring drawn round each slice would run into its neighbours' rings, since the three slices lie close together, so each ring is a small gauge floating above its slice instead.
  - **Bowls that would change size:** the empty bowl, the bowl of rice and the gyudon are different heights (rice and toppings stick up), so scaling them all to one height would shrink the bowl as it filled. All three are scaled to one width and stand on the same base line.
  - **Pouring over the handle:** the pan's handle points right, so the bowl went to the left of the burner, where tipping the pan pours over its far lip.
  - **A pendulum needle is unfair:** a swinging needle is fastest through the middle, which would leave under two frames for a Perfect, so the needle moves at a steady speed.
  - **A late crack:** `egg_crack.wav` starts with almost half a second of silence, so the crack sounds late until the file is trimmed.
- **Numbers:** three flips in the gold, a dead-centre crack and a 0.65 tilt give 3 stars each and a 3-star gyudon, with Sunny Side Up. One flip late (0.92), one early (0.40) and one left to char give the sear 1 star; a crack 0.5 off and a 0.95 tilt (which splashes) give 1 each; with 3-star rice the gyudon comes out at 2 stars.

## Phase 11 — Stove: Golden Fried Rice and the rhythm engine (2026-11-14)

- **What was built:** the fried-rice stove, two steps around one pan. First the ingredients are dragged from a mixed-up tray into the pan in the order on the recipe card (oil, egg, rice, then the vegetables in any order); a wrong one bounces back with a "Hmm...". Then the pan is tossed to a taiko beat: markers slide to a line beside the pan and Space (or a click) tosses it. Good tosses turn the rice golden and Perfect ones throw up a flare of flame. The rice is tipped onto a plate, "Golden Fried Rice complete!" follows, and with all three dishes done the evening moves on to dusk.
- **Techniques:**
  - **One beat clock for sound and judging:** the clock only moves on when the game updates it. Each frame it hands out the beats whose time has come, and their drums are played then (`taiko_ka` for the 4-beat count-in, `taiko_don` for the 12 toss beats, at 100 BPM). Presses are judged against the same clock, so the drums and the windows cannot drift apart, and pausing the game pauses the beat.
  - **Judging at the moment of input:** a press is timed at the clock's time at the last update plus the real time since (capped at a frame), so it is judged when it happened rather than up to a frame late.
  - **Windows and combo:** within 0.06 s of a beat is Perfect (3), 0.12 s Great (2), 0.20 s Good (1); further off a press is ignored, and a beat left alone past 0.20 s is a Miss (0) and breaks the combo. The step's stars come from the mean value (2.6 or more 3 stars, 1.8 or more 2); hitting all twelve is a full combo and earns Golden Touch.
  - **No hit-stop during the beat:** the freeze-frame used elsewhere would steal time from the beat, so it is off for the toss.
  - **Colour progress to golden:** each beat adds 1.0, 0.8, 0.6 or 0 twelfths of "golden"; the rice is the same pixel picture multiplied by a colour lerped from (245, 240, 230) to (235, 185, 90), and golden sparkles come faster as it fills.
  - **Sprite to particles:** a vegetable dropped in the pan vanishes into 14 dice of its colour that bounce and settle, and diced cubes then show in the rice; the egg splats into scrambled bits the same way.
  - **The flare:** a Perfect throws additive flame particles and sparks off the far rim, flashes the bloom, shakes the screen 4 px, plays a burst of flame and turns the gas up for a moment; three Perfects in a row get a "Wok hei!".
  - **Toss physics:** each toss jerks the pan up 18 px over 0.12 s, and grains and dice arc up and bounce back down onto the pan's floor; a Miss spills a few grains over the rim.
- **Effect → brief category:** transformation (vegetables into dice, white rice to golden, ingredients to the plated dish), particles (dice, grains, flare, sparks, sparkles), glow (bloom flashes), heat (flames, heat haze), motion (pan jerks, markers, ingredients bouncing back, the plate popping), sound (drums on the beat, tosses, flame bursts).
- **Files:**
  - `game/locations/kitchen/rhythm.py`, `stations/fried_rice.py`, `stations/fried_rice_rules.py` (new)
  - `scene.py`, `layout.py`, `art.py`, `sounds.py`, `stations/base.py` (updated)
  - `tests/test_kitchen_rhythm.py` (new), `tests/test_kitchen_steps.py`, `tools/check_kitchen.py` (phase 11 check)
- **Screenshots:** `11_add.png`, `11_toss_flare.png`, `11_fried_done.png`, `11_map_pass.png`
- **Problems and fixes:**
  - **Combo order:** a press could arrive after a beat had passed but before the frame that marks it missed; the press now counts any beats it skipped as missed first, so the combo always breaks in order.
  - **Floating-point edges:** a drum can be triggered a hair (10^-15 s) before its beat because the clock allows a tiny tolerance at the edges, so the check accepts that.
  - **A very quiet count-in:** `taiko_ka.wav` peaks at only 3 % of full volume, so the count-in clicks are faint even at the highest setting until the file is louder.
- **Numbers:** a full combo of Perfects gives 3 stars and fully golden rice; with one wrong ingredient (2 stars) and 3-star rice the fried rice comes out at 3 stars. Four Perfects, four Greats, two Goods and two misses give 22/12 = 1.83, 2 stars.

## Phase 12 — Parents (2026-11-15)

- **What was built:** Mum and Dad sit on the two cushions at the dining table and breathe. They react to what happens in the kitchen: a heart from each on arriving, a note now and then for a three-star step, hearts and cheering for a finished dish, the kama's "Just a little peek?" temptations, a cough at charred beef, a hungry look when nothing has happened for a while. Holding E near the table opens a hint for the current stage, in the speaker's own voice. Finishing the three dishes now leads straight to serving (the dusk and lanterns were dropped).
- **Techniques:**
  - **Event-driven reactions (the observer pattern):** the parents subscribe to the kitchen's event bus (`lid_bait`, `beef_charred`, `dish_completed`...). The stations only announce what happened; the temptation and cough bubbles they used to draw were removed, and no station code had to learn about the parents.
  - **Animalese voices:** each parent's lines are typed out with blips from the shared voice library at their own pitch (Mum 1.15, Dad 0.95), every second letter, as the dialogue box does.
  - **Speech-bubble UI:** a rounded bubble with a tail, wrapped once before it types so words never jump lines, popping in (scale 0 → 1.1 → 1 over 0.2 s) and fading out; drawn after the room's shaders, so the grade and the blur behind a panel never dim it. While a panel is open, lines appear as a small named bubble at its corner, "heard from the table".
  - **Sprite-sheet slicing:** the 3 × 2 sheets (idle, eat, happy by two frames) are cut and cropped to one shared box, so the body stays put between frames and the seat line never moves; the shared NPC class gives the footprint, the breathing bob and the reach.
  - **Depth with several figures:** the player and the parents are drawn back to front, each followed by the furniture in front of them, so the table covers the parents' laps as it covers the player.
- **Effect → brief category:** motion (breathing, pop-in bubbles and emotes), sound (Animalese voices, the cough), animated UI (typing bubbles, emotes).
- **Files:**
  - `game/locations/kitchen/story.py`, `bubbles.py`, `parents.py` (new)
  - `scene.py`, `progress.py`, `art.py`, `stations/kama.py`, `stations/gyudon.py`, `dev/run_kitchen.py` (updated)
  - `tests/test_kitchen_story.py` (new), `tests/test_kitchen_progress.py`, `tools/check_kitchen.py` (phase 12 check)
- **Screenshots:** `12_parents.png`, `12_hint_dialogue.png`, `12_table_bubble.png`
- **Problems and fixes:**
  - **Lines with nobody to say them:** the kama and the gyudon drew their own stand-in bubbles; once the parents existed these were removed, so each line is said once, by the right parent.
  - **A drifting body:** trimming each frame to its own picture would shift the body whenever an arm moved, so all six frames are cropped to the same box.
  - **Progress lost by walking out:** the kitchen's progress lives in the scene, and the front door builds a new kitchen each time, so leaving mid-evening would have thrown it away. Once cooking has started the door stays shut instead, and the parents call the player back with a different joke each try ("If you go out now, I'm eating the soy sauce. Straight from the bottle.").
- **Numbers:** the greeting fires 1.5 s after arriving, emotes last 1.5 s, a bubble stays 2.5 s after its line has typed out, a three-star step gets a note half the time, and the hungry look comes after 30–45 s with nothing happening.

## Phase 15 — Serving, feast and scorecard (2026-11-15)

- **What was built:** the evening's payoff. With the three dishes cooked, the player picks them up from the pass on a tray held over their head and carries it to the table. Holding E there starts the meal, which plays by itself: the dishes pop onto the table, "Itadakimasu!", then for each dish the camera pans over, the parents eat, its stars pop up one by one with rising dings, a parent reacts to how good it is, hearts rise and the Happiness meter fills. After "Gochisōsama deshita!" the scorecard shows each dish's stars and the Happiness, stamps the Feast Rank on with a thump and turns over the four hidden badges, and Finish, which ends the game.
- **Techniques:**
  - **The dining experience as the reward:** every result from the evening is played back to the player in a short scene instead of a table of numbers; the reactions are chosen by each dish's stars, so a burnt gyudon gets Dad's "Crispy edges! I, uh, like it crispy."
  - **A camera tour:** the camera eases in to the table (zoom 1.0 → 1.4 over 0.8 s, smoothstep) and pans to each dish in 0.6 s, by tweening the target and the zoom of the room's camera.
  - **Staged reveals:** stars popping in one at a time with dings at 1.0 / 1.12 / 1.26 speed, a meter filling a segment every 0.25 s with a sparkle, the rank stamp falling from twice its size (accelerating, then a 6 px shake, a dust puff and a fanfare), badges turning over by scaling x from 0 to 1, 0.2 s apart, with a shine sweeping across the earned ones.
  - **A timeline of cues:** the meal is a list of beats, each with timed cues; F8 fires a beat's remaining cues at once, so skipping keeps every result.
  - **Variable rewards:** the four badges stay hidden as "???" with a hint until earned; the game is played once through, so a missed badge is a reason to play the whole game again.
  - **Carrying with depth:** the tray is drawn as part of the player, anchored to the boots and the sprite's height rather than the walking bob, so furniture in front of the player covers it too; the hot dishes on it steam.
- **Effect → brief category:** animated transitions (camera tour, pops, the stamp drop, badge flips), particles (petals, hearts, sparkles, steam, dust), sound (dings rising in pitch, the dish jingle, the stamp and fanfare), UI (the meter and the scorecard).
- **Files:**
  - `game/locations/kitchen/feast.py`, `scorecard.py` (new)
  - `scene.py`, `progress.py`, `camera.py`, `presenter.py`, `banner.py`, `sounds.py`, `art.py`, `dev/run_kitchen.py` (updated)
  - `tests/test_kitchen_progress.py`, `tools/check_kitchen.py` (phase 15 check)
- **Screenshots:** `15_tray.png`, `15_itadakimasu.png`, `15_tasting.png`, `15_scorecard.png`
- **Problems and fixes:**
  - **Badges never earned on a skipped evening:** the presenter's shortcuts used to record one made-up step per station, which matches no badge rule; they now record every real step, so the presenter run shows all four badges.
  - **Two sounds for one banner:** the shared banner plays an item chime, which would clash with the dish jingle, so the kitchen's banner plays only the jingle.
  - **Dishes under the table:** the table is redrawn over anyone behind it, which would cover the dishes on it, so the dishes are drawn again after it.
- **Numbers:** rice 3 with nigiri, gyudon and fried rice at 2 stars each gives Happiness 6/9, a Hearty Dinner; three-star everything gives 9/9, Legendary Feast and all four badges. The meal takes about 33 s.
