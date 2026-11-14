# Phase 06 — Kama visit: "Choro-choro, pappa"

**Goal:** The first real station. Pour rice and water, follow the traditional heat rhyme on the gas knob, then resist lifting the lid while the rice rests. It ends with a glorious steam reveal.

**Depends on:** Phases 01–05.

> **As built (2026-11-13).**
> - **Rules.** The pure models live in their own file, `stations/kama_rules.py`, so the tests run without arcade. The station is in `stations/kama.py`.
> - **Art (delivered 2026-11-14).**
>   - The backdrop has the burner and a brass gas knob painted in. The pot is placed so its bottom rests on the painted grate, and the fire burns along the painted burner ring.
>   - `kama_open.png` and `kama_lid.png` were drawn in the same frame, so the lid fits the rim when both are drawn at the same spot. The rice, the water and the cooked gloss are still drawn in code inside the painted opening.
>   - The knob is the painted one. Its painted pointer is covered with the face colour, and a pointer that turns with the flame is drawn in its place.
>   - The jug, the scoop and the finger beside the water gauge are images; the heap of rice in the scoop is drawn in code. The props stand on the clear worktop right of the burner, the gauge on the left, and the rhyme and its timeline right of the pot.
>   - What was measured on the pictures (the mouth, the rim, the spout, the bowl, the knuckle line, the knob) is kept as constants at the top of `kama.py`.
>   - A missing file falls back to the art module's usual named stand-in; the hand-drawn Pillow scoop and jug were removed once the images arrived.
> - **Pouring.** The jug glides over the pot and tips to pour, so the stream falls straight into the mouth.
> - **Gas flames.** A "Doom fire" cellular automaton (`fire.py`, pure and tested; drawn by `fx/fire.py`). Its fuel follows the knob, so the flames grow with the flame level and die away in the rest. It replaces the flame particles and the `flame_strip` idea, because effects stay in code.
> - **Sounds.** `sounds.py` plays them by name from `assets/sound_effect/kitchen/`; all of the kama's own files are in.
>   - The boil loop's volume follows the boil. The lid rattle is a second loop that starts at three-quarters boil and grows with it.
>   - `gas_ignite` runs 16 s, so only its first 2.5 s play; each temptation rattle plays the first 0.9 s of the rattle file.
>   - The star ding is pitched a little higher for each star.
>   - The kitchen's music (`kitchen_afternoon.mp3`) starts when the scene opens and stops the other scenes' tracks; it pauses while Settings or the Guide is open.
>
>   Stand-ins made from the game's own sounds remain for any file that goes missing. Loops stop on step end, pause, leaving the view and closing.
> - **Events.** New event `boiled_over` (for the Phase 12 sweat emote). `rice_cooked` triggers the bloom flash, and `lid_lifted_early` the toast; both are handled in the scene.
> - **Earlier checks.** The Phase 02 and 04 checks put the practice station back at the kama, so they still test the framework on its own.
**Requirement IDs:** S4-F10, S4-G01 (kama rows), S4-G06, S4-V03, S4-V04, S4-V06, S4-V08, S4-A04 (kama sounds), S4-T05.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §7.1 (the full spec), §7.7, §8.1 (kama rows), §8.4 (Choro-Choro Pappa), §9.3, §10.3 (temptation lines), §10.4 (rhyme glosses), §12.1
- Code from earlier phases:
  - `stations/base.py`, `panel.py`, `fx/` (presets, juice), `post.py` API
  - `events.py`, `scoring.py`, `progress.py` (`Pantry.consume`), `art.py`
- `game/shared/audio.py` (`SoundEffect(path, volume, speed)`, `play(stop_after=...)`, `LoopingSoundEffect.set_active`)
- `game/app/constants.py` (`WATER_SFX`)

## Tasks

1. **Station module** — `game/locations/kitchen/stations/kama.py`
   - `KamaStation(StationPanel)` with the steps `PourStep`, `HeatStep` and `RestStep`, backdrop `closeup_rice`.
   - Replace the demo station on the kama hotspot. The other hotspots keep the demo station until their phases.
2. **Pure models** at the top of the module, with no `arcade` import inside them:
   - `WaterGauge`: level, pour rate 25 %/s, target 62, auto-stop at 100, `score()`.
   - `HeatRhyme`:
     - the timeline and phase bands from §7.1
     - `update(dt, flame)`, the boil model, time-in-band accumulation
     - boil-over detection, `score()`
   - `RestTemptation`: an 8 s countdown, bait times 2.5 s and 5.5 s, `lift()`, `score()`.
   - Unit tests in `tests/test_kitchen_steps.py`: water scores at the edges (59, 54, 70, 100), band fraction edges, the boil-over cap, rest outcomes.
