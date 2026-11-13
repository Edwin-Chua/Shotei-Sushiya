# Phase 13 — Intro sequence

**Goal:** The scene opens with a fade (or iris) from black at the entrance in afternoon light. The player walks in by themselves, the narration and the parents greet them, and the first objective slides in with a hint on how to use stations.

**Depends on:** Phases 01–12.
**Requirement IDs:** S4-F17, S4-V13 (intro transition), S4-F25.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §11.1, §10.3 (intro lines), §9.1 (top-up line)
- Code:
  - `game/locations/restaurant/scene.py` — how scripted beats chain `DialogueBox`es (`_build_scripts`, `_show_beat`, `_beat_done`)
  - `game/locations/kitchen/story.py`, `parents.py`, `progress.py`, `post.py`, `hud.py`

## Tasks

1. **Sequence runner** — `game/locations/kitchen/sequence.py`
   - A tiny scripted-sequence runner: a list of beats, each one of:
     - wait
     - fade
     - walk the player to a point
     - dialogue
     - emote
     - call a function
   - It advances when a beat reports done.
   - Phases 14–15 reuse it. Keep it local to the kitchen (proposal §15.4).
2. **Intro script** (stage `intro`):
   1. Place the player at the outside entrance spawn, facing north-east.
   2. **Fade in from black over 1.0 s.** With shaders, use an iris: a circle that opens from the player in the composite pass (a `post.iris(center, radius)` uniform). Without shaders, use a black rectangle whose alpha falls.
   3. **Auto-walk** to the inside entry point (about 2 s) by feeding `KitchenCharacter.walk` a direction each frame. Footsteps come from the shared walk code.
   4. **Narration** `DialogueBox` (no speaker, no voice).
   5. **Mum's line** with a ♥ emote from both parents. Then Dad's line.
   6. **The top-up line, if needed:** if `Pantry.top_up()` added anything, Mum says "We brought a few extra ingredients from home, just in case!"
      - Only when the scene was **not** started by the developer launcher. The launcher seeds full stock, so it never adds anything.
   7. **The player's line**, with their voice.
   8. **Objective and hint:**
      - stage → `rice_kama`
      - the objective plate slides in
      - a toast reads "Hold E near a glowing station"
      - the kama glow pulses brighter for 3 s
3. **Skipping:** Enter advances dialogue (the shared behaviour). Presenter key F8 skips the whole intro to its end state; the same state must result either way.
4. **Input lock:** walking, Hold E and Tab are disabled until the intro ends. Esc pause still works.
5. **`--stage`** in the launcher skips the intro when the stage is past `intro`.
6. **Check tool** (`check_phase_13`):
   - run the intro by stepping updates and pressing Enter for each line
   - assert the end state (stage, player position, objective)
   - run it again with F8 and assert the same end state
   - save `13_intro_iris.png` (mid-iris), `13_intro_walk.png` and `13_intro_dialogue.png`

## Acceptance checks

- [ ] A new kitchen start plays the full intro. Every line names the right player.
- [ ] The iris opens on the player when shaders are on; the fade works with `--no-shaders`.
- [ ] Skipping with F8 lands in exactly the same state as playing through.
- [ ] The top-up line appears only when stock was actually added.
- [ ] The previews are saved.

## Report notes

Cover:
- the iris transition, a shader mask (or the fade fallback)
- the scripted-sequence runner
- how the intro teaches the core interaction without a tutorial screen
