# Phase 08 — Cutting counter: Slice

**Goal:** Slice three fish blocks (salmon, red tuna, white tuna) by swiping the mouse along cut lines. The knife leaves a slash trail along the real mouse path, and every cut answers with droplets, a thunk, a shake and, on Perfect, a freeze-frame.

**Depends on:** Phases 01–07.

> **As built (2026-11-14).**
> - **Files.** The station is `stations/counter.py`, the pure models are in `stations/counter_rules.py` (tested in `tests/test_kitchen_steps.py`), and the slash trail is `fx/trail.py`.
> - **Whole fish first (the user's addition).** Each fish arrives whole, as caught in the fishing scene, head to the left. Two upright cuts take off the head and the tail, then one flat cut runs along its back (`make_fillet_lines`). The head and tail slide away while the body crossfades into the block, which is then sliced as specified. The three fillet cuts are judged and scored like the block's lines, so a visit has 19 cuts. The white tuna's timers apply only to its block.
> - **Swipe judging.** A stroke is resampled every 4 px along its length before it is measured, so a slow part of the stroke does not count more than a quick one. Strokes under 20 px are clicks and are ignored.
> - **Layout.** The block sits in the middle of the cutting board painted into the backdrop; finished slices line up on the clear worktop to its right (there is no plate picture), not along the bottom.
> - **White tuna.** Its four lines show one at a time, each with its own 2.5 s ring, rather than all four timers at once.
> - **Trail.** It is drawn with Pillow into a picture a quarter of the panel's size and shown four times bigger with crisp pixels and additive light, like the gas fire's texture. There is no separate pixel layer.
> - **Knife.** It replaces the mouse pointer while slicing (the pointer is hidden, and shown again on pause, at the end of the step and on leaving).
> - **Art.** The whole fish, the blocks and the knife are placeholders drawn with Pillow until `salmon_whole`, `red_tuna_whole`, `white_tuna_whole`, `salmon_block`, `red_tuna_block`, `white_tuna_block` and `knife` exist (prompts #11–17 in `assets_needed.md`). Once the whole fish are in, `HEAD_CUT` and `TAIL_CUT` in `counter_rules.py` may need moving to each picture's gills and tail.
> - **Not finished yet.** `CounterStation.completes = False`: the visit ends after slicing, the scene shows "Sashimi sliced!" and does not finish the station, so the counter stays open and re-opening restarts the slicing. The slice step itself uses up the fish (`Pantry.consume("slice")`: `sushi_fish −3`, `sashimi_slices = 3`). `check_phase_03` puts the practice station back at the counter so the whole evening's order can still be checked.

**Requirement IDs:** S4-F12, S4-G01 (slice row), S4-G07, S4-V04, S4-V05, S4-V07, S4-A04, S4-T05.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §7.3 (the full spec), §7.7, §8.1, §8.4 (Knife Master), §9.3, §12.1
- `stations/kama.py` and `stations/hangiri.py` (patterns), `fx/juice.py` (shake, hit-stop, pop text), `fx/pixel_layer.py`

## Tasks

1. **Station module** — `game/locations/kitchen/stations/counter.py`
   - `CounterStation` with `SliceStep` now; Phase 09 adds `MouldStep` to the same station.
   - Backdrop `closeup_counter` (its painted board is the cutting surface).
   - Until Phase 09 the visit ends after slicing, and the station is **not** marked complete: re-opening restarts it. Note this in your summary.
2. **Pure models** (tests in `tests/test_kitchen_steps.py`):
   - `CutLine`: endpoints, `length`.
   - `evaluate_swipe(points, line)`:
     - coverage = the extent of the points projected onto the line, divided by the line's length
     - mean perpendicular distance
     - returns `Perfect`/`Great`/`Good`/`Miss` using the §7.3 thresholds (coverage ≥ 0.8; ≤ 8 / 18 / 30 px)
   - `match_line(points, lines)`: the nearest visible uncut line to the stroke's midpoint.
   - `make_lines(block_rect, n, rng)`: evenly spaced between 20 % and 80 %, tilted 12–18° (alternating), extending 12 px past the block edges.
   - `SliceScore`:
     - line grades plus misses
     - `stars()` = `round_half_up(mean)`, minus 1 when misses ≥ 3 (minimum 1)
     - `knife_master` (all lines Perfect and misses == 0)
   - Tests: straight versus wobbly versus short swipes, reversed direction, matching the nearest line, the miss penalty, the badge.
3. **Blocks and twists**
   - The salmon block shows all 3 lines.
   - The red tuna block shows 3 lines, each appearing only after the previous cut.
   - The white tuna block has 4 lines, each with a 2.5 s timer ring. When a ring expires, the line is cut automatically and scores Good, with no trail.
   - Each block is about 360 px wide and centred on the painted board.
   - The next block slides in from the right (0.4 s, ease-out).
4. **Knife and trail** — `game/locations/kitchen/fx/trail.py`
   - The `knife` sprite follows the cursor with its tip at the cursor, and rotates toward the drag direction while dragging.
   - The trail keeps the stroke points from the last 0.35 s and draws a tapered strip in the **panel effects layer**:
     - white core with an aqua edge, additive
     - width and alpha fall with age
     - so the trail itself is chunky pixels
   - Record points on every `on_mouse_drag`. Interpolate across large gaps, so fast swipes still make a continuous trail.
5. **On a valid cut:**
   - split the block texture at the line into strips (Pillow crops of the block image, cached); the strips slide apart 6–10 px with ease-out
   - `juice` droplets in the fish colour (8–12) along the line
   - `knife_slice` with ±4 % pitch
   - `fx.shake(3 px, 0.12 s)`
   - **Perfect** additionally: `fx.hitstop(0.05)`, a `glints` burst at the line end, `PopText("Perfect!")`, and emit `perfect`
   - **Miss:** a "Try again" pop; the line stays
6. **Block finished:**
   - crossfade over 0.4 s from the strips to `<fish>_slices.png` with glints
   - the plate slides down to the bottom row
7. **Step end:**
   - `Pantry.consume("slice")` (`sushi_fish −3`, `sashimi_slices = 3`)
   - record `details={"lines": [...], "misses": n, "knife_master": bool}` for the badge logic
8. **Stand-ins:** if a fish block image is missing, draw a coloured rounded pixel rectangle with fat stripes. If the knife is missing, draw a simple pixel blade.
9. **Check tool** (`check_phase_08`):
   - feed synthetic swipe paths (perfect, sloppy, missing)
   - assert the grades and the stars
   - save `08_slice_trail.png` (mid-swipe, trail visible) and `08_slices_done.png`

## Acceptance checks

- [ ] The tests pass.
- [ ] Swiping feels responsive. The trail follows the actual path, including curves, and fades within about 0.35 s.
- [ ] Perfect cuts get the freeze-frame and glint; sloppy cuts score lower; short swipes miss.
- [ ] The red tuna's lines appear one by one, and the white tuna's timer rings work.
- [ ] Each block turns into its slices art.
- [ ] F5 hides the trail and the effects, while the cut lines and judging still work.
- [ ] The previews are saved.

## Report notes

Cover:
- swipe recognition (projection coverage plus mean perpendicular distance)
- the slash-trail rendering (age-based taper, additive, pixel layer)
- hit-stop and screen shake as "game feel"
- the block-to-slices food transformation
- the difficulty ramp across the three fish
