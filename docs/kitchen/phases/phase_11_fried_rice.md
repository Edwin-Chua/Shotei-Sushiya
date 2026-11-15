# Phase 11 — Stove: Golden Fried Rice and the rhythm engine

**Goal:** Add ingredients in the right order (the vegetables burst into dice), then toss the pan on the beat. Perfect tosses throw a wok-hei flame flare, and the rice turns golden. The beat comes from drum one-shots on the game clock, so it is always in sync.

**Depends on:** Phases 01–10.
**Requirement IDs:** S4-F15, S4-G01 (fried rows), S4-G07, S4-V04, S4-V06, S4-V09 (flare bloom), S4-A05, S4-T05.

> **As built (2026-11-14).**
> - **Files.** The beat clock is `game/locations/kitchen/rhythm.py` (tested in `tests/test_kitchen_rhythm.py`); the station is `stations/fried_rice.py`, with `AddOrder`, `toss_stars` and `golden` in `stations/fried_rice_rules.py` (tested in `tests/test_kitchen_steps.py`).
> - **One clock.** `BeatClock` only moves on when the step updates it, so a pause stops the beat; the drums are played from `beats_due()` and the presses are judged against the same clock (its time at the last update plus the real time since, capped at a frame). A press made after beats it skipped counts those as missed first, so the combo stays in order.
> - **Hit-stop** is switched off with `fx.hitstop.enabled = False` (there is no `disable()` method) and back on when the beats end or the step is skipped.
> - **Flashes.** Steps can now reach the shader layer through `context.post`, set by the scene beside `context.fx`, for the flare's and the plating's flashes.
> - **The pan** is `pan.png`, measured for its inside, so the rice lies in it under the spatula. The wok is not swapped in yet: its inside would need measuring the same way.
> - **The rice in the pan** reuses the hangiri's pixel rice (`rice_image`) as a mound, tinted from white to golden, with scrambled egg and diced vegetables drawn in code as little cubes over it.
> - **Layout.** The recipe card is top left; the tray along the bottom is mixed up on purpose, so the card is needed; the markers slide in from the right along a track on the right-hand worktop; the plate lands on the left worktop, where the gyudon's bowl goes.
> - **Count-in.** It shows as small blue markers and a big 4, 3, 2, 1, "Toss!" above the pan.
> - **The practice station** (`stations/demo.py`) is no longer at any spot, but it is kept: the Phase 02, 04 and 05 checks use it to test the station framework on its own.
> - **Sounds.** `taiko_ka`, `taiko_don`, `pan_toss` and `flame_burst` are in `sounds.py`; all start with no silence. The jingle J1 waits for the audio pass (Phase 17), as for the other dishes.
> - **The pass.** The fried rice waits on the counter behind the gyudon with a thin wisp of steam.
> - **Later change: pouring and plating.** The oil, egg and rice are no longer dropped in with a burst (the vegetables still are). A right one flies over the pan, tips and pours a stream into it (`AddStep._update_pour`; `POURS` holds each one's tilt, spout, stream and length), and nothing else can be picked up meanwhile. The toss now ends after the last beat, and the plating is a third step, `PlateStep` (`fried_plate`): drag the pan over the plate and hold to tip it, judged by `gyudon_rules.Tilt` like the gyudon's slide. The fried rice's dish stars now average the rice with all three steps.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §7.6 (the full spec), §7.7, §8.1, §8.4 (Golden Touch), §9.3, §12.1, §12.6 (rhythm)
- `stations/gyudon.py` (pattern, stove backdrop), `fx/juice.py` (`HitStop.disable`), `fx/presets.py` (`dice`, `flame`, `sparks`), `post.py`

## Tasks

1. **Rhythm engine** — `game/locations/kitchen/rhythm.py` (pure)
   - `BeatClock(bpm=100, count_in=4, beats=12, lead=1.2)`:
     - beat times
     - `advance(dt)` that pauses when it is not called
     - `beats_due()` for playing sounds
     - `judge(t)`: ±0.06 s → Perfect (3), ±0.12 s → Great (2), ±0.20 s → Good (1), otherwise ignored
     - `missed()` for beats that passed their window with no press
     - `combo` and `max_combo`, `finished`
   - Judge input at the clock time of the input event: the clock time at the last update, plus the real time elapsed since then.
   - `tests/test_kitchen_rhythm.py`:
     - beat times
     - each window edge
     - miss detection
     - combo reset on a miss
     - no double judging of one beat
     - pausing (no `advance`) does not drift
2. **Station module** — `game/locations/kitchen/stations/fried_rice.py`
   - `FriedRiceStation` with `AddStep` and `TossStep`, backdrop `closeup_stove`, and `pan.png` (its spatula suits tossing; `wok` if delivered).
   - Replace the demo station on the stove-right hotspot. The demo station module can now be deleted if no hotspot uses it.
3. **Add step**
   - **Layout:** the recipe card on the left (four numbered icons). The ingredient tray along the bottom holds:
     - oil: `vinegar_bottle` tinted golden
     - `egg.png`
     - `bowl_rice`
     - `carrot`, `onion` and `corn` from `assets/items/plant/`
   - **Pure model** `AddOrder`: the order oil → egg → rice → vegetables (the vegetables in any order among themselves), `drop(item)` → correct or wrong, `score()`. Tested.
   - **Correct drops:**
     - oil: shimmer `glints` and a light `smoke`
     - egg: `egg_crack`, a splat, and scrambled yellow pixel bits (a `dice` burst tinted yellow)
     - rice: `grains` hiss, and the HUD plain-rice dot empties
     - each vegetable: the sprite disappears into a `dice` burst of 12–16 cubes in its dominant colour, which settle into the pan
   - Each correct drop also plays `sizzle_burst`.
   - **Wrong drop:** the item bounces back along an arc, with a "Hmm…" pop and +1 mistake.
   - **Pan contents:** a procedural mound of rice-grain pixels with diced-vegetable pixels.
4. **Toss step**
   - Emit `rhythm_started` (Phase 17 ducks the music) and call `fx.hitstop.disable()`.
   - **Drums:** for each due beat, play `taiko_ka` during the count-in and `taiko_don` on toss beats. Use short sounds with no leading silence.
   - **Markers:** they slide from the right to a hit line beside the pan, with a 1.2 s lead.
   - **On a hit:**
     - the pan jerks up 18 px (0.12 s) and back
     - `pan_toss`
     - 20–30 particles (grains plus diced colours) arc up and land back, bouncing off the pan interior ellipse
     - a pop text and the combo counter ("x5")
   - **On a Perfect, additionally:**
     - a flame flare: `flame` plus `sparks` from the rim, additive
     - `post.flash(0.35, 0.25)`
     - a 4 px shake and `flame_burst`
     - sometimes a "Wok hei!" pop
     - emit `perfect`
   - **On a Miss:** 3–5 grains fall outside the pan; the combo resets.
   - **Golden progress:** add (1.0 / 0.8 / 0.6 / 0) ÷ 12 per beat. The pan contents lerp from (245, 240, 230) to (235, 185, 90), and the `glints` emission rate rises with progress.
   - **After the last beat:** emit `rhythm_finished` and re-enable hit-stop.
   - **Plating:** the pan tips, and `fried_rice.png` pops with `post.flash(0.4, 0.3)` and golden glints.
   - Record `details={"hits": [...], "full_combo": bool}`.
5. **Dish complete**
   - `DishBanner("Golden Fried Rice", stars)` and J1.
   - Emit `dish_completed(dish="fried_rice", ...)`.
   - `Pantry.consume("fried_rice")`.
   - On the map, a fried-rice sprite at the pass with steam.
   - The `sizzle_loop` and heat region stop.
6. **Check tool** (`check_phase_11`):
   - drive the add step with one wrong item, and the toss with scripted hit times (perfect run, mixed run)
   - save `11_add.png`, `11_toss_flare.png` and `11_fried_done.png`
   - log the scheduled beat times against the times sounds were triggered (should be within one frame)

## Acceptance checks

- [ ] The rhythm and step tests pass.
- [ ] The toss feels on-beat at 60 FPS. Pausing in the middle of the toss and resuming keeps the beat aligned.
- [ ] The vegetables visibly burst into dice. The rice gets more golden with good hits.
- [ ] Perfect hits produce the flare and the bloom flash. A full combo sets `full_combo`.
- [ ] After this phase, all three dishes can be completed, so the stage reaches `dusk`.
- [ ] The previews are saved.

## Report notes

Cover:
- the beat-clock design (one clock drives the audio and the judging, so they never drift)
- judgement windows and combos
- the colour-progress transformation to golden
- the dice burst (sprite-to-particles transformation)
- the flare: additive particles plus a bloom spike plus shake
