# Phase 09 — Cutting counter: Mould and Nigiri complete

**Goal:** Finish the counter visit. Press three rice balls on the beat of shrinking approach rings, top them with the matching slices, and plate the nigiri platter. The finished dish appears at the pass on the map.

**Depends on:** Phases 01–08.

> **Left over from Phase 08 — undo these when the counter completes:**
> - `CounterStation.completes = False` in `stations/counter.py`: remove it, so closing the visit finishes the station again. The scene's "Sashimi sliced!" toast in `_close_panel` then never shows and can go.
> - The slice step already calls `Pantry.consume("slice")` (`sushi_fish −3`, `sashimi_slices = 3`), but `progress.USES["counter"]` still takes `sushi_fish` too. Change it to take nothing, so the counter's own consume only sets `sashimi_slices = 0` and adds the nigiri; update `test_a_full_evening_uses_everything_and_makes_three_dishes` to consume `"slice"` before `"counter"`.
> - `check_phase_03` uses `practice_at(scene, "counter")` because the real counter could not finish; once it can, decide whether it keeps the practice station (it is rushed with F8 either way).

**Requirement IDs:** S4-F13, S4-G01 (mould row), S4-G07, S4-V04, S4-V07, S4-V16, S4-A04, S4-T05.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §7.4 (the full spec), §7.7, §8.1, §8.2, §9.3, §12.1
- `stations/counter.py` (`SliceStep` from Phase 08), `banner.py`, `progress.py`, `hud.py`, `fx/juice.py`

## Tasks

1. **`MouldStep`** in `stations/counter.py`; `CounterStation.steps = [SliceStep, MouldStep]`. The station now completes normally.
2. **Pure model** (tests in `tests/test_kitchen_steps.py`):
   - `ApproachRing`:
     - durations by piece: 1.2, 1.0 and 0.85 s
     - `judge(press_time)`: ±0.06 s → 3, ±0.13 s → 2, otherwise 1
     - `expired(now)`: no press by 0.2 s after the target → Good (1)
   - `MouldScore`: six press values; `stars() = round_half_up(mean)`.
   - Tests: the window edges, the auto-Good on timeout, the per-piece durations, the stars.
3. **Panel layout**
   - the hangiri icon (rice source) at the top-left
   - the work spot in the centre
   - the three slice plates (from Phase 08) along the bottom
   - the `sushi_geta` on the right
4. **Per piece** (salmon, then red tuna, then white tuna):
   1. A rice ball pops in. It is procedural: a white pixel oval with grain pixels, scaling 0 → 1.1 → 1, with a rice puff.
   2. Ring 1 shrinks onto it. Space or a click judges it. Result:
      - `rice_press`
      - `squash` on the ball (sx 1.2, sy 0.8, back over 0.15 s)
      - a small `grains` puff
      - a pop text
      - on Perfect, `glints` and emit `perfect`
   3. Ring 2 works the same way.
   4. Drag the matching slice from its plate onto the ball. It snaps within 40 px, with a squash and stretch, and is replaced by `<fish>_sushi.png` with glints. The piece slides onto the geta (0.35 s) with `plate_place`.
5. **Dish complete**
   - The geta platter is composited from the board and the three sushi sprites.
   - `DishBanner("Nigiri Sushi", stars)` with jingle J1 (placeholder sound until Phase 17).
   - Emit `dish_completed(dish="nigiri", stars=...)`.
   - `Pantry.consume("mould")`.
   - The HUD dish tracker fills in.
   - On the map, a small platter sprite (scaled-down composite) sits at the pass with a slow `glints` sparkle (no steam: sushi is served cool).
6. **Stand-ins:** if `sushi_geta` is missing, draw a simple plank.
7. **Check tool** (`check_phase_09`):
   - run the counter visit end to end with scripted input
   - assert the dish stars use rice quality, slice and mould as §8.2 says
   - save `09_mould_ring.png`, `09_nigiri_done.png` and `09_map_pass.png`

## Acceptance checks

- [ ] The tests pass.
- [ ] The rings feel fair at 60 FPS: judging uses the time of the input event, not the next frame.
- [ ] The rings speed up per piece; timing out still finishes the piece with Good.
- [ ] The finished platter shows at the pass on the map, and the dish tracker shows the stars.
- [ ] The previews are saved.

## Report notes

Cover:
- the approach-ring timing mechanic and its judgement windows
- squash and stretch for tactile feedback
- the ingredients-to-dish transformation and the map-state persistence (the dish waits at the pass)
