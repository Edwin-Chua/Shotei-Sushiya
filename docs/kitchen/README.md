# Scene 4 — Kitchen: "The Homecoming Feast"

Design and build plan for Scene 4 (Member 4). The scene is not implemented yet; the phases below build it step by step, one AI-agent session per phase.

| File | What it is |
| --- | --- |
| [proposal.md](proposal.md) | The gamification proposal: story, flow, every minigame, scoring, effects plan, requirement IDs (`S4-*`) and rubric mapping |
| [assets_needed.md](assets_needed.md) | Every visual asset: what exists, what you generate (with ready-to-paste prompts), and what scripts make |
| [audio_needed.md](audio_needed.md) | Music, ambience and sound effects to supply, with generator prompts and search keywords |
| [phases/](phases/) | 20 implementation phases |
| [report_notes.md](report_notes.md) | Technique notes each phase adds — raw material for your CLO2 report |

## How to run a phase

1. Open a fresh agent session on your branch.
2. Give it this prompt (replace `NN_name`):
   > Implement `docs/kitchen/phases/phase_NN_name.md`. First read `docs/kitchen/README.md` (Agent ground rules) and the files listed under "Read first" in the phase. Do not commit.
3. When it finishes, run the phase's **Acceptance checks** yourself, look at the preview images in `generated_assets/kitchen-preview/`, and play it with `python -m dev.run_kitchen`.
4. If it is good: tick the phase in the tracker below, then commit the files the agent listed, staging them by path (see rule 11).
5. Move to the next phase.

Phases build on each other, so do them in order. Each one ends with something you can run and review.

## Agent ground rules (every phase)

1. **Read the architecture first.** Read `.agents/rules/structure.md` and `docs/project_structure.md` before changing anything. They are the source of truth for structure, `GameState`, controls and the 1920×1080 canvas.
2. **Where code goes.**
   - New code lives in `game/locations/kitchen/`, plus `dev/run_kitchen.py`, `tools/*kitchen*.py` and `tests/test_kitchen_*.py`.
   - Do not reorganise or restyle other members' files.
   - A change to `game/shared/`, `game/app/`, `game/screens/`, `dev/collider_editor.py` or another member's location must be tiny and additive: a new function, or a new optional parameter whose default keeps today's behaviour. Record it in `docs/project_structure.md` in the same phase.
   - Prefer subclassing or wrapping inside the kitchen package (`proposal.md` §15.4).
3. **Real session state.** Use the `GameState` passed into the scene. Never create mock inventories or ad-hoc globals for progress the game must keep. Scene-local timers, sprites and particles stay inside the scene.
4. **Placeholder-first assets.**
   - Every file path goes through the kitchen manifests: `game/locations/kitchen/art.py` for images, `sounds.py` for audio (Phase 17; before that, use the shared `SoundEffect` directly with manifest paths).
   - A missing image shows as a plain black box with its name (`art.stand_in_image`); never draw a stand-in object in code. List the picture with a full prompt in `assets_needed.md` instead. A missing sound stays silent.
   - Never crash on a missing asset. Print one line, as the existing code does.
5. **Pixel art stays crisp.** Scale with nearest-neighbour (`SpriteList.draw(pixelated=True)`, Pillow `Image.NEAREST`). Never smooth-scale sprites.
6. **Coordinates.** The canvas is 1920×1080 with y up (Arcade). Painted-map JSON uses image coordinates with y down at the image's reference size and the backdrop's cover-crop; convert the way `game/shared/world/backdrop.py` does.
7. **Imports are cheap.** `tests/test_architecture.py` imports every module, so do no OpenGL work, file loading or window access at import time.
8. **Input precedence** (`proposal.md` §15.3):
   1. active modal (dialogue, document, feast UI, panel)
   2. editor (F4)
   3. pause (Esc)
   4. presenter keys
   5. gameplay

   Key releases always reach `self.controls` (inherited `GameplayScene.on_key_release`).
9. **Pause and audio ownership.**
   - While paused or a modal is open, the simulation stops.
   - Looping sounds the kitchen owns stop on pause and in `on_hide_view`.
10. **Dependencies and environment.**
    - Only `arcade` (3.3.x), `pillow` and `numpy`, which are already in `pyproject.toml`. Add nothing else.
    - **Never install anything:** no `pip install`, `uv sync`, `uv add`, `uv pip install` or `uv python install`.
    - Avoid `uv run`: it can rebuild a stale `.venv` as a side effect.
    - Use the project's existing interpreter. If the environment is broken or stale, stop and report the fix; the user runs it.
