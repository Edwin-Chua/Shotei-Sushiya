# Scene 4 — The Homecoming Feast (Kitchen)

**Project:** Shōtei Sushiya
**Scene:** Kitchen preparation and family feast — the game's finale
**Ownership:** Member 4
**Status:** Approved design. Nothing in this document is implemented yet; the build order is in [phases/](phases/).
**Architecture reference:** [Project Structure & Architecture Guide](../project_structure.md) · [Agent ground rules](README.md#agent-ground-rules-every-phase)
**Inputs:** storyboard sketches and `flow.txt` in `kitchen_storyboard/`, background `assets/backgrounds/kitchen.jpg`, sprites in `assets/items/kitchen/`.

---

## 1. Purpose and scope

Scene 4 closes the adventure. The player comes home from the islands with the ingredients collected in Scenes 2 and 3, cooks the three dishes the family letter asked for — **Nigiri Sushi, Gyudon and Golden Fried Rice** — and serves them to their parents.

The scene is a cosy cooking game: **Cooking Mama–style close-up minigames inside a Stardew-style walkable kitchen**. Every action gets visible and audible feedback, and the special effects carry the story: steam and heat while cooking, an afternoon that turns into a lantern-lit evening, and a celebratory family dinner at the end.

**In scope:** walkable kitchen, five station visits containing twelve scored cooking steps, parents as interactive NPCs, lantern lighting, serving, the feast, a scorecard, credits, and presenter tools for the peer demo.

**Out of scope:** disk saves, extra recipes, customers, and changes to other members' scenes beyond the agreed navigation hook (§15.4).

## 2. Coursework alignment

The brief asks for interactive scenes built with Python Arcade that integrate generated assets (backgrounds, sprites, textures, animation, particle effects, music, sound effects, voices). It also asks for special effects triggered by user interaction or events — food transformation, steam or smoke, glowing, particles, lighting, sound, animated transitions — that contribute meaningfully to the dining experience.

| Rubric (CLO3 — Solution) | Marks | Where this scene answers it |
| --- | :---: | --- |
| Interactive digital artefact: environment, concepts/logic/mechanics, asset integration, scene integration | 20 | §4, §5, §7–§11, §14, §15 |
| Audio and visual special effects: effect applications, peers' evaluation through the artefact demo | 20 | §12, §6 presenter keys, Phase 20 demo script |

The full mapping is in §17.

## 3. Narrative and storyboard

| # | Story beat (`flow.txt`) | Sketch | In game |
| :-: | --- | --- | --- |
| 1 | Returns to the main island and steps into the restaurant | `architecture.jpg` | Intro (§11.1) |
| 2 | Adds rice to the kama and lets it cook | `cook rice.jpg` | Kama visit: Pour, Heat rhyme, Rest (§7.1) |
| 3 | Transfers the rice into the hangiri | `transfer rice.jpg` | Hangiri visit: Scoop and split (§7.2) |
| 4 | Fans the rice to a sticky texture | `fan rice.jpg` | Hangiri visit: Season and fan (§7.2) |
| 5 | The rice is ready to use | `rice ready to use.jpg` | "Rice Ready!" moment (§7.2) |
| 6 | Slices fish into sashimi | `slice fish.jpg` | Counter visit: Slice (§7.3) |
| 7 | Moulds nigiri over rice | `make nigiri.jpg` | Counter visit: Mould (§7.4) |
| 8 | Browns beef in a hot pan | `grill beef.jpg` | Stove visit: Sear and simmer (§7.5) |
| 9 | Cracks an egg into the pan | `add egg.jpg` | Stove visit: Crack the egg (§7.5) |
| 10 | Slides beef and egg over rice | `make_gyudon.jpg` | Stove visit: Slide (§7.5) |
| 11 | Tosses egg, vegetables and rice into fried rice | `cook fried rice.jpg` | Stove visit: Add in order, Toss (§7.6) |
| 12 | Serves the dishes to the parents | `ready to serve.jpg` | Lanterns, serving and feast (§11.3) |

**Story additions agreed in design**

- The parents are already seated when the player arrives; they came while the player was island-hopping.
- The kama follows the traditional rhyme *"Hajime choro-choro, naka pappa, akago naitemo futa toruna"*: start with a gentle flame, then let it roar, and never lift the lid, even if the baby cries.
- Sushi rice is seasoned with vinegar and fanned down to *hitohada* (skin-warm). Plain rice goes into the ohitsu to stay warm for gyudon and fried rice.
- The day moves towards evening as dishes are finished. The player lights the lanterns before serving.
- The meal opens with "Itadakimasu!" and closes with "Gochisōsama deshita!".

The player may be **Shōtei** (female) or **Iketei** (male, the game's default). Every line uses the chosen name and pronouns (§10.1).

## 4. Environment and layout

### 4.1 Areas (`kitchen.jpg`)

| Area | Painted feature | Role |
| --- | --- | --- |
| Entrance | Bottom-left veranda, ramp, red lantern on a post | Intro arrival; lantern switch at dusk |
| Rice Station | Back-left: iron kama pots and hangiri tubs on raised platforms | Kama and Hangiri visits |
| Stove row | Back-right: four-burner range with floor mats | Left burners: Gyudon. Right burners: Fried Rice |
| Cutting counter | Long diagonal counter with board, knife, plates at the right end | Counter visit; the plate end is the **pass** where finished dishes wait |
| Dining area | Low table, two cushions, folding screen | Parents' seats, serving, feast |
| Outside | Garden, pond, sea, neighbouring houses | Not walkable. Sunbeams, lantern glow and ambience bring it to life |

### 4.2 Camera, scale and depth

- The background is cover-cropped onto the 1920×1080 canvas like the other locations (scale 0.703, about 7 px trimmed at each side). The whole room fits on screen, so the camera stays fixed while walking.
- The camera only moves for transitions: zooming into a station (§7.7), the intro, and the feast tour.
- The player is drawn at **1.5×** (about 130 px tall instead of 86 px) so they match the furniture. Pixel art is always scaled with nearest-neighbour sampling.
- **Walkable area:** the wooden floor and entrance ramp, defined by a polygon outline JSON. Furniture is blocked by obstacle rectangles edited with F4 — the same system as Scene 1.
- **Depth:** furniture the player can walk behind is cut out of the painting at load time and drawn over the player whenever he stands behind it. That covers the counter, table, screen, posts, tubs and jars (`depth.py`, outlines in `layout.py`). The farm sorts against one horizontal ground line per object, which is wrong for furniture painted on the diagonal: at the cutting board the player would count as behind the counter. So each kitchen piece sorts against a front *line* that follows its angled base.

### 4.3 Map coordinates (starting estimates)

Canvas coordinates (x, y up), accurate to about ±40 px. Phase 01 verifies and corrects them in `layout.py`.
Formula used: `canvas_x = img_x × 0.703125 − 7.5`, `canvas_y = 1080 − img_y × 0.703125`, where `img` is a pixel of `kitchen.jpg` (2752×1536).

| Point | Canvas (x, y) |
| --- | --- |
| Entrance — outside spawn / inside | (215, 306) / (457, 500) |
| Kama — map anchor / stand spot | (815, 809) / (912, 654) |
| Hangiri — anchor / stand | (689, 703) / (670, 558) |
| Counter (board) — anchor / stand | (1202, 577) / (1086, 490) |
| Stove-left (Gyudon) — anchor / stand | (1299, 790) / (1299, 635) |
| Stove-right (Fried Rice) — anchor / stand | (1473, 790) / (1473, 635) |
| Pass (finished dishes) — anchor / stand | (1362, 456) / (1270, 345) |
| Table centre / serve stand | (912, 345) / (766, 499) |
| Dish spots on the table | (844, 383), (912, 345), (979, 306) |
| Parent seats (Mum, Dad) | (1018, 451), (1096, 388) |
| Lanterns | entrance post (341, 388); left wall (55, 654); back wall (710, 949), (1020, 949), (1129, 949); neighbour houses (510, 993), (1755, 945) |
| Left shoji windows (sunbeam source) | x 254–394, y 654–790 |

## 5. Experience flow

### 5.1 Pillars

1. **Cosy, never punishing.** There is no game-over. Mistakes are visible and funny, never fatal.
2. **Every action answered.** Each input gets motion, particles and sound within 100 ms.
3. **Pixel-consistent.** Effects are drawn as chunky pixels in the art's palette — no smooth blobs over pixel art.
4. **Effects tell the story.** Heat, steam, light and music respond to what the player does and to the time of day.
5. **Authentic flavour.** Real Japanese technique and dining customs, each explained in one line.
6. **Demo-ready.** Any part can be reached in seconds, and every effect can be switched off and on live.

### 5.2 Stage flow

```text
INTRO ─► RICE: Kama ─► RICE: Hangiri ─► "Rice Ready!"
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    ▼                         ▼                         ▼
             Counter: Nigiri        Stove-left: Gyudon      Stove-right: Fried Rice
                    └──────────── any order, all three ─────────────────┘
                                              │
DUSK: light the lanterns ─► SERVE: tray to the table ─► FEAST ─► SCORECARD
                                                                   │      │
                                                           Play again   Finish ─► Credits ─► Title
```

Stage names used in code: `intro`, `rice_kama`, `rice_hangiri`, `dishes`, `dusk`, `serve`, `feast`, `scorecard`.

- Only the stations of the current stage glow and accept Hold E. Finished stations go quiet and cannot be replayed; Play again covers replay.
- The parents can be talked to for hints in every stage from `rice_kama` to `serve`.
- A first playthrough takes 6–8 minutes (§8.5).

### 5.3 Station visits

| Visit | Map spot | Scored steps | Panel backdrop | Time |
| --- | --- | --- | --- | :-: |
| Kama | Rice Station | `kama_pour`, `kama_heat`, `kama_rest` | `closeup_rice` | ~35 s |
| Hangiri | Rice Station | `hangiri_split`, `hangiri_season` | `closeup_rice` | ~30 s |
| Counter | Cutting counter | `counter_slice`, `counter_mould` | `closeup_counter` | ~45 s |
| Stove-left | Stove row | `gyudon_sear`, `gyudon_egg`, `gyudon_slide` | `closeup_stove` | ~35 s |
| Stove-right | Stove row | `fried_add`, `fried_toss`, `fried_plate` | `closeup_stove` | ~35 s |

### 5.4 Events

Stations and sequences publish events; parents, HUD, lighting, audio and presenter tools subscribe to them (observer pattern). Each phase can then add behaviour without editing the stations.

| Event | Data | Emitted when |
| --- | --- | --- |
| `stage_changed` | stage | the stage machine moves on |
| `station_opened` / `station_closed` | station | a panel opens / closes |
| `step_started` / `step_finished` | station, step, result | a step begins / ends |
| `perfect` | station, step, kind | any Perfect judgement |
| `lid_bait` | which (1 or 2) | a kama rest temptation moment |
| `lid_lifted_early` | — | the player lifts the lid during the rest |
| `rice_cooked` / `rice_ready` | — | kama visit done / hangiri visit done |
| `beef_charred` | slice | a beef slice burns |
| `rhythm_started` / `rhythm_finished` | — | the fried-rice toss begins / ends |
| `dish_completed` | dish, stars | a dish is finished |
| `time_of_day_changed` | key | the lighting arc moves (§12.4) |
| `lanterns_lit` | — | the lantern cascade finishes |
| `feast_started` / `dish_tasted` / `feast_finished` | — / dish, stars / rank, badges | feast sequence beats |

## 6. Controls

| Context | Input | Action |
| --- | --- | --- |
| Kitchen | WASD | Walk (Space still hops, as in the other scenes) |
| | Hold E | Use a station, talk to the parents, light the lanterns, pick up and serve the tray |
| | Tab / I | Ingredient checklist (shared document) |
| | Esc | Pause (also inside panels) |
| Panels | Mouse drag | Scoop, place, slice (swipe), slide |
| | Mouse hold | Pour water or vinegar, tilt the pan |
| | Mouse click | Flip beef, pick an ingredient |
| | Space | Timing presses (mould, egg, toss), finish fanning |
| | A / D or ← / → | Gas knob, fan strokes |
| | Mouse wheel | Gas knob (alternative) |
| Dialogue | Enter | Continue (shared `DialogueBox`) |
| Presenter | F1–F9 | See [README](README.md#presenter-and-debug-keys-kitchen-only) |

## 7. Stations and minigames

Panel positions are given as a percentage of the panel's inner area (x from the left, y from the bottom).

### 7.1 Kama — "Choro-choro, pappa"

**Layout:** gas burner with the kama at (40 %, 45 %); rice sack (`assets/items/plant/rice.png`) at (14 %, 35 %); water jug at (74 %, 62 %); a vertical knuckle gauge (finger silhouette with a knuckle mark) at (58 %, 45 %); gas knob on the burner front at (40 %, 12 %); rhyme banner across the top.

**Step 1 — `kama_pour`**
- Drag the scoop from the sack into the kama mouth twice (two cups). Each drop pours about 40 grain particles that bounce off the rim and settle, and the rice level inside rises. Not scored; it teaches dragging.
- Hold the mouse on the jug (or hold Space): water pours in a stream, ripples spread on the surface inside the pot, and the gauge rises at 25 %/s. Release to stop.
- Target: the knuckle mark at 62 % (water one knuckle above the rice, the traditional measure).
- Score by `|level − 62|`: ≤ 3 → 3★, ≤ 8 → 2★, otherwise 1★. The pour stops itself at 100 % (1★).

**Step 2 — `kama_heat`**
- The lid drops on (thunk). The player controls the flame level `flame` ∈ [0, 1]:
  - A/D or ←/→ change it by ±0.8 per second.
  - The mouse wheel changes it by ±0.1 per notch.
  - The knob can also be dragged.
- A 20-second timeline strip shows the target band and a moving playhead. The banner shows the rhyme line in romaji with English underneath.

  | Time | Band | Banner |
  | --- | --- | --- |
  | 0–6 s | 0.15–0.40 | *Hajime choro-choro* — start with a gentle flame |
  | 6–15 s | 0.70–0.95 | *Naka pappa* — then let it roar |
  | 15–20 s | 0.00–0.05 | *Akago naitemo futa toruna* — turn it off, never lift the lid |

- Boil model: `boil += (flame − boil) × 0.6 × dt`.
- Score = fraction of time inside the band: ≥ 0.80 → 3★, ≥ 0.55 → 2★, otherwise 1★.
- **Boil-over:** either of these spills foam over the rim, which hisses on the burner, and caps this step at 2★:
  - `flame > 0.95` for a total of 2 s in the roar phase
  - `boil > 0.6` for 2 s in the gentle phase
- **Visual response:**
  - flame size ∝ `flame`
  - steam emission ∝ `boil`
  - the lid rattles when `boil > 0.75`, with jitter ∝ `boil`
  - heat-haze strength ∝ `boil`

**Step 3 — `kama_rest`**
- The flame is off and an 8-second countdown ring runs.
- At 2.5 s and 5.5 s the lid rattles hard, a parent tempts the player (`lid_bait`), and a flashing **[E] Lift lid?** prompt shows for 1.5 s.
- Pressing E at any time during the rest:
  - steam whooshes out
  - `lid_lifted_early` fires
  - 1★, with "A little hard in the middle…"
- Waiting gives 3★.
- At the end the lid lifts and slides aside: a big steam reveal burst, a bloom flash, and the rice art turns into glossy cooked rice with glints. `rice_cooked` fires.

**Sounds:**
- `rice_pour`
- `water_pouring.mp3` (existing)
- `gas_ignite` on the first knob turn
- `boil_loop`, with volume ∝ `boil`
- `lid_rattle`
- `steam_hiss`
- `wood_thunk` when the lid is placed
- `star_ding`

**Assets:**
- Existing: `kama.png`, `plant/rice.png`.
- New: `kama_open`, `kama_lid`, the `closeup_rice` backdrop.
- Nice to have: `rice_scoop`, `water_jug`. The gas flames are simulated in code (a pixel fire), so no flame art is needed.

**Inventory:** `processed_rice −1` when the visit ends.

### 7.2 Hangiri — sushi rice and plain rice

**Layout:**
- Kama (open, cooked rice) on the burner at (40 %, 45 %).
- Hangiri at (75 %, 30 %); ohitsu, open, at (78 %, 66 %).
- Counters above them: "Sushi rice 0/3" and "Plain rice 0/2".
- Vinegar bottle at (60 %, 72 %).
- Step 2 adds the uchiwa (right side) and a thermometer at (88 %, 40 %).

**Step 1 — `hangiri_split`**
- Drag from the kama with the shamoji. A clump of rice attaches to the paddle and trails steam while it is carried. Release over a container to drop it, which gives a landing puff and a scoop sound.
- The target is 3 scoops into the hangiri (sushi rice) and 2 into the ohitsu (plain rice). A full container refuses extra scoops: it shakes and shows "Full!".
- If the paddle moves faster than 1600 px/s while carrying rice:
  - the clump drops on the way and the grains scatter
  - +1 spill, and the player scoops again
- When the ohitsu reaches 2/2, its lid drops on (thunk) and a wisp of steam escapes.
- Score by spills: 0 → 3★, 1–2 → 2★, 3 or more → 1★.

**Step 2 — `hangiri_season`**
- **Vinegar:** hold the mouse on the bottle. It tilts and pours a shimmering stream while a gauge rises at 30 %/s.
  - Release inside 45–60 % → 3.
  - Release within 10 % of that zone → 2.
  - Otherwise → 1.
- **Fan:** alternate A and D (or ← and →).
  - A stroke counts only if it uses a different key from the previous one.
  - Each valid stroke cools the rice by 1.6 °C.
  - Strokes less than 0.18 s apart are *frantic*: they cool by 3.2 °C and dry the rice.
  - The rice starts at 70 °C. The target band is 30–38 °C, labelled "hitohada — skin-warm".
  - Press Space when it is ready; the step finishes on its own after 15 s.
- **Fan score:**
  - final temperature in the band and at least 70 % of strokes steady (0.25–0.5 s apart) → 3
  - in the band, or within 3 °C of it → 2
  - otherwise → 1
- Step stars = `round_half_up(mean(vinegar, fan))`.
- **Gloss meter** = share of steady strokes. At 0.8 or higher, a glint sweeps across the rice.

**Rice Ready!**
- A "Rice Ready!" banner appears with the hangiri icon.
- The HUD rice line appears: `Sushi rice ✓ · Plain rice ●●`.
- `rice_ready` fires.
- On the map, the hangiri shows a steaming rice mound.

**Sounds:**
- `rice_scoop`
- `wood_thunk`
- the existing `water_pouring.mp3`, cut to 0.8 s for the vinegar
- `fan_whoosh`, with playback speed following the stroke rate
- a soft `steam_hiss`
- jingle J1

**Assets:**
- Existing: `hangiri.png`, `ohitsu.png`.
- New: `shamoji`, `uchiwa`, `vinegar_bottle`, `ohitsu_open`, `ohitsu_lid`.

**Inventory:** `hangiri_cooled_rice = True`.

### 7.3 Cutting counter — Slice

**Layout:** the `closeup_counter` backdrop already contains an empty cutting board. A fish block sits on the board (about 360 px wide), finished slices go on plates along the bottom, and a knife sprite is the cursor.

**Whole fish first (added 2026-11-14):** each fish arrives whole, as caught in the fishing scene. Two cuts take off the head and the tail and one runs along its back; the body then becomes the block, which is sliced as below. The fillet cuts are judged like the block's lines.

**Step — `counter_slice`** — three blocks in a row:

| Block | Lines | Twist |
| --- | :-: | --- |
| Salmon | 3 | All lines visible, relaxed |
| Red tuna | 3 | Lines appear one at a time |
| White tuna | 4 | Lines appear one at a time, like the red tuna's, with more of them (no timer) |

- **Lines:** evenly spaced between 20 % and 80 % of the block length, tilted 12–18° from vertical, extending 12 px past the block edges, dashed and pulsing.
- **Judging a swipe:** press, drag, release. The stroke is matched to the nearest visible uncut line.
  - It must cover at least 80 % of the line's length.
  - The mean perpendicular distance from the line sets the grade:
    - ≤ 8 px → Perfect (3)
    - ≤ 18 px → Great (2)
    - ≤ 30 px → Good (1)
  - Anything else is a Miss: "Try again", and the line stays.
- Step stars = `round_half_up(mean(line scores))`, minus 1 if there were 3 or more misses (minimum 1).
- **On a cut:**
  - the knife leaves a slash trail along the real mouse path
  - the block splits at the line, and the pieces slide 6–10 px apart
  - 8–12 juice droplets in the fish colour
  - a thunk sound
  - a 3 px screen shake for 0.12 s
- **On a Perfect cut:** additionally a 50 ms hit-stop, a glint, and a "Perfect!" pop.
- **When a block is fully cut:** it crossfades over 0.4 s into the `*_slices.png` art with glints, then the next block slides in from the right.
- **Sounds:** `knife_slice`, `star_ding`.
- **Assets:**
  - Existing: `salmon_slices.png`, `red_tuna_slices.png`, `white_tuna_slices.png`.
  - New: `salmon_block`, `red_tuna_block`, `white_tuna_block`, `knife`, the `closeup_counter` backdrop.
- **Inventory:** `salmon −1`, `red_tuna −1`, `white_tuna −1`, `sashimi_slices = 3`.

### 7.4 Cutting counter — Mould

**Layout:** a hangiri icon (rice source) at the top-left, the work spot in the centre, three plates of slices along the bottom, and the geta board on the right.

**Step — `counter_mould`** — for each piece (salmon, then red tuna, then white tuna):

1. A rice ball pops in. It is drawn in code: a white oval with grain pixels.
2. An approach ring shrinks onto the ball. It takes 1.2 s for piece 1, 1.0 s for piece 2 and 0.85 s for piece 3. Press Space or click as the ring meets the ball:
   - within ±0.06 s → Perfect (3)
   - within ±0.13 s → Great (2)
   - otherwise → Good (1)
   - no press within 0.2 s after the ring passes → Good
3. A second ring for pressing the topping on, judged the same way.
4. Drag the matching slice onto the rice; it snaps within 40 px. The piece squashes and stretches, turns into `<fish>_sushi.png` with glints, and slides onto the geta.

- Step stars = `round_half_up(mean of the six presses)`.
- **Nigiri complete:**
  - the geta platter (composited from the board and three sushi sprites) is shown
  - a dish banner reads "Nigiri Sushi complete!" with stars
  - `dish_completed` fires
  - the platter appears at the pass on the map with a soft sparkle (no steam — sushi is served cool)
- **Sounds:** `rice_press`, `plate_place`, `star_ding`, jingle J1.
- **Assets:**
  - Existing: `salmon_sushi.png`, `red_tuna_sushi.png`, `white_tuna_sushi.png`.
  - New: `sushi_geta`.
- **Inventory:** `sashimi_slices = 0`, `dish_nigiri_sushi += 1`, and the sushi rice is used.

### 7.5 Stove — Gyudon

**Layout:** the `closeup_stove` backdrop, with `frying_pan_empty` on the central burner. The raw beef plate (the existing `beef_slice.png` pile) is on the left. The sauce jug appears on the right later; the egg appears above the pan in step 2 and the rice bowl at the bottom-right in step 3.

**Step 1 — `gyudon_sear`**
- Drag 3 single raw slices into three spots in the pan. Each landing makes a sizzle burst.
- Doneness `d` rises by 0.22 per second. A ring around each slice shows `d`, with a green zone at 0.70–0.88 (gauges and bars use green for the best range, yellow for the next and red for too far).
- Click a slice to flip it:
  - inside the green zone → 3
  - 0.55–0.70 or 0.88–0.95 → 2
  - otherwise → 1
- If `d` reaches 1.0 before the flip, the slice is **charred**:
  - it flips automatically and scores 1
  - it turns a dark tint and gives off black smoke
  - `beef_charred` fires
- After a flip, the second side browns automatically in 2 s.
- Then click the sauce jug: it pours, there is a big steam explosion, and the sizzle surges before settling into simmer bubbles.
- Step stars = `round_half_up(mean of the three flips)`.

**Step 2 — `gyudon_egg`**
- A needle swings across a bar with a 1.1 s period. Press Space:
  - offset ≤ 0.08 → Perfect (3), yolk intact
  - ≤ 0.20 → Great (2), intact
  - otherwise → Good (1), broken yolk
- The shell halves fly apart with fragments, the egg lands, and the white sets from clear to white over 2 s.

**Step 3 — `gyudon_slide`**
- An empty bowl appears, then fills with ohitsu rice (steam puff).
- Drag the pan's handle over the bowl and hold to tilt; the tilt goes from 0 to 1 over 1.6 s. Release:
  - 0.55–0.75 → 3
  - 0.40–0.55 or 0.75–0.90 → 2
  - otherwise → 1
  - above 0.90 also splashes sauce
- The contents slide along an arc into the bowl, there is a steam puff, and `gyudon.png` pops in.

**Dish complete:** "Gyudon complete!" banner and `dish_completed`.

**Sounds:**
- `sizzle_burst`, `sizzle_loop`
- `oil_pop` (nice to have)
- `steam_hiss`, `egg_crack`, `plate_place`
- jingle J1
- Dad's cough bubble when a slice chars

**Assets:**
- Existing: `gyudon.png`, `beef_slice.png`, `animal/egg.png`.
- New:
  - `frying_pan_empty`, `beef_slice_raw`
  - `sauce_jug`, `eggshell_halves`
  - `bowl_empty`, `bowl_rice`
  - the `closeup_stove` backdrop

**Inventory:** `beef −1`, `eggs −1`, one plain-rice portion, `dish_gyudon += 1`.

### 7.6 Stove — Golden Fried Rice

**Layout:** `closeup_stove`, with `pan.png` (with its spatula) on the burner. A recipe card is on the left. The ingredient tray along the bottom holds:
- oil (`vinegar_bottle` tinted golden)
- egg (`egg.png`)
- a bowl of plain rice (`bowl_rice`)
- carrot, onion and corn (the farm icons)

**Step 1 — `fried_add`**
- Drag the ingredients in order: oil → egg → rice → vegetables. The three vegetables can go in any order among themselves.
- **Correct item:** the oil, egg and rice fly over the pan and are poured in, as the gyudon's sauce jug is. Nothing else can be picked up until the pour has finished.
  - oil: the bottle tips and a golden stream pours, with a shimmer of light and smoke
  - egg: it shakes over the pan and cracks; the two halves of the shell fly apart (as in `gyudon_egg`) and the egg drops in with a splat and scrambled bits
  - rice: the bowl tips and a stream of grains pours while the mound of rice in the pan fills up
  - each vegetable: not poured; it drops straight in and bursts into diced cubes of its colour
- **Wrong item:** it bounces back with "Hmm…" and +1 mistake.
- Score: 0 mistakes → 3, 1 → 2, 2 or more → 1.

**Step 2 — `fried_toss`**
- **Timing:**
  - 100 BPM, a 4-beat count-in, then 12 toss beats.
  - Markers slide to a hit line with a 1.2 s lead.
  - Press Space or click: ±0.06 s → Perfect (3), ±0.12 s → Great (2), ±0.20 s → Good (1), otherwise Miss (0).
- **On a hit:** the pan jerks up, and rice and vegetables arc out and land back in.
  - **On a Perfect:** a flame flare (sparks, additive glow, bloom flash, 4 px shake), sometimes with a "Wok hei!" pop.
  - **On a Miss:** a few grains spill out.
- **Combo:** a counter tracks the streak.
- **Golden progress:**
  - each beat adds 1.0 / 0.8 / 0.6 / 0 (Perfect / Great / Good / Miss) divided by 12
  - the rice tint lerps from white (245, 240, 230) to golden (235, 185, 90)
  - golden sparkles increase with progress
- **Step stars** from the mean hit value: ≥ 2.6 → 3, ≥ 1.8 → 2, otherwise 1.
- **Rhythm rules:**
  - no hit-stop during this step
  - the beat is played from drum one-shots on the game clock (count-in: `taiko_ka`; beats: `taiko_don`)
  - music ducks to 30 %

**Step 3 — `fried_plate`**
- Drag the pan over the plate on the left worktop. While it is over the plate and the mouse is held, it tips; let go when the tilt is in the green (the same tilt rules as `gyudon_slide`).
- Let go anywhere else and the pan goes back on the burner.
- The rice flies onto the plate and `fried_rice.png` pops in with a golden glow. Tipped too far, the rice splashes. Banner: "Golden Fried Rice complete!".

**Sounds:**
- `sizzle_burst`, `sizzle_loop`
- `egg_crack`, `pan_toss`, `flame_burst`
- `taiko_ka`, `taiko_don`
- `star_ding`, jingle J1

**Assets:**
- Existing: `pan.png`, `fried_rice.png`, `egg.png`, and the `carrot`, `onion` and `corn` icons.
- New, already listed for other stations: `vinegar_bottle`, `bowl_rice`.
- Nice to have: `wok`. The burner flames use the same code-simulated pixel fire as the kama.

**Inventory:** `eggs −1`, `carrot −1`, `onion −1`, `corn −1`, one plain-rice portion, `dish_fried_rice += 1`.

### 7.7 Common panel behaviour

- **Enter:**
  1. Hold E at a glowing station.
  2. The camera zooms from 1.0 to 1.8 onto the station's map anchor over 0.45 s (ease in-out), while the kitchen blurs and darkens.
  3. The panel scales from 0.92 to 1.0 and fades in over 0.25 s.
  4. Input is ignored during transitions.
- **Panel layout:**
  - the frame matches the game's wood-and-parchment UI
  - the close-up backdrop fills the inner area
  - a header shows the station name, the step name and step dots
  - a one-line instruction sits at the bottom
- **Ghost demo:** for the first 2 s of each step (or until the first input), a pixel hand cursor acts out the gesture, or a key icon pulses.
- **Result beat:** when a step ends, its stars appear one by one with rising dings and a "Good / Great / Perfect" pop, over about 0.8 s.
- **Station summary:** after the last step, all of the visit's step stars are shown for 1.5 s, then the panel exits (reverse transition, 0.35 s).
- **Pause and exit rules:**
  - Esc opens pause and freezes the panel.
  - There is no leaving mid-visit; each visit lasts under 45 s.
  - Presenter key F8 finishes the current step with 3★ (§12.7).

## 8. Gamification

### 8.1 Step scoring

| Step | Measured | 3★ | 2★ | 1★ |
| --- | --- | --- | --- | --- |
| `kama_pour` | \|water − 62 %\| | ≤ 3 | ≤ 8 | otherwise |
| `kama_heat` | time in band | ≥ 80 % | ≥ 55 % | otherwise (boil-over caps at 2★) |
| `kama_rest` | lid kept on | waited | — | lifted early |
| `hangiri_split` | spills | 0 | 1–2 | ≥ 3 |
| `hangiri_season` | mean(vinegar, fan) | see §7.2 | | |
| `counter_slice` | mean line grade | Perfect ≤ 8 px, Great ≤ 18 px, Good ≤ 30 px | | −1 if misses ≥ 3 |
| `counter_mould` | mean of six presses | ±0.06 s | ±0.13 s | otherwise |
| `gyudon_sear` | mean of three flips | d 0.70–0.88 | 0.55–0.70 / 0.88–0.95 | otherwise or charred |
| `gyudon_egg` | needle offset | ≤ 0.08 | ≤ 0.20 | otherwise |
| `gyudon_slide` | tilt at release | 0.55–0.75 | 0.40–0.55 / 0.75–0.90 | otherwise |
| `fried_add` | wrong drops | 0 | 1 | ≥ 2 |
| `fried_toss` | mean hit value (3/2/1/0) | ≥ 2.6 | ≥ 1.8 | otherwise |
| `fried_plate` | tilt at release | 0.55–0.75 | 0.40–0.55 / 0.75–0.90 | otherwise |

`round_half_up(x)` rounds .5 upwards (2.5 → 3), so scoring stays lenient.

### 8.2 Rice quality and dish stars

- **Rice quality** = `round_half_up(mean(kama_pour, kama_heat, kama_rest, hangiri_split, hangiri_season))`. The rice is the foundation of every dish, so it counts in all three.
- **Nigiri** = `round_half_up(mean(rice, counter_slice, counter_mould))`
- **Gyudon** = `round_half_up(mean(rice, gyudon_sear, gyudon_egg, gyudon_slide))`
- **Fried rice** = `round_half_up(mean(rice, fried_add, fried_toss, fried_plate))`

### 8.3 Happiness and Feast Rank

**Happiness** = the sum of the three dish stars (3–9). During the feast it fills a 9-segment meter.

| Happiness | Feast Rank |
| :-: | --- |
| 9 | Legendary Feast |
| 7–8 | Delicious Feast |
| 5–6 | Hearty Dinner |
| 3–4 | Humble Supper |

### 8.4 Badges (hidden until the scorecard)

| Badge | Condition | Scorecard hint when missed |
| --- | --- | --- |
| Choro-Choro Pappa | `kama_heat` = 3★ and the lid stayed on | "Follow the rhyme… and resist peeking." |
| Knife Master | every slice line Perfect, no misses | "One clean pull per line." |
| Sunny Side Up | Perfect egg crack | "Crack it right in the middle." |
| Golden Touch | 12 of 12 toss beats hit, no Miss | "Never miss a beat." |

Results produced by presenter key F8 count as Perfect, so a demo run can show every badge.

### 8.5 Feedback loop, difficulty and time budget

**Feedback loop:**
1. An action gets an immediate response (motion, particles, sound, pop text).
2. The step earns stars, which feed the dish stars.
3. The HUD dish tracker shows the stars, and the parents react with emotes.
4. At the end come the Feast Rank and the badges.
5. Hidden "???" badges with hints invite the player to press Play again.

**Difficulty ramps inside a visit:** the three fish get harder, the mould rings speed up (1.2 → 0.85 s), and the toss builds a 12-beat combo. Everything stays forgiving.

| Part | First-time duration |
| --- | :-: |
| Intro | ~25 s |
| Walking between stations (6 trips) | ~30 s |
| Five station visits including transitions | ~3.5 min |
| Lanterns and serving | ~30 s |
| Feast, scorecard and choice | ~75 s |
| **Total** | **≈ 6–7 min** |

## 9. Ingredients and session state

### 9.1 Pantry minimums and top-up

The kitchen counts the fish and the vegetables by kind, matching the ingredient checklist, not by the combined `sushi_fish` and `vegetables` counts. As built (2026-11-15) the scene itself never tops the inventory up: the ingredients come from the islands, and the kitchen will be locked until they are done. Only the developer launcher fills the pantry to these minimums (`Pantry.top_up`).

| Field | Minimum |
| --- | :-: |
| `processed_rice` | 1 |
| `salmon`, `red_tuna`, `white_tuna` | 1 each |
| `beef` | 1 |
| `eggs` | 2 |
| `carrot`, `onion`, `corn` | 1 each |

### 9.2 Rice portions

After the hangiri visit the HUD shows `Sushi rice ✓ · Plain rice ●●`:
- the sushi rice is used by the Nigiri
- each plain-rice dot is used by the Gyudon and the Fried Rice

### 9.3 Consumption

| When | Change |
| --- | --- |
| Kama visit complete | `processed_rice −1` |
| Hangiri visit complete | `hangiri_cooled_rice = True` |
| Slice complete | `salmon −1`, `red_tuna −1`, `white_tuna −1`, `sashimi_slices = 3` |
| Mould complete | `sashimi_slices = 0`, `dish_nigiri_sushi += 1` |
| Gyudon complete | `beef −1`, `eggs −1`, `dish_gyudon += 1` |
| Fried rice complete | `eggs −1`, `carrot −1`, `onion −1`, `corn −1`, `dish_fried_rice += 1` |
| Play again | `dish_* = 0`, `hangiri_cooled_rice = False`, `sashimi_slices = 0`, then top-up |

### 9.4 GameState fields used

- **Reads:**
  - `character`
  - `has_menu` (opens the Tab checklist)
  - the Scene 2/3 inventory fields above
- **Writes:** the Scene 4 inventory fields `hangiri_cooled_rice`, `sashimi_slices`, `dish_nigiri_sushi`, `dish_gyudon`, `dish_fried_rice`, plus the consumption above.
- **Not stored in `GameState`:** star results, stage, time of day and badges. They are scene-local and passed to the scorecard and credits directly.
- **No schema change is needed.**

## 10. Characters and dialogue

### 10.1 Player variants

| `state.character` | Name (`FISHERMEN`) | Pronouns | Voice |
| --- | --- | --- | --- |
| `female` | Shōtei | she / her | `shotei` (1.25) |
| `male` (default) | Iketei | he / his | `player_male` (1.00) |

Text in `story.py` uses `{name}`, `{they}`, `{their}` placeholders, filled the same way `restaurant/story.py` does.

### 10.2 Parents

| | Mum | Dad |
| --- | --- | --- |
| Look | early 50s, warm brown hair in a low bun, plum yukata | mid 50s, short greying hair, round glasses, navy jinbei |
| Seat | left cushion (1018, 451) | right cushion (1096, 388) |
| Voice | Animalese at pitch 1.15 | Animalese at pitch 0.95 |

- **Pose:** both kneel (seiza) on the painted cushions on the far side of the table, in a 3/4 view facing the table.
- **Animation:** each parent has one 3×2 sheet.
  - Columns: idle, eating, happy.
  - Rows: frame A and frame B.
  - Speeds: idle 0.6 s/frame, eating 0.25 s, happy 0.3 s.
  - The shared NPC gives them a gentle bob, and they block walking.
- **Emotes:** a 6-cell sheet — ♥, !, …, hungry (rice bowl), ♪, sweat drop. Each pops in (scale 0 → 1.1 → 1 over 0.2 s) above the head for 1.5 s.
- **Behaviours** (event subscriptions):

  | Event | Reaction |
  | --- | --- |
  | intro | ♥ from both |
  | `step_finished` with 3★ | ♪ from a random parent, half of the time |
  | `lid_bait` | speech bubble from Mum, "…" from Dad |
  | `beef_charred` | Dad: sweat drop and "*cough* …smoky!" |
  | `dish_completed` | ♥ from both |
  | 30–45 s without progress | one parent shows the hungry emote |

- **Short lines** appear as pixel speech bubbles above the head for about 2.5 s, with Animalese blips. **Hints** use the shared `DialogueBox` and are opened by holding E near the table.

### 10.3 Lines (draft — final wording may be tuned)

**Intro**
- *Narration:* "With all the fresh ingredients gathered, {name} returned to the main island and stepped into the restaurant. Time to prepare the feast."
- *Mum:* "There you are, {name}! We're starving~"
- *Dad:* "Take your time. We'll be right here."
- *Mum (only if the pantry was topped up):* "We brought a few extra ingredients from home, just in case!"
- *{name}:* "Leave it to me. Rice first — it's the foundation of every dish."

**Hints** (hold E at the table)

| Stage | Speaker | Line |
| --- | --- | --- |
| `rice_kama` | Mum | "Rice first! Grandma always said: start gently, then let it roar… and never peek!" |
| `rice_hangiri` | Dad | "Sushi rice wants vinegar and a good fanning — skin-warm, not cold. The plain rice goes in the ohitsu to stay warm." |
| `dishes` | Mum | "Nigiri at the counter, gyudon and fried rice at the stove — any order you like!" The line names only the dishes still missing. |
| `dusk` | Dad | "It's getting dark. Could you light the lanterns by the entrance?" |
| `serve` | Mum | "Bring it over! We can't wait!" |

**Kama temptation** (`lid_bait`)
- 1st — *Mum:* "Just a little peek?"
- 2nd — *Dad:* "Is it ready yet? It smells ready!"

**Other**
- Charred beef — *Dad:* "*cough* …smoky!"
- Lid lifted early — *Mum:* "Oops! Grandma would be shaking her head~"

**Feast reactions** (by dish stars)

| Dish | 3★ | 2★ | 1★ |
| --- | --- | --- | --- |
| Nigiri | Mum: "The rice is perfect — just like Grandma's!" | Dad: "Fresh fish, good rice. You've been practising." | Mum: "A little lopsided… but made with love. Delicious!" |
| Gyudon | Dad: "Now THAT is a gyudon. Look at that egg!" | Mum: "Sweet, savoury… I could eat two bowls." | Dad: "Crispy edges! I, uh, like it crispy." |
| Fried rice | Mum: "Golden and fluffy — I can taste the fire in it!" | Dad: "Smoky and warm. Just what I needed." | Mum: "Rustic! It's the thought that counts." |

**Rank lines**

| Rank | Line |
| --- | --- |
| Legendary | Dad: "Legendary. Our {name} is a real chef now." |
| Delicious | Mum: "What a delicious feast. We're so proud of you." |
| Hearty | Dad: "A hearty dinner with family — the best kind." |
| Humble | Mum: "Every meal together is a feast to us." |

### 10.4 Japanese terms on screen

Japanese terms appear in **romaji** with a small English line underneath; kanji appear only in this document, because the pixel font has no CJK glyphs. A utensil name gets a one-line explanation the first time it appears (§20). Check that the in-game font renders "ō"; if it does not, write "ou" (Shoutei, Gochisousama).

| On screen | Gloss |
| --- | --- |
| Itadakimasu! | Let's eat! |
| Gochisōsama deshita! | Thank you for the meal! |
| Hajime choro-choro | Start with a gentle flame |
| Naka pappa | Then let it roar |
| Akago naitemo futa toruna | Even if the baby cries, never lift the lid |
| Hitohada | Skin-warm |

## 11. Sequences

### 11.1 Intro (stage `intro`, about 25 s, skippable)

1. Fade (or iris) in from black over 1 s at the outside entrance spawn, in afternoon light.
2. The player auto-walks inside to the entry point (about 2 s).
3. Narration, then the parents' lines with ♥ emotes, then the player's line (§10.3).
4. The objective slides in, with a hint toast: "Hold E near a glowing station".

Enter advances lines; presenter key F8 skips the whole intro.

### 11.2 Objectives by stage

| Stage | Objective text |
| --- | --- |
| `rice_kama` | Cook the rice in the kama (Rice Station) |
| `rice_hangiri` | Season and cool the rice (Rice Station) |
| `dishes` | Cook the dishes: Nigiri · Gyudon · Fried Rice — lists only the remaining dishes |
| `dusk` | It's getting dark — light the lanterns (entrance) |
| `serve` | Pick up the feast at the counter, then: Serve the feast at the table |

### 11.3 Lanterns, serving and feast

1. **Dusk.** After the third dish, the light turns to dusk and the entrance lantern glows. Holding E there starts the lantern cascade:
   - lanterns light one by one, 0.25 s apart, ordered by distance from the entrance
   - each gives a spark burst, a bloom flash and a chime that rises in pitch
   - the light turns to night, `lanterns_lit` fires, and the stage moves to `serve`
2. **Pick up.** At the pass, "Hold E — Pick up the feast" puts a tray with all three dishes above the player's head. It bobs 3 px, and walking slows to 0.8×.
3. **Serve.** At the table, "Hold E — Serve" starts the feast sequence:
   1. The camera eases to the table (zoom 1.4, 0.8 s). The player stands at the serve spot facing the table. The dishes pop onto the dish spots 0.3 s apart, each with a steam puff and a `plate_place` sound.
   2. "Itadakimasu!" (gloss "Let's eat!"): big pixel text with a petal burst and a `taiko_don`. `feast_started` fires and the music crossfades to the feast track.
   3. For each dish in turn — Nigiri, then Gyudon, then Fried Rice:
      - the camera pans to it (0.6 s)
      - the parents play their eating animation (2 s)
      - the stars pop above the dish with rising dings
      - a reaction line plays as a speech bubble with voice
      - hearts burst, in proportion to the stars
      - the Happiness meter fills by that dish's stars
      - `dish_tasted` fires
   4. "Gochisōsama deshita!" (gloss "Thank you for the meal!"); both parents play their happy animation.

### 11.4 Scorecard, Play again and credits

**Scorecard panel**, in the same frame style as the station panels:
- three dish rows, each with its icon and stars, plus Happiness x/9
- the **Feast Rank stamp** drops in:
  - scale 2.0 → 1.0 over 0.35 s
  - a 6 px shake, a stamp thump and a dust burst
  - the rank name text, followed by the rank line from a parent
- **badges** flip in one by one:
  - earned: a colour icon with a shine sweep
  - missed: a dark silhouette marked "???" with its hint

**Buttons:** Play again and Finish. They work with mouse and keyboard; Enter selects Finish.

- **Play again:** the pantry resets for replay (§9.3) and a fresh `KitchenScene` starts with the same `GameState`.
- **Finish:** the credits roll.
  - They show the title, "Thank you for playing!", the four team portraits from the About screen, "Scene 4 — The Homecoming Feast", and the music and sound credits from `assets/data/kitchen_credits.json`.
  - The music is the existing `main_menu.mp3`.
  - Enter or Space speeds the roll up, and Esc skips it.
  - Afterwards the game returns to the title.

## 12. Special effects plan

### 12.1 Coverage of the brief's effect categories

| Brief category | Effect | Trigger | Where | Technique | IDs |
| --- | --- | --- | --- | --- | --- |
| **Food transformation** | Raw grains → glossy cooked rice | Lid lifts after the rest | Kama | Sprite swap under a steam burst, glints, bloom flash | V04 |
| | Beef browns (or chars) | Time on heat, flip click | Gyudon | Per-sprite colour lerp driven by doneness, flip squash | V04 |
| | Egg white turns from clear to white | Egg lands | Gyudon | Alpha and colour lerp | V04 |
| | Rice turns golden | Each good toss | Fried rice | Tint lerp by golden progress, sparkles | V04 |
| | Fish block becomes slices | Each cut | Slice | Texture split into strips, crossfade to slices art | V04 |
| | Whole vegetables become diced cubes | Dropped in the pan | Fried rice | Sprite replaced by a cube-particle burst | V04, V02 |
| | Ingredients become the finished dish | Final action | All dishes | Scale pop (ease-out-back) with glints | V04 |
| **Steam or smoke** | Kama steam that follows the heat; lid jets | Gas knob | Kama | Textured particles, emission rate from the boil model | V03 |
| | Steam blown sideways by the fan | Each fan stroke | Hangiri | Wind impulses on the particle field | V03 |
| | Sizzle smoke; black smoke when charred | Beef in the pan, overcooking | Gyudon | Smoke presets | V03 |
| | Sauce steam explosion | Sauce click | Gyudon | Burst with a bloom flash | V03, V09 |
| | Finished dishes steam on the map | Dish complete | Kitchen | World emitters at the pass | V16 |
| **Glowing** | Station glow rings | Stage changes, player nearby | Kitchen | Pulsing additive ellipse with motes | V16 |
| | Bloom on lanterns, flares, golden rice, reveals | Events | All | Bright-pass, Gaussian blur, additive composite | V09 |
| | Gloss glint across perfect sushi rice | Steady fanning | Hangiri | Moving highlight band | V04 |
| **Particles** | Grains, juice, oil, shell bits, petals, hearts, sparks, dust | Many | All | Pixel particle system with gravity, drag, wind and bounce | V02 |
| | Knife slash trail | Mouse swipe | Slice | Polyline from sampled mouse positions, tapered strip, age fade | V05 |
| | Gas flames, wok-hei flare | Knob, Perfect toss | Kama, Stoves | Flame particles or strip, additive | V06 |
| **Lighting** | Time-of-day arc | Dish completions | Kitchen | Colour-grade keyframes (§12.4) | V14 |
| | Sunbeams with dust motes | Afternoon | Kitchen | Additive slanted polygons with motes | V14 |
| | Lantern cascade and flickering pools | Hold E at the lantern | Kitchen | Point lights in the shader, or additive radial sprites | V15 |
| | Vignette | Always (stronger at dusk) | Kitchen | Composite shader | V10 |
| | Heat haze | Burner on | Kama, Stoves | UV-distortion shader inside masked regions | V08 |
| **Sound** | Sizzle intensity, fan whoosh pitch, rising star dings, lantern chimes, rhythm drums, music crossfades, day-to-night ambience | Events | All | §12.6 | A01–A09 |
| **Animated transitions** | Zoom into a station with background blur | Hold E | Kitchen → panel | Camera zoom tween, blur shader | V13, V11 |
| | Fade or iris intro | Scene start | Intro | Fade or shader mask | V13 |
| | Feast camera tour | Serving | Feast | Camera pan and zoom tweens | V13 |
| | Rank stamp, badge flips, pop texts | Scorecard | Feast | Easing tweens | V17 |

### 12.2 Pixel FX layer and particles

- **Low-res buffer:** effects are drawn into an offscreen buffer at **1/3 resolution (640×360)** and scaled up with nearest-neighbour sampling, so every effect pixel is a 3×3 block that matches the painted art.
  - There are two layers: one for the world and one inside panels.
  - Fallback: if the buffer cannot be created, particles are drawn directly with positions snapped to a 3 px grid.
- **Particle textures:** generated by a script into a committed sheet, `assets/effects/kitchen/particles.png`, made of 16×16 cells:
  - steam ×4, smoke ×4, spark ×3, droplet ×2, grain ×2
  - petal ×2, heart, glint ×2, cube, foam ×2, mote
  - colours sampled from `kitchen.jpg`
- **Particles:** batched with Arcade sprites. Each particle has:
  - velocity, gravity, drag and wind
  - optional bounce on a floor line or rim ellipse
  - spin, lifetime, growth, a fade curve and an additive flag
  - an animated texture frame
- **Limits and presets:** a hard cap per system (600). Presets: `steam`, `steam_jet`, `smoke`, `black_smoke`, `oil_splatter`, `juice`, `grains`, `dice`, `sparks`, `flame`, `petals`, `hearts`, `glints`, `dust_motes`, `foam`.

### 12.3 Shader layer and fallback

The world (background, overlays, characters, world effects) is rendered into a full-resolution framebuffer, then post-processed:

1. **Heat haze:** UVs are offset by time-scrolled noise inside up to 8 masked regions, each with its own strength.
2. **Bloom:** a bright-pass at half resolution, then a separable Gaussian blur at quarter resolution (two iterations), added back with a base strength plus short flashes on events.
3. **Composite:**
   - a colour-grade multiply with brightness lift
   - a vignette
   - up to 16 point lights (lanterns) with colour, radius, intensity and flicker
4. **Panel blur:** while a panel is open, the composed world is blurred, with the radius following the transition, and darkened. Panels and HUD are drawn afterwards, sharp.

Scene sampling stays nearest-neighbour except in the blur and bloom passes, so pixel art stays crisp.

**Fallback.** Shaders are compiled when the scene starts, inside try/except. On failure, the scene prints one line and draws directly instead:
- the grade becomes a multiply-blend rectangle
- lights become additive radial sprites
- the panel background is a translucent dark rectangle
- heat haze is skipped
- bloom is approximated by glow sprites at flare sources

The launcher option `--no-shaders` forces this mode, and F6 toggles it live.

### 12.4 Time-of-day lighting arc

| Key | When | Grade tint (multiply) | Brightness | Extras |
| --- | --- | --- | :-: | --- |
| `afternoon` | Start | (255, 248, 235) | 1.00 | Sunbeams with dust motes from the left shoji windows |
| `golden` | Rice ready | (255, 236, 205) | 0.98 | Sunbeams warmer and longer |
| `late_golden` | 1st dish | (255, 225, 190) | 0.95 | |
| `sunset` | 2nd dish | (245, 200, 170) | 0.90 | Sunbeams fading |
| `dusk` | 3rd dish | (170, 160, 190) | 0.75 | Stronger vignette, entrance lantern glows |
| `night` | Lanterns lit | (110, 110, 150) | 0.60 | Warm pools (255, 190, 120), radius about 220 px, flicker 0.9–1.05 |

Transitions take 3.5 s with smoothstep easing. `time_of_day_changed` drives the ambience crossfade (§12.6). Presenter key F9 cycles the keys without changing progress.

### 12.5 Juice

- **Screen shake:** trauma-based and decaying, applied as a camera offset.
- **Hit-stop:** 50 ms on Perfect cuts; never during the rhythm step.
- **Squash and stretch** on placing, flipping and pressing.
- **Pop texts** in the pixel font: they rise 40 px while scaling 0.6 → 1.15 → 1.0 and fading. Colours: Good (cream), Great (aqua), Perfect (gold).
- **Easing helpers:** ease-out-back, ease-in-out-sine, smoothstep.
- **Toasts:** short centre-top messages, e.g. "Effects: OFF".

### 12.6 Audio effects

| Feature | Behaviour |
| --- | --- |
| Music | **Afternoon Kitchen** while cooking → **Lantern Evening** from dusk → **Family Feast** from "Itadakimasu!" → existing `main_menu.mp3` for the credits. 2 s crossfades between tracks. |
| Ducking | Music drops to ×0.5 inside panels and to ×0.3 during the toss, smoothed over 0.3 s, so the quiet close-recorded station effects stay audible |
| Ambience | Afternoon birdsong and distant waves crossfade into evening crickets, following §12.4 |
| Loops | Boil, sizzle and flame loops are owned by their stations; their volume follows the state; they stop on exit, pause and leaving the scene |
| Variation | One-shots get ±4 % random pitch (playback speed); star dings rise ×1.00 / ×1.12 / ×1.26; lantern chimes rise from ×1.0 to ×1.5 |
| Rhythm | Drum one-shots are played on the game's beat clock, so the toss is always in sync |
| Voices | Animalese: Mum 1.15, Dad 0.95, player by variant |
| Footsteps | Wooden-floor footsteps in the kitchen |
| Volume | Kitchen music follows the Settings music level (`get_island_music().volume`); sound effects follow the Sound level (`get_click_sound().volume`) |

### 12.7 Effect toggles for the demo

- **F5:** all visual effects off or on, for a live before/after comparison. Gameplay is unchanged; indicators stay.
- **F6:** shader layer off or on.
- **F2:** captions naming each active effect and its technique.

## 13. HUD and UI

```text
┌──────────────────────────────────────────────────────────┐
│ ▸ Cook the rice in the kama        Rice ✓  Nigiri ☆☆☆     │
│                                    Gyudon ☆☆☆  Fried ☆☆☆  │
│                                                          │
│                 kitchen / station panel                  │
│                                                          │
│ [rice 1][fish 3][beef 1][egg 2][veg 3]  E interact · Tab │
└──────────────────────────────────────────────────────────┘
```

| Element | Where | Behaviour |
| --- | --- | --- |
| Objective | Top-left | Same look as Scene 1's objective plate: dark plate (18, 26, 34, 190), outline (150, 170, 186), "OBJECTIVE" in (247, 214, 138), text in (240, 236, 224). Slides in when it changes. |
| Dish tracker | Top-right | Three dish icons (existing sprites, about 56 px), grey until done, then filled stars |
| Rice line | Under the tracker | `Sushi rice ✓ · Plain rice ●●` after rice is ready; dots empty as they are used |
| Pantry strip | Bottom-left | Rice sack, salmon slices, beef, egg, carrot icons with counts; a count flicks when it changes |
| Key hints | Bottom-right | `E interact · Tab checklist · Esc pause` |
| Happiness meter | Top-centre, feast only | 9 segments that fill with sparkle |
| Dish banner | Centre | Kitchen subclass of the shared `CollectionPopup`: "<Dish> complete!" with a star row |

The HUD hides while a panel is open; the panel has its own header and instruction line. Speech bubbles and emotes are drawn after post-processing, so lighting and blur never dim them.

## 14. Assets summary

Full list with paths, sizes and ready-to-paste generation prompts: [assets_needed.md](assets_needed.md). Audio: [audio_needed.md](audio_needed.md).

| Group | Count | Notes |
| --- | :-: | --- |
| Existing kitchen sprites reused | 15 | kama, hangiri, ohitsu, pan, cutting board, beef, beef slice, 3 slices, 3 sushi, gyudon, fried rice |
| Existing team assets reused | — | egg, rice sack, carrot/onion/corn icons, team portraits, About frames, `water_pouring`, `received_an_item`, `clicked`, `main_menu`, Animalese |
| New — must | 25 | 3 close-up backdrops, parents ×2, emotes, 7 rice tools, 3 fish blocks and a knife, 6 gyudon items, sushi geta, tray |
| New — nice to have | 8 | rice scoop, water jug, wok, flame strip, star icons, badge icons, rank stamp, ending illustration |
| Made by script | 2 groups | particle texture sheet (committed); furniture depth pieces cut from `kitchen.jpg` at load time |

Until a file arrives, the game draws a procedural stand-in, so development never waits for art.

## 15. Technical architecture

### 15.1 Package layout

```text
game/locations/kitchen/
├── scene.py          # KitchenScene: lifecycle, input routing, update/draw orchestration
├── layout.py         # map coordinates and depth-piece outlines (pure data)
├── geometry.py       # y-up/y-down flips, point-in-polygon, front lines (pure)
├── backdrop.py       # KitchenBackdrop (outline JSON) + get_kitchen_backdrop()
├── depth.py          # furniture pieces cut from the painting, sorted by front lines
├── character.py      # KitchenCharacter: DirectionalCharacter drawn at 1.5x with scaled feet
├── art.py            # image manifest, trimming/normalising, procedural stand-ins
├── sounds.py         # audio manifest (music, ambience, SFX)
├── mixer.py          # crossfades, ducking, ambience, settings levels
├── events.py         # KitchenEvents (subscribe / emit)
├── progress.py       # stage machine, objectives, Pantry (top-up, consumption, replay reset)
├── scoring.py        # StepResult, thresholds, rice quality, dish stars, rank, badges
├── rhythm.py         # BeatClock and judgement windows (pure)
├── hud.py            # objective, dish tracker, rice line, pantry strip, key hints, toasts
├── banner.py         # DishBanner (subclass of shared CollectionPopup)
├── camera.py         # world camera: zoom/pan tweens, shake offset
├── panel.py          # panel frame, header, instruction, ghost demo, result beat
├── stations/
│   ├── base.py       # Step, StationPanel
│   ├── kama.py  hangiri.py  counter.py  gyudon.py  fried_rice.py
├── fx/
│   ├── __init__.py   # KitchenFX facade (enabled flag, update, draw_world, draw_panel)
│   ├── pixel_layer.py  particles.py  presets.py  juice.py  trail.py
├── post.py           # PostProcessor + fallback
├── shaders/          # fullscreen.vert, heat_haze.frag, bright_pass.frag, blur.frag, composite.frag
├── lighting.py       # time-of-day keyframes, sunbeams, lanterns
├── parents.py        # Parent NPCs, behaviours
├── bubbles.py        # SpeechBubble, Emote
├── story.py          # every line of text, variant-aware
├── feast.py          # serving, feast sequence, scorecard
├── credits.py        # credits view
└── presenter.py      # F-keys, captions, debug overlay
dev/run_kitchen.py                  # direct launcher (--male, --stage, --no-shaders)
tools/check_kitchen.py              # graphical checks + previews in generated_assets/kitchen-preview/
tools/make_kitchen_fx_textures.py   # particle texture sheet
tests/test_kitchen_*.py             # scoring, progress, rhythm, step logic
assets/data/kitchen_outline.json, kitchen_obstacles.json, kitchen_credits.json
```

### 15.2 Rendering order

1. **World pass** (into the post-processing framebuffer when shaders are on):
   1. background
   2. station glow rings
   3. map-state props (hangiri mound, dishes at the pass)
   4. shadows
   5. depth-sorted actors and overlays
   6. the world effects layer (steam, motes, sunbeams, sparks)
2. **Post-processing:** heat haze → bloom → grade, vignette and lights → blur when a panel is open.
3. **Screen pass**, each drawn on top of the last:
   1. speech bubbles and emotes
   2. panel (backdrop, props, panel effects layer, panel UI)
   3. HUD and toasts
   4. dish banner, dialogue and documents
   5. feast and scorecard UI
   6. presenter captions and debug
   7. F1 mask and F4 editor
   8. pause

### 15.3 Input precedence

Each input goes to the first of these that is active:

1. dialogue / document
2. feast sequence and scorecard
3. station panel
4. collider editor (F4)
5. pause (Esc)
6. presenter keys
7. gameplay (walk, Hold E, Tab, hop)

Key releases always reach `self.controls`, as in the other scenes.

### 15.4 Shared code touched

Only tiny additive edits, each recorded in `docs/project_structure.md`:

| File | Change | Phase |
| --- | --- | :-: |
| `game/shared/player/character.py` | Optional per-character footstep sound (default unchanged) | 17 |
| `game/app/navigation.py` | `open_kitchen(scene)` | 19 |
| `game/screens/guide.py` | Kitchen controls entry | 19 |
| `tools/check_gameplay.py` | Kitchen pause and navigation check | 19 |

Everything else is reused through subclassing or composition: `Backdrop` → `KitchenBackdrop`, `DirectionalCharacter` → `KitchenCharacter`, `NPC` → `Parent`, `CollectionPopup` → `DishBanner`. The kitchen also reuses these without changing them:
- `GameplayScene`, `ColliderLayer` / `ColliderEditor`, `OverlayLibrary`
- `HoldPrompt`, `DialogueBox`, `DocumentPopup`
- `Music` / `SoundEffect` / `LoopingSoundEffect`, `get_voice`
- `Clip`
- `game.screens.about.TEAM` and `game.screens.showcase.ShowcaseArt`

## 16. Requirements

### Functional (S4-F)

| ID | Requirement | Phase |
| --- | --- | :-: |
| S4-F01 | Enter the kitchen with the shared `GameState` (developer launcher now, `navigation.open_kitchen` at integration) | 01, 19 |
| S4-F02 | Render `kitchen.jpg` cover-cropped on the 1920×1080 canvas with a fixed camera | 01 |
| S4-F03 | Walk only on the floor and ramp: outline JSON and obstacle rectangles, F1 mask view, F4 editor | 01 |
| S4-F04 | Player at 1.5× with correct feet and shadow, depth-sorted against front-piece overlays | 01 |
| S4-F05 | Station hotspots with glow and a Hold E prompt; only stations allowed by the stage are active | 02, 03 |
| S4-F06 | Panels open and close with the zoom transition and run their steps in order | 02 |
| S4-F07 | Every step shows a name, an instruction and a 2 s ghost demo, and returns 1–3 stars | 02 |
| S4-F08 | Stage flow of §5.2, including rice first and the three dishes in any order | 03 |
| S4-F09 | Pantry top-up and consumption on the real `GameState` (§9) | 03 |
| S4-F10 | Kama visit (§7.1) | 06 |
| S4-F11 | Hangiri visit and Rice Ready (§7.2) | 07 |
| S4-F12 | Slice (§7.3) | 08 |
| S4-F13 | Mould and Nigiri complete (§7.4) | 09 |
| S4-F14 | Gyudon (§7.5) | 10 |
| S4-F15 | Golden Fried Rice (§7.6) | 11 |
| S4-F16 | Parents: seated, animated, emotes, hints, reactions (§10.2) | 12 |
| S4-F17 | Intro sequence (§11.1) | 13 |
| S4-F18 | Lantern lighting interaction and cascade (§11.3) | 14 |
| S4-F19 | Tray pickup, carrying overhead, serving at the table (§11.3) | 15 |
| S4-F20 | Feast sequence: Itadakimasu, tasting, Gochisōsama (§11.3) | 15 |
| S4-F21 | Scorecard with rank, badges, Play again and Finish (§11.4) | 15 |
| S4-F22 | Credits with team portraits, then the title (§11.4) | 16 |
| S4-F23 | Tab/I opens the ingredient checklist; dish counts follow progress | 03 |
| S4-F24 | Esc pause freezes the scene and panels; returning from settings or guide restores the same state | 01, 02 |
| S4-F25 | Both player variants with the correct name, pronouns and voice | 01, 12 |

### Gamification (S4-G)

| ID | Requirement | Phase |
| --- | --- | :-: |
| S4-G01 | Step star thresholds of §8.1 | 03, 06–11 |
| S4-G02 | Rice quality and dish stars of §8.2 | 03 |
| S4-G03 | Happiness and Feast Rank of §8.3 | 03, 15 |
| S4-G04 | Four hidden badges of §8.4 | 03, 15 |
| S4-G05 | Good / Great / Perfect pop and rising star dings for every scored action | 02, 04 |
| S4-G06 | No failure state; mistakes have visible, humorous consequences | 06–11 |
| S4-G07 | Difficulty ramps inside visits (§8.5) | 08, 09, 11 |
| S4-G08 | HUD of §13 | 03 |

### Visual effects (S4-V)

| ID | Requirement | Phase |
| --- | --- | :-: |
| S4-V01 | Pixel effects layer at 1/3 resolution with nearest upscale | 04 |
| S4-V02 | Textured particle system with presets (§12.2) | 04 |
| S4-V03 | Station steam and smoke driven by state (heat, temperature, doneness) | 06, 07, 10, 11 |
| S4-V04 | Food transformation effects (§12.1) | 06–11 |
| S4-V05 | Knife slash trail along the real mouse path | 08 |
| S4-V06 | Gas flames and wok-hei flare | 06, 10, 11 |
| S4-V07 | Juice: shake, hit-stop, squash and stretch, pop text | 04 |
| S4-V08 | Heat-haze shader over active heat sources | 05, 06, 10, 11 |
| S4-V09 | Bloom | 05 |
| S4-V10 | Colour grade, vignette, point lights | 05, 14 |
| S4-V11 | Panel background blur | 05 |
| S4-V12 | Automatic shader fallback, `--no-shaders`, F6 | 05 |
| S4-V13 | Animated transitions: station zoom, intro fade or iris, feast camera | 02, 13, 15 |
| S4-V14 | Time-of-day arc with sunbeams and dust | 14 |
| S4-V15 | Lantern cascade with flickering light pools | 14 |
| S4-V16 | Station glow; map-state props steaming at the pass | 02, 07, 09–11 |
| S4-V17 | Celebration: hearts, petals, rank stamp, badge flips | 15 |
| S4-V18 | F5 toggles all visual effects | 04 |

### Audio (S4-A)

| ID | Requirement | Phase |
| --- | --- | :-: |
| S4-A01 | Three music tracks with crossfades; credits reuse `main_menu.mp3` | 17 |
| S4-A02 | Ambience following the lighting arc | 17 |
| S4-A03 | Ducking in panels and during the toss | 17 |
| S4-A04 | Station sound effects; owned loops stop on exit, pause and leaving | 06–11, 17 |
| S4-A05 | Rhythm drums from one-shots on the beat clock | 11 |
| S4-A06 | Jingles and rising star dings | 17 |
| S4-A07 | Animalese voices for the parents and the player | 12 |
| S4-A08 | Wooden-floor footsteps | 17 |
| S4-A09 | Volumes follow the Settings sliders | 17 |

### Technical (S4-T)

| ID | Requirement | Phase |
| --- | --- | :-: |
| S4-T01 | Kitchen code stays in its package; shared edits are tiny, additive and documented | all |
| S4-T02 | Asset manifest with stand-ins; no crash on missing files | 01, 04, 17, 18 |
| S4-T03 | No OpenGL work or file loading at import time | all |
| S4-T04 | 60 FPS target on the demo machine; particle caps | 04, 05, 20 |
| S4-T05 | Unit tests for scoring, progress, pantry, rhythm and pure step logic | 03, 06–11 |
| S4-T06 | `tools/check_kitchen.py` renders previews into `generated_assets/kitchen-preview/` | 01 onward |
| S4-T07 | Project docs and guide updated | 19 |

### Demo (S4-D)

| ID | Requirement | Phase |
| --- | --- | :-: |
| S4-D01 | `dev/run_kitchen.py` with `--male`, `--stage`, `--no-shaders` | 01, 03, 05 |
| S4-D02 | Presenter keys F2, F3, F5–F9 | 02, 04, 05, 14, 20 |
| S4-D03 | `demo_script.md`: a 3-minute route that shows every effect category | 20 |

## 17. Rubric mapping

| Rubric item | What the kitchen shows | IDs |
| --- | --- | --- |
| **Environment** | Painted kitchen with a walkable floor, depth overlays cut from the painting, three close-up backdrops, and a lighting arc that changes the room | F02–F04, V14, V15 |
| **Concepts, logic and mechanics** | Twelve distinct cooking actions; a stage machine; scoring, rank and badges; a pantry economy; a rhythm engine; parents' hints and reactions | F05–F21, G01–G08 |
| **Asset integration** | 15 existing kitchen sprites, farm and fishing icons, team portraits, plus new generated props, sheets, backdrops, particle textures, music, ambience and SFX through one manifest | T02, §14 |
| **Scene integration** | Ingredients from Scenes 2–3 via the shared `GameState`; the shared checklist, dialogue, voice, pause and settings systems; the navigation contract; the credits for the whole game | F01, F09, F22, F23, T01 |
| **Effect applications** | Every brief category covered (§12.1), plus a shader pipeline, pixel-consistent particles and responsive audio | V01–V18, A01–A09 |
| **Peers' evaluation (demo)** | Live before/after toggles (F5, F6), effect captions (F2), quick jumps (F7–F9), and a scripted 3-minute route | D01–D03 |

## 18. Phase plan

| # | Phase | Main IDs |
| :-: | --- | --- |
| 01 | [Walkable kitchen](phases/phase_01_walkable_kitchen.md) | F01–F04, F24, F25, T06, D01 |
| 02 | [Station framework](phases/phase_02_station_framework.md) | F05–F07, V13, V16, D02 |
| 03 | [Progress, HUD and scoring](phases/phase_03_progress_hud_scoring.md) | F08, F09, F23, G01–G05, G08, T05 |
| 04 | [Pixel effects layer](phases/phase_04_pixel_fx_layer.md) | V01, V02, V07, V18, T04 |
| 05 | [Shader layer](phases/phase_05_shader_layer.md) | V08–V12 |
| 06 | [Kama visit](phases/phase_06_kama.md) | F10, V03, V04, V06, V08 |
| 07 | [Hangiri visit and Rice Ready](phases/phase_07_hangiri.md) | F11, V03, V04, V16 |
| 08 | [Slice](phases/phase_08_slice.md) | F12, V04, V05, G07 |
| 09 | [Mould and Nigiri](phases/phase_09_mould_nigiri.md) | F13, V04, V16 |
| 10 | [Gyudon](phases/phase_10_gyudon.md) | F14, V03, V04, V06 |
| 11 | [Fried rice and rhythm engine](phases/phase_11_fried_rice.md) | F15, V04, V06, A05 |
| 12 | [Parents](phases/phase_12_parents.md) | F16, F25, A07 |
| 13 | [Intro sequence](phases/phase_13_intro.md) | F17, V13 |
| 14 | [Lighting arc and lanterns](phases/phase_14_lighting_lanterns.md) | F18, V10, V14, V15 |
| 15 | [Serving and feast](phases/phase_15_serving_feast.md) | F19–F21, G03, G04, V17 |
| 16 | [Credits and ending](phases/phase_16_credits.md) | F22 |
| 17 | [Audio pass](phases/phase_17_audio.md) | A01–A09 |
| 18 | [Art swap and tuning](phases/phase_18_art_swap.md) | T02 |
| 19 | [Game integration](phases/phase_19_integration.md) | F01, T07 |
| 20 | [Demo polish](phases/phase_20_demo_polish.md) | D02, D03, T04 |

## 19. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Custom shaders fail on the demo machine | Automatic fallback, `--no-shaders`, F6; test on the demo laptop before presenting |
| Art or audio arrives late | Manifest with procedural stand-ins and silent audio; Phase 18 swaps the art in |
| WSL has no display for graphical checks | Run `tools/check_kitchen.py` on Windows with the project venv |
| CRLF noise in this checkout (92 files differ only by line endings) | Agents never `git add -A`; stage by path; optionally `git config core.autocrlf true` |
| No teammate scene leads to the kitchen yet | Developer launcher; the `navigation.open_kitchen` contract in Phase 19 |
| Frame time on a weak laptop | Particle caps, quarter-resolution blur, F3 timings, Phase 20 profiling |
| Rhythm drift | Drums triggered from the same clock that judges input |
| Font lacks "ō" | Check once; fall back to "ou" spellings |
| MP3 loop gaps | Short loops as WAV; music and ambience as MP3 like the rest of the game |
| Immediate-mode drawing is slow in Python | Batch particles and props in `SpriteList`s |

## 20. Glossary

| Term | Meaning |
| --- | --- |
| Kama (釜) | Heavy iron rice pot with a wooden lid |
| Hangiri (半切り) | Wide, shallow cypress tub for seasoning and cooling sushi rice |
| Ohitsu (お櫃) | Wooden container that keeps cooked rice warm |
| Shamoji (しゃもじ) | Flat rice paddle |
| Uchiwa (団扇) | Flat round hand fan |
| Saku (柵) | Trimmed block of fish ready for slicing |
| Shari (シャリ) | Seasoned sushi rice |
| Nigiri (握り) | Hand-pressed sushi: a slice of fish over a ball of rice |
| Gyudon (牛丼) | Bowl of rice topped with simmered beef (and here, an egg) |
| Wok hei (鑊氣) | "Breath of the wok": the smoky flavour of very high heat |
| Hitohada (人肌) | Skin-warm; the temperature sushi rice is cooled to |
| Itadakimasu (いただきます) | Said before eating: "I humbly receive" — "Let's eat!" |
| Gochisōsama deshita (ごちそうさまでした) | Said after eating: "Thank you for the meal!" |
| Seiza (正座) | Formal kneeling posture |
| Zabuton (座布団) | Floor cushion |
| Yukata / Jinbei | Light summer kimono / two-piece summer outfit |
| Pass | The counter end where finished dishes wait to be served |
