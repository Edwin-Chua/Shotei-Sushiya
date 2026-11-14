# Phase 14 — Lighting arc and lanterns

**Goal:** The kitchen's light tells the story of the day. Afternoon sunbeams with drifting dust become golden hour, then sunset, then dusk as dishes are finished. The player then lights the lanterns in a cascade of glows and chimes that turns the room to night.

**Depends on:** Phases 01–13.
**Requirement IDs:** S4-F18, S4-V10, S4-V14, S4-V15, S4-D02 (F9).

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §12.4 (keyframes table), §11.3 (step 1, dusk and lanterns), §11.2 (objectives), §12.6 (ambience hook)
- Code:
  - `game/locations/kitchen/post.py` (grade, lights, flash, fallback)
  - `fx/` (`dust_motes`, `sparks`), `layout.py` (lantern positions, shoji window), `sequence.py`
  - `game/locations/restaurant/scene.py` `_draw_lanterns` / `_draw_lighting` — the team's flicker and sunbeam style to build on

## Tasks

1. **Lighting** — `game/locations/kitchen/lighting.py`
   - Keyframes from §12.4: `afternoon`, `golden`, `late_golden`, `sunset`, `dusk`, `night`. Each has a grade tint, brightness, vignette, sunbeam strength, lantern-light strength and ambience mix.
   - `set_key(key)` starts a 3.5 s smoothstep transition, and emits `time_of_day_changed(key)` (used by Phase 17).
   - Hooks:
     - `rice_ready` → `golden`
     - first `dish_completed` → `late_golden`
     - second → `sunset`
     - third → `dusk`
     - `lanterns_lit` → `night`
   - Every frame, write the interpolated values into `post.grade` and `post.lights`. The fallback path reads the same values.
2. **Sunbeams and dust**
   - Slanted additive polygons fall from the left shoji window rectangle (`layout.py`) down to the right across the floor. Draw them in the world effects layer, so they come out as chunky pixels, with soft dithered edges.
   - They breathe slowly (alpha ±20 % over about 6 s).
   - `dust_motes` drift slowly inside the beams.
   - The strength follows the keyframe; they are gone by `dusk`.
3. **Lanterns**
   - Each lantern in `layout.py` has a light: warm colour (255, 190, 120), radius about 220 px (smaller for distant houses), and a two-sine flicker like the restaurant's (0.9–1.05). Lights are off until lit.
   - The lights are added over the player too. In Phase 05 a daylight test pool at the entrance washed the player out, so keep them off before `dusk` and check the player still reads clearly when standing under the entrance lantern at night.
   - `WorldCamera.to_screen(x, y)` gives a lantern's screen position and the zoom, so the pools follow the camera.
   - At `dusk`, the entrance-post lantern gets the station glow and a "Hold E — Light the lanterns" prompt. The objective is the §11.2 dusk text.
   - **When the hold completes,** a cascade lights one lantern every 0.25 s, ordered by distance from the entrance. Each lantern:
     - fades its light in over 0.4 s
     - gets a `sparks` burst at the lantern
     - fires `post.flash(0.25, 0.2)`
     - plays `lantern_light` with speed rising from 1.0 to 1.5 through the cascade (placeholder: the click sound at those speeds)
   - **After the last lantern:** emit `lanterns_lit` → `night` → stage `serve`.
4. **Fallback** (no shaders): the grade becomes a multiply rectangle, the lights become additive radial sprites, and the sunbeams stay as they are (already additive polygons).
5. **F9** cycles the keyframes for the demo without changing progress. Show a toast with the key name.
6. **Check tool** (`check_phase_14`):
   - force each key, then save `14_afternoon.png`, `14_sunset.png`, `14_dusk.png` and `14_night_lanterns.png` (after a forced cascade)
   - repeat one of them with the fallback forced

## Acceptance checks

- [ ] The room visibly changes through the day as dishes are finished. The transitions are smooth, never sudden.
- [ ] The afternoon sunbeams with dust motes look like part of the painting, not a filter.
- [ ] At dusk, the entrance lantern is the obvious next step. The cascade is satisfying: staggered glows, rising chimes and bloom.
- [ ] The night view reads as warm and cosy, not just dark.
- [ ] F9 cycles; F5 and F6 behave; the fallback works.
- [ ] The previews are saved.

## Report notes

Cover:
- the lighting arc as narrative ("effects that contribute meaningfully")
- keyframe interpolation with smoothstep
- point lights with flicker
- sunbeams with particles
- the user-triggered lantern cascade
