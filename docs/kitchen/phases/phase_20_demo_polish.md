# Phase 20 — Demo polish

**Goal:** Make the peer demo impossible to get wrong:
- effect captions (F2) and debug info (F3)
- a performance pass on the demo machine
- a scripted 3-minute demo route that shows every effect category
- a final full preview run
- the report notes condensed into the strongest material

**Depends on:** Phases 01–19.
**Requirement IDs:** S4-D02, S4-D03, S4-T04 (plus checking every S4-V and S4-A item).

## Read first

- `docs/kitchen/README.md` (presenter keys)
- `docs/kitchen/proposal.md` §2, §12 (all), §17
- `docs/kitchen/report_notes.md` (everything so far)
- `game/locations/kitchen/presenter.py`, `fx/`, `post.py`, `lighting.py`, `mixer.py`

## Tasks

1. **Effect captions** (F2):
   - a small registry where emitters, heat regions, lights, transitions and transformations register a caption and a position while they are active
   - with F2 on, draw each caption as a small label in the game font on a dark plate near its source, de-cluttered (one label per source, stacked when they overlap)
   - example captions:
     - "Heat-haze shader"
     - "Pixel steam particles (wind field)"
     - "Food transformation: colour lerp"
     - "Bloom (bright-pass + Gaussian)"
     - "Point lights + flicker"
     - "Knife slash trail"
     - "Camera zoom + blur transition"
   - use the brief's category words where possible, so peers can tick them off
2. **Debug info** (F3): FPS, frame ms (average and worst over 1 s), particles per system, active heat regions and lights, stage, time-of-day key, post on/off, effects on/off.
3. **Performance pass:**
   - play the full scene on the machine you will demo on
   - find frames above 16.7 ms with F3 and fix the causes (particle caps, emitter rates, blur resolution, per-frame texture creation, Python loops in draw)
   - record before and after numbers in the report notes
4. **Demo script** — `docs/kitchen/demo_script.md`:
   - **Setup:** the launcher command, fullscreen, volume, and closing other apps.
   - **The 3-minute route,** a timed table: time, what to do, the keys to press, which brief category is shown, and one sentence to say. It must cover:
     - food transformation, steam/smoke, glow, particles, lighting, sound, animated transitions
     - the F5 before/after moment and the F6 shader toggle
   - **A 60-second fallback route** for when time is short.
   - **Recovery tips:** e.g. "if shaders fail, say it and press F6 — the fallback is designed for this"; "F7/F8 to skip".
5. **Final presenter pass:** F7 must reach every station and stage in order, and F8 must work in every step and sequence. Add any missing case.
6. **Cleanup:**
   - remove leftover placeholder code paths that real assets have made dead (keep the missing-file fallbacks)
   - remove TODOs that are already done
   - make sure no debug drawing is on by default
7. **Final run:** `python tools/check_kitchen.py` (all phases) regenerates every preview. Run every test and check tool, and report.
8. **Report notes:** fill in "Top techniques" at the top of `report_notes.md` — the 6–8 strongest techniques, each with its file, screenshot and one-paragraph explanation — ready to lift into the CLO2 report.

## Acceptance checks

- [ ] F2 captions name the active effects clearly without covering the action.
- [ ] F3 shows the timings. The full scene holds about 60 FPS on the demo machine, or the remaining hotspots are documented.
- [ ] `demo_script.md` can be followed by someone else, cold, in 3 minutes.
- [ ] Every test and check passes. The previews are complete. The report notes have a strong "Top techniques" section.

## Human steps (you)

Rehearse the demo route twice on the demo machine: once with shaders, once with `--no-shaders`.

## Report notes

Cover the evaluation strategy: how the presenter tools let peers see each effect and its "before".