3. **Pour step**
   - Drag the scoop from the rice sack (`plant/rice.png`, through `art.prop_texture`) to the kama mouth, twice.
   - Each drop is a `grains` burst of about 40 particles, bouncing on the kama rim ellipse; the inner rice level rises (drawn as a pixel ellipse).
   - Then hold the mouse on the jug (or hold Space) to pour:
     - a water stream (particles)
     - ripples on the inner surface (re-use the ring idea from `game/shared/particles.py` `RippleField`, drawn inside the panel)
     - the gauge rises
     - release judges
   - Sound: the existing `WATER_SFX` while pouring (stop on release).
   - Ghost demo: the drag path, then "hold".
4. **Heat step**
   - Lid on: `kama_lid` drops with ease-out-back and `wood_thunk`.
   - **Inputs:** A/D or ←/→ (±0.8/s), the wheel (±0.1 per notch), or dragging the knob. The knob rotates with `flame`.
   - **The burner:** flame particles (or `flame_strip` if delivered) sized by `flame`; `gas_ignite` plays on the first turn.
   - **The timeline strip:** target band, moving playhead and the current flame marker.
   - **Banner:** the rhyme line in romaji with its English gloss (§10.4).
   - **Steam:** a stream whose rate follows `boil`.
   - **Lid rattle** when `boil > 0.75`: sprite jitter ∝ `boil` and `lid_rattle`.
   - **Heat haze:** `post.heat_regions` entry over the pot, strength ∝ `boil`.
   - **Boil-over:**
     - `foam` particles spill over the rim and drip down the pot sides
     - `steam_hiss`
     - a parent sweat emote later (Phase 12)
     - the step is capped at 2★
   - `boil_loop` (a looping sound) with volume ∝ `boil`. It stops on step end, pause and exit.
5. **Rest step**
   - The flame goes out (the flames shrink away) and a countdown ring appears.
   - **At each bait time:**
     - a hard lid rattle and a shake of 2 px
     - emit `lid_bait` (which=1 or 2)
     - a flashing "[E] Lift lid?" prompt for 1.5 s
     - a **placeholder** speech bubble near the panel's top-right with the §10.3 temptation line (Phase 12 replaces it with the parents)
   - **E pressed at any time:**
     - the lid pops up
     - a big `steam_jet` burst
     - emit `lid_lifted_early`
     - 1★, with the toast "A little hard in the middle…"
   - **On waiting:**
     - the lid lifts and slides aside (tween)
     - a large `steam` reveal burst plus `post.flash(0.6, 0.4)`
     - the inner rice turns glossy cooked white with `glints`
     - emit `rice_cooked`
6. **Station completion**
   - `Pantry.consume("kama")` (`processed_rice −1`).
   - On the map: a gentle steam stream from the kama anchor until the hangiri visit is done.
   - Progress advances to `rice_hangiri`.
7. **Stand-ins:** if `kama_open`, `kama_lid`, `rice_scoop` or `water_jug` are missing, draw simple pixel shapes. The closed `kama.png` can be shown with a dark ellipse for the mouth.
8. **F8** completes the current step with 3★ (badge criteria satisfied).
9. **Check tool** (`check_phase_06`):
   - drive each step with simulated input
   - assert the stars for a perfect run and for a sloppy run, and the boil-over cap
   - save `06_kama_pour.png`, `06_kama_heat.png` (shaders on, heat haze and steam visible) and `06_kama_reveal.png`

## Out of scope

Real parents (Phase 12) and the final audio mix (Phase 17).

## Acceptance checks

- [ ] The pure-model tests pass, along with all other tests.
- [ ] A first-time player finishes the visit in about 35 s.
- [ ] Holding the flame high in the roar phase makes the lid rattle harder and can boil over. The step is then capped at 2★.
- [ ] Both temptation moments appear. Lifting early gives 1★ and the steam whoosh; waiting gives 3★ and the reveal.
- [ ] Every visual effect disappears with F5, while the gauges and indicators still work.
- [ ] The boil loop never keeps playing after pause or exit.
- [ ] The previews are saved.

## Report notes

Cover:
- the cultural rhyme turned into a mechanic
- the first-order lag boil model and how steam, rattle and haze all read from it
- the "anti-input" temptation mechanic
- the rice reveal as a food-transformation effect
