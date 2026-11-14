# Phase 03 — Progress, HUD and scoring

**Goal:** Build the real game skeleton: the stage machine, rice-first gating, the pantry on the real `GameState`, every scoring rule with unit tests, the HUD, the Tab checklist and the dish banner.

**Depends on:** Phases 01–02.
**Requirement IDs:** S4-F05 (stage gating), S4-F08, S4-F09, S4-F23, S4-G01–G04 (logic), S4-G05, S4-G08, S4-T05, S4-D01 (`--stage`).

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §5.2, §8 (all), §9 (all), §11.2, §13
- Code:
  - `game/app/session.py` (`Inventory` fields)
  - `game/shared/journal/documents.py` (`DocumentPopup(MENU, state)`)
  - `game/locations/restaurant/scene.py` — `_objective`, `_draw_objective` (copy the look), document opening and key handling for Tab/I
  - `game/shared/widgets/collection.py` (`CollectionPopup`, `_draw_banner`)
  - `game/app/constants.py` (palette) and `game/shared/text.py` (`game_font()`)

## Tasks

1. **Scoring** — `game/locations/kitchen/scoring.py` (pure Python, no `arcade` import)
   - `round_half_up(x)`.
   - Step-score helpers implementing every row of proposal §8.1 exactly (e.g. `score_water(level)`, `score_band_fraction(fraction, boiled_over)`, `score_spills(n)`, `score_line(distance_px, coverage)`, `score_timing(offset_s, windows)`, `score_doneness(d)`, `score_needle(offset)`, `score_tilt(t)`, `score_mistakes(n)`, `score_hits(values)`).
   - `rice_quality(results)`, `dish_stars(dish, results, rice)`, `happiness(dish_stars)`, `feast_rank(h)` returning a key and a display name, and `badges(results)` returning earned badge keys, as in §8.2–8.4.
   - Every threshold is a named constant with a `# proposal §8.1` comment.
2. **Progress** — `game/locations/kitchen/progress.py` (pure Python)
   - **`KitchenProgress`:**
     - stage values `intro`, `rice_kama`, `rice_hangiri`, `dishes`, `dusk`, `serve`, `feast`, `scorecard`
     - `available_stations()`
     - `complete_station(station_id, results)`, which stores the `StepResult`s and advances the stage (after the third dish → `dusk`)
     - `lanterns_lit()` → `serve`
     - `start_feast()` → `feast`
     - `show_scorecard()`
     - `objective()` text per §11.2; in the dishes stage it lists only the dishes still missing
     - `dish_results()` for the scorecard
   - **`Pantry(state)`:**
     - `top_up()` raises the real `state.inventory` to the §9.1 minimums and returns what was added
     - `consume(event)` applies the §9.3 changes
     - `reset_for_replay()`
     - `rice_portions()` returns sushi rice (bool) and plain rice (0–2)
3. **Tests**
   - `tests/test_kitchen_scoring.py`:
     - every threshold edge on both sides
     - rounding (2.5 → 3, 1.49 → 1)
     - dish formulas
     - rank boundaries (4/5, 6/7, 8/9)
     - each badge, including the misses-break-Knife-Master rule
   - `tests/test_kitchen_progress.py`:
     - rice first (dish stations unavailable before rice)
     - dishes in any order
     - dusk only after all three
     - the top-up changes the **same** `GameState` object
     - consumption amounts
     - replay reset
     - objective text for each stage
4. **HUD** — `game/locations/kitchen/hud.py` (proposal §13)
   - **Objective plate:** the restaurant's look and sizes, sliding in from the left (0.3 s) when the text changes.
   - **Dish tracker (top-right):** existing dish sprites at about 56 px through `art.prop_texture`. Grey and dim until the dish is done, then three small stars filled by its stars (procedural pixel stars until `ui/stars.png` exists).
   - **Rice line:** `Sushi rice ✓ · Plain rice ●●`.
   - **Pantry strip (bottom-left):**
     - icons: `plant/rice.png`, `salmon_slices.png`, `beef.png`, `animal/egg.png`, `plant/carrot.png`
     - each with a count
     - a count that changes flicks (scale 1.3 → 1, 0.2 s)
   - **Key hints (bottom-right).**
   - **Toasts:** short centre-top messages. They are used by later phases.
   - The HUD hides while a panel is open.
5. **Dish banner** — `game/locations/kitchen/banner.py`
   - `DishBanner(CollectionPopup)` that draws "<Label> complete!" plus a star row instead of "Collected!".
   - Override inside the kitchen. **Do not edit `collection.py`.**
6. **Wiring** — `KitchenScene`
   - Create `KitchenProgress` and `Pantry`; call `top_up()` on first show.
   - Only the stations in `available_stations()` glow and accept Hold E.
   - The demo station completes whichever station it is opened from, so the flow can be walked:
     - map the demo station to every hotspot for now
     - each later phase replaces its own hotspot
   - On dish completion: show the `DishBanner`; apply `Pantry.consume`.
   - **Tab / I** opens `DocumentPopup(MENU, state)` when `state.has_menu`, with the restaurant's input precedence; Esc or Tab closes it.
   - **F7** (presenter) now advances to the next stage's station, auto-completing the current one with 3★ results.
7. **`--stage`** in `dev/run_kitchen.py`: jump to `kama`, `hangiri`, `dishes`, `dusk`, `serve` or `feast` by auto-completing the earlier stages with presenter 3★ results.
8. **Check tool** (`check_phase_03`):
   - run the whole stage flow with presenter completions
   - assert the stage order and the inventory changes
   - save `03_hud.png` (mid-progress, with some stars) and `03_checklist.png`

## Out of scope

Real minigames, effects and parents. The scorecard UI comes in Phase 15; this phase only computes its data.

## Acceptance checks

- [ ] The new tests and all existing tests pass.
- [ ] The HUD is readable in the 1280×720 window and in fullscreen.
- [ ] Walking the flow in `dev.run_kitchen` (with F7 or the demo station):
  - rice stations come first
  - then any dish order
  - then the objective reads "light the lanterns" at dusk
- [ ] The console prints the pantry top-up. Tab shows the checklist, and its dish counts change after each dish.
- [ ] `--stage dishes` starts with rice done.
- [ ] `check_kitchen.py` saves the `03_*.png` previews and passes.

## Report notes

Cover:
- the gamification model (step stars → rice quality → dish stars → happiness → rank; hidden badges)
- pure-logic modules with unit tests
- the HUD design choices, including consistency with Scene 1's objective plate