11. **Git.**
    - Do not commit.
    - Never run `git add -A`, `git add .` or `git commit -a`: in this WSL checkout, 92 files show as modified because of CRLF line endings alone.
    - End your summary with the exact list of files you created or changed.
12. **Verify.**
    - Run `python -m unittest discover -s tests -v`, `python tools/check_kitchen.py` and the phase's own checks.
    - Graphical checks need a desktop/OpenGL context. If WSL has no display, say so; the user runs them on Windows with `.venv\Scripts\python.exe`.
    - Report honestly what passed, what failed and what could not be run.
13. **Report notes.** Add the phase's section to `docs/kitchen/report_notes.md` using its template.
14. **Stay in scope.** Do only the phase's tasks. If the plan is wrong or blocked, stop and list it under "Open questions" in your summary instead of redesigning.
15. **Keep numbers in one place.** Gameplay numbers (thresholds, timings, speeds) are class-level constants or module constants with the proposal section in a comment, so tuning never means hunting through code.

## Presenter and debug keys (kitchen only)

| Key | Action | Added in |
| --- | --- | :-: |
| F1 | Walkable mask, station zones and stand spots | 01 |
| F2 | Effect captions (names each active effect and its technique) | 20 |
| F3 | Debug info (FPS, frame ms, stage, particle counts) | 20 |
| F4 | Collider editor (CTRL+S saves `assets/data/kitchen_obstacles.json`) | 01 |
| F5 | All visual effects off/on (live before/after) | 04 |
| F6 | Shader layer off/on | 05 |
| F7 | Jump to the next station / stage | 02 |
| F8 | Finish the current step with 3★ (also skips the intro and sequences) | 02 |
| F9 | Cycle the time of day | 14 |
| F11 / Alt+Enter | Fullscreen (global, existing) | — |

Developer launcher: `python -m dev.run_kitchen [--male] [--stage kama|hangiri|dishes|dusk|serve|feast] [--no-shaders]`.

## Asset drop-in

Put files at the exact paths in `assets_needed.md` / `audio_needed.md`. The manifests pick them up on the next run, with no code change. Phase 18 does the final size, anchor and slicing tuning.

## Phase tracker

| # | Phase | Status |
| :-: | --- | :-: |
| 01 | [Walkable kitchen](phases/phase_01_walkable_kitchen.md) | ☐ |
| 02 | [Station framework](phases/phase_02_station_framework.md) | ☐ |
| 03 | [Progress, HUD and scoring](phases/phase_03_progress_hud_scoring.md) | ☐ |
| 04 | [Pixel effects layer](phases/phase_04_pixel_fx_layer.md) | ☐ |
| 05 | [Shader layer](phases/phase_05_shader_layer.md) | ☐ |
| 06 | [Kama visit](phases/phase_06_kama.md) | ☐ |
| 07 | [Hangiri visit and Rice Ready](phases/phase_07_hangiri.md) | ☐ |
| 08 | [Slice](phases/phase_08_slice.md) | ☐ |
| 09 | [Mould and Nigiri](phases/phase_09_mould_nigiri.md) | ☐ |
| 10 | [Gyudon](phases/phase_10_gyudon.md) | ☐ |
| 11 | [Fried rice and rhythm engine](phases/phase_11_fried_rice.md) | ☐ |
| 12 | [Parents](phases/phase_12_parents.md) | ☐ |
| 13 | [Intro sequence](phases/phase_13_intro.md) | dropped |
| 14 | [Lighting arc and lanterns](phases/phase_14_lighting_lanterns.md) | dropped |
| 15 | [Serving and feast](phases/phase_15_serving_feast.md) | ☐ |
| 16 | [Credits and ending](phases/phase_16_credits.md) | dropped |
| 17 | [Audio pass](phases/phase_17_audio.md) | trimmed |
| 18 | [Art swap and tuning](phases/phase_18_art_swap.md) | as art arrives |
| 19 | [Game integration](phases/phase_19_integration.md) | dropped |
| 20 | [Demo polish](phases/phase_20_demo_polish.md) | dropped |

**Scope cut (2026-11-15):** the kitchen keeps one music track all evening and never turns dark, so there is no intro (13), no lighting arc or lanterns (14) and no music crossfades or day-to-night ambience (17). Finishing the three dishes goes straight to serving. What is left of 17 (the dish jingle and the rank fanfare) goes into 15; 18 happens a piece at a time as art is delivered; 19 is already covered by the front-door travel to and from Scene 1, and 20 is not needed. Phase 15 (serving and feast) is built, and 16 (credits) is dropped too: Finish on the scorecard goes back to the title. Nothing is left to build; what remains is fitting delivered art.
