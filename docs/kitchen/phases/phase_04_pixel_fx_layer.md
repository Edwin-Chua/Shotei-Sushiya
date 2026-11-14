# Phase 04 — Pixel effects layer

**Goal:** Build the effects toolkit every later phase uses:
- a low-resolution pixel layer, so effects match the pixel art
- textured particles with physics
- presets
- juice (shake, hit-stop, pop text, tweens)
- the particle texture sheet
- the F5 all-effects toggle

**Depends on:** Phases 01–03.

> **As built (2026-11-13), kept simple.** No offscreen low-resolution buffer. Particles are tiny pixel-art textures scaled up 3× with hard edges, and their positions snap to a 3-px grid. That gives the same chunky look without framebuffer code.
>
> The particle sheet is drawn by `game/locations/kitchen/particle_art.py`. `tools/make_kitchen_fx_textures.py` needs only the standard library; it has been run and its output committed.
>
> The two particle layers are `fx.world` (over the room) and `fx.screen` (over panels and banners). F5 toggles particles, shake, the freeze and pop text; the station zoom stays.
**Requirement IDs:** S4-V01, S4-V02, S4-V07, S4-V18, S4-G05 (pop text), S4-T04.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §5.1 (pillars 2–3), §12.1, §12.2, §12.5, §12.7
- Code:
  - `game/shared/particles.py` (the team's circle-based fields — understand them, do not modify them)
  - `game/app/render.py` (canvas camera)
  - `game/shared/widgets/collection.py` (`_pixel_font`)
  - `game/shared/text.py` (`game_font()`)
- Arcade 3.3 API: `window.ctx.framebuffer`, `window.ctx.texture(..., filter=...)`, `arcade.SpriteList`, and (optional) `arcade.particles`. Check against the installed version.

## Tasks

1. **Particle textures** — `tools/make_kitchen_fx_textures.py`
   - Writes `assets/effects/kitchen/particles.png` plus `particles.json` (cell name → rectangle).
   - 16×16 cells, drawn with Pillow pixel by pixel (no anti-aliasing):
     - `steam_0..3` (soft white puffs, growing), `smoke_0..3` (grey puffs), `spark_0..2`
     - `droplet_0..1`, `grain_0..1` (white rice grain), `petal_0..1` (sakura pink), `heart_0`
     - `glint_0..1` (four-point star), `cube_0` (white, tinted at run time), `foam_0..1`, `mote_0`
   - Sample warm whites, browns and greys from `kitchen.jpg` for the palette.
   - Use a fixed random seed so reruns produce the same file. Commit the outputs as assets.
2. **Pixel layer** — `game/locations/kitchen/fx/pixel_layer.py`
   - `PixelLayer(scale=3)` is an offscreen framebuffer of 640×360 with NEAREST filtering.
   - `with layer.capture():` maps canvas coordinates into it, so callers keep drawing in canvas coordinates.
   - `layer.composite()` draws it over the canvas through the current camera, with NEAREST sampling and normal alpha.
   - Create the GL objects lazily on first use, never at import.
   - **Fallback:** if creation fails, draw directly with positions snapped to a 3 px grid, and print one line.
3. **Particles** — `game/locations/kitchen/fx/particles.py`
   - Each `ParticleSystem` owns an `arcade.SpriteList` for batching. You may build on `arcade.particles` if it fits.
   - Each particle has:
     - motion: position, velocity, gravity, drag, wind susceptibility
     - collision: optional bounce on a floor line or an ellipse rim, with restitution
     - lifetime: spin, life, size growth, a colour/tint and alpha curve (fade-out, or fade in and out)
     - texture: a frame sequence over its life
     - an additive-blend flag
   - The system has a global wind vector plus `impulse(dx, dy, decay)`, and a hard cap (default 600) above which new particles are dropped.
   - Emitters: `burst(preset, x, y, n, **overrides)` and `stream(preset, x, y, rate)`, which return a handle that can be moved or stopped.
4. **Presets** — `game/locations/kitchen/fx/presets.py`
   - `steam`, `steam_jet`, `smoke`, `black_smoke`, `oil_splatter`, `juice`, `grains`
   - `dice(colour)`, `sparks`, `flame`, `petals`, `hearts`, `glints`, `dust_motes`, `foam`
   - Each is a small dataclass of numbers, so tuning is easy.
5. **Juice** — `game/locations/kitchen/fx/juice.py`
   - **`Shake`:** trauma-based, decaying; read by the world camera as an offset.
   - **`HitStop`:** scales the scene's simulation `dt` to 0 for N ms; `disable()` for rhythm steps.
   - **`PopText`:** the game font (Fredoka); rises 40 px while scaling 0.6 → 1.15 → 1.0, then fades. Colours: Good cream, Great aqua, Perfect gold.
   - **Easing helpers:** `ease_out_back`, `ease_in_out_sine`, `smoothstep`, and `squash(t)` returning (sx, sy).
6. **Facade** — `game/locations/kitchen/fx/__init__.py`: `KitchenFX`, owned by the scene:
   - `enabled`, plus world and panel particle systems and pixel layers, shake, hit-stop, pop texts
   - `update(dt)`, `draw_world()`, `draw_panel()`
   - **When `enabled` is False**, nothing spawns or draws, and shake and hit-stop are no-ops; gameplay is unchanged.
   - Replace the Phase 02 `fx` stub on the step context with this facade.
7. **Toggle:** F5 flips `fx.enabled`, with a 1 s toast "Effects: OFF" / "Effects: ON".
8. **Visible use now:**
   - station glow rings get `glints` and `dust_motes`
   - a demo-station step completion fires a steam burst, a pop text and a small shake
9. **Check tool** (`check_phase_04`):
   - spawn each preset in a labelled grid and save `04_particles.png`
   - save `04_fx_off.png`
   - spawn 1500 particles and assert the cap holds
   - print the average frame time over 120 frames with about 600 live particles

## Out of scope

Shaders (Phase 05) and station-specific effects (Phases 06+).

## Acceptance checks

- [ ] Tests pass. `particles.png` and `particles.json` exist and regenerate identically.
- [ ] Particles look like chunky 3×3-pixel art, not smooth blobs, in both the 1280×720 window and fullscreen.
- [ ] Gravity, bounce and wind behave (check the preview grid).
- [ ] F5 removes every visual effect without changing gameplay.
- [ ] With about 600 particles the frame time stays near 60 FPS on your machine. Write the numbers in the report notes.

## Report notes

Cover:
- render-to-texture at 1/3 resolution with nearest-neighbour upscaling, and why it gives pixel-consistent effects
- particle physics (explicit Euler integration, drag, wind field, bounce with restitution)
- batching with `SpriteList`
- the juice techniques and their timings
- the procedurally generated particle texture sheet
