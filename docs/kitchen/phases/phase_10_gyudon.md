# Phase 10 — Stove: Gyudon

**Goal:** Sear three beef slices that visibly brown (flip each at the golden moment), pour the sauce for a steam explosion, crack an egg dead-centre, and slide everything onto a bowl of rice.

**Depends on:** Phases 01–09.
**Requirement IDs:** S4-F14, S4-G01 (gyudon rows), S4-G06, S4-V03, S4-V04, S4-V06, S4-V08, S4-A04, S4-T05.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §7.5 (the full spec), §7.7, §8.1, §8.4 (Sunny Side Up), §9.3, §10.3 (charred line), §12.1
- `stations/kama.py`, `stations/counter.py` (patterns), `fx/presets.py`, `post.py` (heat regions, flash), `banner.py`

## Tasks

1. **Station module** — `game/locations/kitchen/stations/gyudon.py`
   - `GyudonStation` with `SearStep`, `EggStep` and `SlideStep`, backdrop `closeup_stove`.
   - Replace the demo station on the stove-left hotspot.
2. **Pure models** (tests in `tests/test_kitchen_steps.py`):
   - `BeefSlice`:
     - doneness `d` rises by 0.22/s
     - `flip()` scores 3 / 2 / 1 per §7.5
     - charred at `d` ≥ 1.0 → automatic flip, score 1, `charred = True`
     - the second side finishes 2 s after the flip
   - `Needle`: period 1.1 s, offset in −1…1, `judge()` (≤ 0.08 → 3, ≤ 0.20 → 2, otherwise 1).
   - `Tilt`: 0 → 1 over 1.6 s while held; `judge()` per §7.5; `splash` when > 0.90.
   - Tests: the flip window edges, the charred path, needle edges, tilt edges and splash.
3. **Sear step**
   - **The pan:** `frying_pan_empty` on the burner, with a burner flame (`fx/fire.py` `PixelFire`, as under the kama, its strength following the heat) and a heat region over the pan (`post.heat_regions`).
   - **Placing slices:** drag `beef_slice_raw` slices from the raw plate (`beef_slice.png`) into three drop spots. Each landing gives:
     - `sizzle_burst`
     - an `oil_splatter` burst and a `smoke` puff
     - `sizzle_loop` starts, with volume ∝ the number of slices cooking
   - **Doneness ring:** around each slice, with the gold zone marked.
   - **Browning:** a colour multiply lerps from (255, 255, 255) to (150, 95, 70) as `d` goes from 0 to 0.85, and to (60, 40, 35) when charred. This is the food-transformation effect.
   - **Click a slice to flip it:**
     - `scale_y` goes 1 → 0 → 1 over 0.25 s, switching to the browned tint at the midpoint
     - an `oil_splatter` pop
     - a pop text for the grade
   - **Charred:** `black_smoke` puffs; emit `beef_charred` (Phase 12's Dad coughs). Until Phase 12, show a placeholder bubble "*cough* …smoky!".
   - **Sauce:** when all three slices are done, the `sauce_jug` slides in. Clicking it gives:
     - a pour tween (1 s) with a brown droplet stream
     - a big `steam_jet` burst (about 60 particles) plus `post.flash(0.5, 0.3)`
     - the sizzle surges, then settles into small `foam` simmer bubbles
4. **Egg step**
   - `egg.png` hovers above the pan; the needle bar sits below it.
   - Space judges:
     - `egg_crack`
     - the `eggshell_halves` (sheet sliced 2×1) fly apart with spin and gravity, plus a `dice` burst of cream-coloured fragments
     - the egg drops into the pan with a white droplet splash
   - The egg is drawn in code:
     - the yolk is an orange-yellow pixel disc, or a smeared blob on Good
     - the white is an irregular pixel blob whose colour lerps from translucent bluish (alpha 120) to opaque white over 2 s, with tiny bubbles
   - A Perfect crack sets `details["sunny_side_up"] = True`.
5. **Slide step**
   - `bowl_empty` appears, then fills with rice: `bowl_rice` with a steam puff, and the HUD plain-rice dot empties.
   - Drag the pan by its handle over the bowl, so the target zone highlights. Hold to tilt; the tilt gauge shows.
   - Release: the contents (slices plus egg, as one group) slide along a Bézier arc into the bowl (0.5 s). A splash on a high tilt gives brown droplets.
   - Landing gives a `steam` puff, then `gyudon.png` pops (scale 0.6 → 1.12 → 1.0) with glints.
6. **Dish complete**
   - `DishBanner("Gyudon", stars)` and J1.
   - Emit `dish_completed(dish="gyudon", ...)`.
   - `Pantry.consume("gyudon")`.
   - On the map, a small gyudon sprite at the pass with a gentle `steam` stream.
   - All gyudon loops stop on exit and pause, and the heat region is removed.
7. **Stand-ins** for every new gyudon item.
8. **Check tool** (`check_phase_10`):
   - perfect and sloppy runs, including one charred slice
   - save `10_sear.png` (browning visible on different slices, smoke, haze), `10_egg.png` and `10_gyudon_done.png`

## Acceptance checks

- [ ] The tests pass.
- [ ] The three slices brown visibly at their own pace. A late flip chars a slice, with black smoke.
- [ ] The sauce produces the biggest steam moment so far.
- [ ] The egg white sets from clear to white. A Perfect crack keeps the yolk whole.
- [ ] Sliding too far splashes sauce. The final bowl pops into the gyudon art, and the dish appears steaming at the pass.
- [ ] F5 hides the effects, but the doneness rings, needle and tilt gauge stay. No loop survives exit or pause.
- [ ] The previews are saved.

## Report notes

Cover:
- browning as a per-sprite colour lerp driven by a doneness model
- event spikes (sauce steam explosion with a bloom flash)
- the egg-white "set" transformation
- slide arcs with Bézier easing
