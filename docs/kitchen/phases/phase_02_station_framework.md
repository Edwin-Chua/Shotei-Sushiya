# Phase 02 — Station framework

**Goal:** Holding E at a glowing station zooms the camera in and opens a close-up panel. The panel runs its steps, each returning 1–3 stars, then closes back to the kitchen. An event bus lets later phases react to anything that happens. Presenter keys F7 and F8 work.

**Depends on:** Phase 01.
**Requirement IDs:** S4-F05, S4-F06, S4-F07, S4-F24 (pause inside panels), S4-G05 (result beat), S4-V13 (zoom transition), S4-V16 (station glow), S4-D02 (F7/F8).

## Read first

- `docs/kitchen/README.md` (ground rules)
- `docs/kitchen/proposal.md` §5.2–5.4, §7.7, §15.2–15.3
- Code:
  - `game/shared/interaction.py` (`HoldPrompt.update(dt, in_range, held_seconds)`, `HoldPrompt.draw(x, y)`)
  - `game/shared/player/controls.py` (`interact_held`, `interact_seconds`)
  - `game/app/render.py` and `game/app/window.py` — the canvas `Camera2D`, mouse events already converted to canvas coordinates
  - `game/screens/showcase.py` (`ShowcaseArt.frame`) — wood and parchment frames you may reuse
  - `game/shared/widgets/sparkle.py`

## Tasks

1. **Events** — `game/locations/kitchen/events.py`
   - `KitchenEvents` with `subscribe(name, callback)`, `unsubscribe`, `emit(name, **data)`, and constants for every event name in proposal §5.4.
   - Callbacks run synchronously. An exception in one subscriber is caught and printed so it cannot break the game loop.
2. **Results type** — `game/locations/kitchen/scoring.py` (minimal now; Phase 03 adds the maths)
   - `@dataclass StepResult(station: str, step: str, stars: int, perfect: bool = False, details: dict = field(default_factory=dict))`, with `stars` clamped to 1–3.
3. **Steps and panels** — `game/locations/kitchen/stations/base.py`
   - **`Step`:**
     - Class attributes: `id`, `title`, `instruction`, and `demo` (a description of the ghost demo — a list of cursor waypoints, or a key name to pulse).
     - Methods: `start(ctx)`, `update(dt)`, `draw()`, `on_key_press` / `on_key_release`, `on_mouse_press` / `drag` / `release` / `motion` / `scroll`.
     - State: `finished`, `result`.
     - `ctx` gives the step its panel rectangle, `events`, `fx` (a no-op stub until Phase 04), the `state`, and `force_perfect()` for F8.
   - **`StationPanel`:**
     - `id`, `title`, `backdrop` (a manifest name), `steps`.
     - States: `entering` → `running` → `result_beat` → (next step) → `summary` → `exiting` → `closed`.
     - Calls `on_complete(results)` once.
     - Emits `station_opened`, `step_started`, `step_finished`, `station_closed`.
4. **Panel drawing** — `game/locations/kitchen/panel.py`
   - **Frame:** the panel's inner area is about 1520×840, centred. Draw a wood-and-parchment frame matching the game's UI; reuse `ShowcaseArt.frame` if it fits, otherwise draw it in the same palette.
   - **Backdrop:** from the manifest. Stand-in: procedural wood planks plus a back-wall gradient.
   - **Header and footer:** a header with the station title, step title and step dots; an instruction line at the bottom.
   - **Ghost demo:**
     - a procedural pixel-hand cursor that follows the step's waypoints, or a pulsing key cap
     - shown for 2 s or until the first input
   - **Result beat (~0.8 s):** stars appear one by one with a "Good / Great / Perfect" pop. A placeholder ding uses the shared click sound with rising speed until Phase 17.
   - **Station summary (1.5 s):** every step's stars.
5. **Camera** — `game/locations/kitchen/camera.py`
   - A world `Camera2D` that shares the canvas camera's viewport and projection and adds zoom and position tweens.
   - **Enter:** zoom 1.0 → 1.8 onto the station's map anchor over 0.45 s (ease in-out), while a darkening overlay ramps to 55 %. The shader blur replaces the darkening in Phase 05.
   - **Then:** the panel scales 0.92 → 1.0 with fade over 0.25 s.
   - **Exit:** the reverse, 0.35 s.
   - Input is ignored during transitions.
   - Must keep working after an F11 fullscreen toggle (re-sync the viewport as `sync_canvas_camera` does).
6. **Map glow and prompts**
   - Each active station draws a pulsing golden ellipse ring at its anchor, with slow sparkle glints using `draw_sparkle` for now. It gets brighter when the player is in range.
   - A `HoldPrompt` labelled "Hold E — <Station>" floats over the anchor.
   - The range test uses the stand spot (radius about 110 px).
7. **Temporary demo station** — `game/locations/kitchen/stations/demo.py`
   - Two trivial steps: "Press Space" → 3★; "Click anywhere" → 2★.
   - Mapped to the kama hotspot so the framework can be tested. Phase 06 removes it.
8. **Presenter** — `game/locations/kitchen/presenter.py`
   - **F7:** teleport the player to the next available station's stand spot and open it (with a single station for now, open the demo station).
   - **F8:** finish the current step with 3★ (`details["presenter"] = True`).
9. **Input routing** — `KitchenScene` per proposal §15.3:
   - An open panel gets key and mouse input first.
   - Esc opens pause and freezes the panel without closing it.
   - There is no leaving a visit mid-way.
10. **Check tool:** add `check_phase_02` to `tools/check_kitchen.py`:
    - walk to the kama spot
    - simulate holding E until the prompt completes
    - drive the demo steps with simulated input
    - assert the results and that the panel closed
    - save `02_transition_mid.png` (captured mid-zoom) and `02_panel.png`

## Out of scope

Real stations, scoring maths, HUD, particles and shaders.

## Acceptance checks

- [ ] Tests pass.
- [ ] In `dev.run_kitchen`, the kama spot glows. Holding E shows the ring filling, then the camera zooms in and the panel opens.
- [ ] The demo steps run with their ghost demos, star result beats and summary, then the panel closes with the reverse zoom.
- [ ] Esc inside a panel pauses (nothing moves). Resuming continues the same step.
- [ ] F7 jumps and opens; F8 finishes the current step with 3★.
- [ ] F11 during and after a transition still renders correctly.
- [ ] `check_kitchen.py` saves `02_*.png` and passes.

## Report notes

Cover:
- the observer pattern (event bus) and why it keeps phases additive
- the panel state machine
- the camera zoom tween and easing curve
- the ghost-demo tutorial approach
