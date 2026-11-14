# Phase 05 — Shader layer

**Goal:** Add a post-processing pipeline with:
- heat-haze distortion
- bloom
- colour grade, vignette and point lights
- blur behind open panels

It falls back automatically when shaders are unavailable, and F6 toggles it live.

**Depends on:** Phases 01–04.

> **As built (2026-11-13).** Three small shaders live in `game/locations/kitchen/post.py`, with the GLSL inline:
> 1. **SMALL** makes a 1/8-size copy of the room.
> 2. **WORLD** grades, lights, adds glow and blurs the room into a frame image.
> 3. **FINAL** puts the frame on screen with heat shimmer.
>
> Panels, banners and screen particles are drawn into the frame between WORLD and FINAL, so they get the shimmer but are never blurred or graded. The HUD is drawn last, untouched.
>
> - **Heat shimmer.** A station asks for it through `context.heat` (canvas rectangles); the map's stove row has a gentle one.
> - **No test light.** The entrance-lantern test light was dropped: in daylight the additive pool washed out the player standing in it. `post.lights` is empty until Phase 14.
> - **Fallback.** Lights become additive glow sprites, and the evening becomes a dark wash. It is used if setup fails, with `--no-shaders`, or when F5 turns effects off. F6 toggles the shaders alone.

**Requirement IDs:** S4-V08, S4-V09, S4-V10, S4-V11, S4-V12, S4-D01 (`--no-shaders`), S4-D02 (F6), S4-T04.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §12.3, §12.4 (grade values), §15.2 (render order)
- Code:
  - `game/app/render.py` / `window.py` (canvas camera, viewport, fullscreen sync)
  - `game/locations/kitchen/camera.py` and `fx/pixel_layer.py` (from earlier phases)
- Arcade 3.3 GL API: `window.ctx.program(vertex_shader=..., fragment_shader=...)`, `ctx.framebuffer`, `ctx.texture`, `arcade.gl.geometry.quad_2d_fs()`. GLSL `#version 330`. Check against the installed version.

## Tasks

1. **Shaders** — `game/locations/kitchen/shaders/`
   - `fullscreen.vert`
   - `heat_haze.frag`: up to 8 regions — `vec4 rect` plus a strength each — and time-scrolled sine/noise UV offsets with soft edges
   - `bright_pass.frag`: luminance threshold with a soft knee
   - `blur.frag`: separable Gaussian; a direction uniform; 9 taps
   - `composite.frag`:
     - scene + bloom × strength
     - grade (multiply tint, brightness)
     - vignette (strength, radius)
     - up to 16 point lights (position, colour, radius, intensity), additive with smooth falloff
     - panel-blur mix and darkening
   - Load the files when the scene starts, not at import.
2. **Post-processor** — `game/locations/kitchen/post.py`
   - `PostProcessor` renders the world pass (background, overlays, actors, world effects layer) into a 1920×1080 framebuffer through the world camera, so the zoom and shake still apply.
   - Passes:
     1. heat haze
     2. bright-pass at half resolution
     3. blur H/V at quarter resolution, 2 iterations
     4. composite to the screen through the canvas camera
   - Sample the scene with NEAREST in every pass except blur and bloom, so pixel art stays crisp.
3. **Game-facing API:**
   - `post.heat_regions` (list of `(x, y, w, h, strength)` in canvas coordinates)
   - `post.bloom_strength` (base) and `post.flash(amount, seconds)` for event spikes
   - `post.grade` (tint, brightness, vignette)
   - `post.lights` (list)
   - `post.blur_amount` (0–1)
   - Set sensible defaults: afternoon grade from §12.4, bloom base 0.25, vignette 0.15.
4. **Panel blur:** the Phase 02 darkening overlay becomes `blur_amount`, ramping with the zoom transition. Panels and HUD draw after post-processing, so they stay sharp.
5. **Fallback** — compile and link inside try/except on first use. On failure, print one line and set `post.available = False`. Without shaders:
   - draw the world directly
   - the grade becomes a multiply-blend full-screen rectangle (`ctx.blend_func`)
   - lights become additive radial-gradient sprites, generated once with Pillow
   - the panel background is a translucent dark rectangle
   - heat haze is skipped
   - bloom is approximated by additive glow sprites at flash sources

   `--no-shaders` forces this mode.
6. **F6** toggles the shader path live, with a toast. F5 (effects off) also disables post-processing; F6 then has no effect until F5 is on again.
7. **Visible use now:**
   - a heat region over the kama anchor while the demo station is open
   - a bloom flash when a step completes
   - one test light at the entrance lantern

   Later phases drive these properly.
8. **Check tool** (`check_phase_05`):
   - save `05_shaders_on.png`, `05_shaders_off.png` and `05_panel_blur.png`
   - run once with the fallback forced and assert there is no exception
   - print the frame time with shaders on and off

## Out of scope

The time-of-day arc and lanterns (Phase 14) — only the plumbing and defaults here.

## Acceptance checks

- [ ] Heat haze ripples only inside its region.
- [ ] Bloom makes bright pixels glow without softening the rest of the art (tune the threshold).
- [ ] The vignette is subtle.
- [ ] The panel background blurs smoothly with the zoom, while the panel itself stays sharp.
- [ ] F6 switches live, with no visual jump other than the effects themselves. `--no-shaders` runs cleanly.
- [ ] F11 fullscreen during and after a transition renders correctly (framebuffer sizes vs viewport).
- [ ] Frame time is acceptable. Record it in the report notes.

## Report notes

Cover:
- a diagram of the pipeline
- heat haze: UV distortion with time-scrolled noise, masked by regions
- bloom: bright-pass, separable Gaussian, additive composite
- vignette falloff and point-light attenuation
- why nearest sampling is kept for the scene
- the fallback strategy and why it matters for a live demo
