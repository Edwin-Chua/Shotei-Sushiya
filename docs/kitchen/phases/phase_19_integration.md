# Phase 19 — Game integration

**Goal:** Make the kitchen a proper part of the game:
- a navigation entry point
- the agreed contract for the scene before it
- the guide screen's controls
- the team's gameplay check
- every project document brought up to date

**Depends on:** Phases 01–18.
**Requirement IDs:** S4-F01, S4-T01, S4-T07.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §2, §15.4, §16
- `docs/project_structure.md` (the whole file — you will update it)
- Code:
  - `game/app/navigation.py`
  - `game/screens/guide.py` (how control entries are listed)
  - `tools/check_gameplay.py` (`check_pause` pattern)
  - `game/locations/farm/scene.py` (find where a departure or travel would go)
  - `game/screens/about.py` (the "The Game" tab text for Scene 4)

## Tasks

1. **Navigation:** add `open_kitchen(scene)` to `game/app/navigation.py`. It uses a deferred import of `KitchenScene` and calls `scene.window.show_view(KitchenScene(scene.state))`, following the pattern of the existing functions. This is a tiny, additive shared change; log it.
2. **Contract for the scene before the kitchen:**
   - The story is: Scene 3 (farm) → return home → kitchen.
   - Do **not** edit the farm files unless their owner has agreed. Instead, document the contract in `docs/project_structure.md` §6: "when the farm's travel-home interaction completes, call `navigation.open_kitchen(self)`".
   - If the user confirms the farm owner has agreed, add that single call at the farm's travel point.
   - Either way, list it in your summary.
3. **Guide screen:** add the kitchen controls to `game/screens/guide.py` in its existing format: Hold E stations, mouse gestures, Space timing, A/D knob and fan, Tab checklist. Keep it additive; log it.
4. **About page:** check that "04 — Bring everyone together — Prepare Nigiri Sushi, Gyudon, and Golden Fried Rice." still matches. Change nothing unless it is now wrong.
5. **Team check:** add a kitchen section to `tools/check_gameplay.py` that is additive and follows `check_pause`:
   - open `KitchenScene`
   - pause, then Settings and Guide and back
   - assert that the state is preserved and that the scene leaves cleanly to the title
6. **Docs:**
   - `docs/project_structure.md`:
     - status table: Kitchen implemented
     - directory tree: the kitchen package, dev and tools files, data and asset folders
     - controls: the kitchen keys, including the presenter keys marked as developer keys
     - state ownership: the inventory fields the kitchen reads and writes (proposal §9.4)
     - §6 navigation contract
     - "Running and verifying": `python -m dev.run_kitchen`, `python tools/check_kitchen.py`
     - the list of shared-code changes made by the kitchen (footstep hook, navigation, guide, `check_gameplay`)
   - `docs/README.md`: the launcher and the link to `docs/kitchen/README.md`.
   - `docs/gameplay_mechanics.md`: a concise "Scene 4 kitchen" section (stations, scoring, effects pipeline) with pointers to the kitchen modules, in the style of the existing sections.
7. **Full verification:** run every test, `tools/check_gameplay.py`, `tools/check_about.py` and `tools/check_kitchen.py`, and report the results.

## Acceptance checks

- [ ] `navigation.open_kitchen` works from any `GameplayScene` (tested in `check_gameplay.py`).
- [ ] The guide shows the kitchen controls. The About text is still accurate.
- [ ] Every test and check tool passes (or graphical checks are reported as needing a display).
- [ ] `docs/project_structure.md` describes the kitchen as it actually is.

## Human steps (you)

- Agree the hook with the farm (Scene 3) owner.
- Open the pull request with `/mattpocock-skills:pr` or your usual process.

## Report notes

Cover scene integration: the navigation contract, shared `GameState` continuity (ingredients from Scenes 2–3), and reuse of the team's systems.
