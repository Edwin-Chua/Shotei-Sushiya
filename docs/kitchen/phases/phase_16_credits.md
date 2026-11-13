# Phase 16 — Credits and ending

**Goal:** Finishing the feast rolls the credits for the whole game over a warm night scene, with the four team portraits and the music and sound credits, then returns to the title.

**Depends on:** Phases 01–15.
**Requirement IDs:** S4-F22.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §11.4
- Code:
  - `game/screens/about.py` — `TEAM` (slug, name, accent, idle crop, hover crop) and how it slices `<slug>-poses.png`
  - `game/screens/showcase.py` (`ShowcaseArt` frames)
  - `game/app/navigation.py` (`open_title`)
  - `game/shared/audio.py` (`get_island_music()` is `main_menu.mp3`)
- `docs/kitchen/audio_needed.md` (licence columns)

## Tasks

1. **Credits data** — `assets/data/kitchen_credits.json`, filled with placeholders taken from `audio_needed.md` and `assets_needed.md`:

   ```json
   {
     "roles": {"edwin": "", "joanne": "", "hongyi": "", "jack": ""},
     "music": [{"title": "Afternoon Kitchen", "source": "", "licence": ""}],
     "sound_effects": [{"name": "Sizzle", "source": "", "licence": ""}],
     "art": [{"name": "Kitchen backdrop and props", "source": "", "licence": ""}],
     "thanks": []
   }
   ```

   Empty strings are simply not shown. The user fills this in.
2. **Credits view** — `game/locations/kitchen/credits.py`: `KitchenCreditsView(arcade.View)` on the shared canvas camera.
   - **Background:** `feast_ending.png` if it exists. Otherwise a night still of the kitchen:
     - captured from the final feast frame before leaving (`arcade.get_image` → texture), dimmed to 60 %
     - with slowly floating `petals` and lantern glow motes
   - **Scrolling content,** centred, at about 40 px/s:
     - "Shōtei Sushiya" (title)
     - "Thank you for playing!"
     - "A team of four", with each team portrait — the idle cell from `<slug>-poses.png` using `about.TEAM`'s crop values — plus their name and role (if filled)
     - "Scene 4 — The Homecoming Feast"
     - music, sound and art credits from the JSON
     - a closing line from the parents: "Come home again soon, {name}!"
   - **Controls:** Enter or Space speeds the roll up ×3. Esc skips to the title. It also ends by itself, after a 2 s hold on the last line, by calling `navigation.open_title(self)` (pass the same `GameState`).
   - **Music:** `get_island_music()` (`main_menu.mp3`). The kitchen music stops when the kitchen view hides.
   - Reuse `TEAM` and the crop logic by importing them. **Do not modify `about.py`.** If the crop helper is private, re-implement the few crop lines in `credits.py` and note it.
3. **Wire Finish:** the scorecard's Finish opens `KitchenCreditsView(state, background=captured_texture)`.
4. **Check tool** (`check_phase_16`):
   - open the credits with and without `feast_ending.png`
   - advance time, assert it returns to `TitleScene` with the same state
   - save `16_credits.png`

## Acceptance checks

- [ ] The credits show all four portraits (sliced correctly, nothing cut off) and the names.
- [ ] Empty roles and credits are hidden, not shown as blank lines.
- [ ] Enter speeds up, Esc skips, and it ends by itself at the title. The title music behaves normally afterwards.
- [ ] The preview is saved.

## Report notes

Cover the game-wide ending and how it integrates the other members' assets (portraits, title music) — scene integration.
