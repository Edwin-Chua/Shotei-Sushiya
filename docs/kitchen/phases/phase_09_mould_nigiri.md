# Phase 09 — Cutting counter: Mould and Nigiri complete

**Goal:** Finish the counter visit. Press three rice balls on the beat of shrinking approach rings, top them with the matching slices, and plate the nigiri platter. The finished dish appears at the pass on the map.

**Depends on:** Phases 01–08.

> **As built (2026-11-14).**
> - **Phase 08's stop-gaps are undone.** The counter finishes normally again (the `completes` flag and the "Sashimi sliced!" toast are gone). The fish are used at the slice (`Pantry.consume("slice")`), so the counter's own consume takes nothing and only sets `sashimi_slices = 0` and adds the nigiri. `check_phase_03` plays the real counter again (rushed with F8).
> - **Files.** `MouldStep` is in `stations/counter.py`; `ApproachRing` and `MouldScore` are in `stations/counter_rules.py`, tested in `tests/test_kitchen_steps.py`.
> - **Input timing.** The step keeps its own clock, moved on in each update; a press adds the time since that update (`time.perf_counter`, at most 1/30 s), so it is judged at the moment it happened, not at the next frame. A press right on a window's edge counts.
> - **Layout.** The tub of sushi rice sits at the back left (the "Rice ready!" icon), the rice ball in the middle of the painted board, the three plates of slices in their row from the slice step (moved a little lower), and the geta behind them on the right. Only the slices of the fish in hand can be dragged; they glow, and let go away from the rice they go back to their plate.
> - **Platter.** The geta and the three nigiri are put together with Pillow (`nigiri_platter`) for the dish banner and for the pass on the map (`layout.PASS_DISHES`, between the knife and the plates), where it glints now and then. The geta is a black box until `sushi_geta.png` exists (prompt #18 in `assets_needed.md`).
> - **Not done here.** J1 is still the shared collected chime (Phase 17).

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
