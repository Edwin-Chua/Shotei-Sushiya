# Phase 07 — Hangiri visit and Rice Ready

**Goal:** Split the cooked rice — sushi rice into the hangiri, plain rice into the ohitsu — then season it with vinegar and fan it to skin-warm while the steam blows sideways. It ends with the "Rice Ready!" moment.

**Depends on:** Phases 01–06.

> **As built (2026-11-14).**
> - **Files.** The station is `stations/hangiri.py`; the pure models are in `stations/hangiri_rules.py`, tested in `tests/test_kitchen_steps.py`.
> - **The bench.** Both steps share one `RiceBench`:
>   - the kama of cooked rice on the painted burner (the same `KamaPot` as the kama visit, drawn without the gas knob)
>   - the hangiri at the front of the worktop, and the ohitsu just behind it
>   - the rice in each container is drawn in code as chunky pixels: the tub's opening sunk below the rim, so the far wall shows above it and the near rim hides its front edge. Each scoop raises it, and the kama empties as the rice goes out
> - **The paddle.** There is no separate shamoji image: the wooden rice scoop from the kama visit doubles as the paddle. It rests in the kama, and while carried its bowl follows the mouse.
> - **Spills.** The paddle's speed is smoothed over 0.05 s, so one jerky frame alone is not a spill. A scoop let go over both containers goes into the one whose opening is nearer.
> - **Vinegar.** The bottle glides over the tub and tips, like the jug in the kama visit. The water clip loops while pouring and stops on release, instead of a one-shot cut at 0.8 s.
> - **Fan.** The uchiwa picture is mirrored so it leans in from the right, and it swings round the end of its handle. Each stroke is a gust on the panel's particle layer (`ParticleSystem.gust`), which pushes all the steam.
> - **Rice Ready.** The banner's icon is the hangiri picture with the same pixel rice composited into it with Pillow. J1 is left for Phase 17: the banner still plays the shared collected chime.
> - **Map.** After the visit, the same pixel rice (3 px pixels, like the painting) lies in the front hangiri on the map (`layout.HANGIRI_OPENING`, measured inside its rim) and steams while the dishes are cooked.

**Requirement IDs:** S4-F11, S4-G01 (hangiri rows), S4-G06, S4-V03, S4-V04, S4-V16 (map rice mound), S4-A04, S4-T05.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §7.2 (the full spec), §7.7, §8.1, §9.2, §9.3, §12.1
- `game/locations/kitchen/stations/kama.py` — the pattern to follow (pure models, steps, effects, sounds, events)
- `fx/particles.py` (wind impulses), `post.py`, `banner.py`, `hud.py` (rice line), `progress.py`

## Tasks

1. **Station module** — `game/locations/kitchen/stations/hangiri.py`
   - `HangiriStation` with `SplitStep` and `SeasonStep`, backdrop `closeup_rice`. Replace the demo station on the hangiri hotspot.
2. **Pure models** (unit-tested in `tests/test_kitchen_steps.py`):
   - `SplitCounter`:
     - targets: hangiri 3, ohitsu 2
     - `drop(container)`, which refuses a full container
     - `spill()`, plus the speed rule `is_spill(speed_px_s)` with a threshold of 1600
     - `score()`
   - `VinegarGauge`: rate 30 %/s, zone 45–60, `score()`.
   - `FanCooling`:
     - starts at 70 °C
     - a valid stroke needs a different key from the previous one
     - normal strokes cool by 1.6 °C; frantic strokes (gap < 0.18 s) cool by 3.2 °C and mark dryness
     - steady strokes are those with a gap of 0.25–0.5 s
     - band 30–38 °C
     - auto-finish at 15 s
     - `score()`, `gloss`
   - Tests:
     - the spill threshold
     - full-container refusal
     - vinegar edges
     - temperature after N strokes
     - frantic detection
     - the fan-score cases
     - step stars equal `round_half_up(mean)`
3. **Split step**
   - Drag from the kama (cooked rice, from Phase 06) with the `shamoji` cursor. A clump sprite (procedural white mound) attaches to the paddle, and a `steam` trail is emitted along the carry path.
   - Releasing over a container drops it, with a landing puff and `rice_scoop`. The container's counter ticks up, and a full container shakes with the toast "Full!".
   - A speed spill drops the clump: a `grains` burst falls with bounce, there is a spill pop "Oops!", and the player scoops again.
   - When the ohitsu reaches 2/2, `ohitsu_lid` drops on with `wood_thunk`, and a small steam wisp escapes from the rim for 1 s.
4. **Season step**
   - **Vinegar:** hold on `vinegar_bottle`. The bottle tilts with ease, a shimmering stream of pale-amber droplets with `glints` pours, and the gauge rises. Sound: `WATER_SFX` with `stop_after=0.8`. Release judges.
   - **Fan:** the `uchiwa` appears.
     - Each valid stroke:
       - swings the fan ±25° (tween)
       - plays `fan_whoosh` with speed ∝ stroke rate
       - calls `fx.world/panel wind impulse` (±220 px/s, decaying), so the steam visibly blows sideways
     - The steam emission rate follows `(T − 30) / 40`.
     - The thermometer shows T, with the green band labelled "hitohada — skin-warm".
     - Space finishes.
     - When `gloss` ≥ 0.8, a glint band sweeps across the rice (sprite mask or a bright moving strip in the panel effects layer).
5. **Rice Ready:**
   - `DishBanner`-style popup "Rice Ready!" with an icon composited from `hangiri.png` plus a white rice mound
   - jingle J1 placeholder (`COLLECTED_SFX` until Phase 17)
   - emit `rice_ready`
   - `Pantry.consume("hangiri")` (`hangiri_cooled_rice = True`)
   - the HUD rice line appears
   - the kama's map steam stops
   - on the map, the hangiri anchor shows a white pixel rice mound with a gentle steam stream
   - progress moves to `dishes`
6. **Stand-ins** for `shamoji`, `uchiwa`, `vinegar_bottle`, `ohitsu_open` and `ohitsu_lid` when missing.
7. **Check tool** (`check_phase_07`):
   - drive a perfect run and a sloppy run
   - assert the results and the inventory
   - save `07_split.png`, `07_fan.png` (steam visibly displaced) and `07_rice_ready.png`

## Acceptance checks

- [ ] The tests pass.
- [ ] Spills happen only with fast drags. A full container refuses extra scoops.
- [ ] Fanning visibly pushes the steam the way the fan swings. Frantic fanning overshoots below 30 °C and scores lower.
- [ ] After the visit, the HUD rice line, the map rice mound and the banner all appear, and the dish stations start glowing.
- [ ] F5 hides the effects while the gauges keep working. No sound keeps playing after exit or pause.
- [ ] The previews are saved.

## Report notes

Cover:
- the authentic split between sushi rice and plain rice as a resource mechanic
- the wind-impulse particle field (user input moves the steam)
- the temperature model and rhythm-steadiness scoring
- the gloss glint as a "perfect" reward effect
