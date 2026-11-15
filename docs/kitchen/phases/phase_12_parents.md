# Phase 12 — Parents

**Goal:** Mum and Dad sit at the dining table, breathe, eat and cheer. They pop emotes in reaction to what happens in the kitchen, tempt the player during the kama rest, cough at charred beef, and give hints when the player holds E near the table. All text lives in `story.py` and works for both player characters.

**Depends on:** Phases 01–11.
**Requirement IDs:** S4-F16, S4-F25, S4-A07.

> **As built (2026-11-15).**
> - **Files.** `story.py` (every line, the player's name, voice and pronouns; tested in `tests/test_kitchen_story.py`), `bubbles.py` (`SpeechBubble`, `Emote`), `parents.py` (`Parent`, `Family`).
> - **Scope cut.** There is no intro, no dusk and no lanterns (phases 13 and 14 are dropped), so finishing the three dishes now leads straight to the `serve` stage, the dusk hint is gone, and `--stage dusk` became `--stage serve`. The greeting heart from both parents fires 1.5 s after arriving instead of in an intro.
> - **Stand-ins.** Missing sheets show as black boxes with their names (`mum_sheet`, `dad_sheet`), and a missing emote sheet as a black box with the emote's name, rather than drawn silhouettes and glyphs. The speech bubbles themselves are drawn in code, like the rest of the interface.
> - **Frames.** Each sheet's six cells are cropped to the one box round all of them, so the body does not drift between frames and every frame sits on the same seat line.
> - **Depth.** The player and both parents are drawn back to front, each followed by the furniture in front of them, so the table covers the parents' laps as it covers the player.
> - **Where bubbles go.** Over a parent's head with no panel open; while a panel is open, a small bubble with the speaker's name at the panel's top right, drawn after the panel. Emotes stay over the heads, under the panel's dimming.
> - **Talking.** "Hold E - Talk" appears within 130 px of the serve spot or a parent, when no station is nearer. The hint's speaker follows proposal §10.3 (Mum, Dad, Mum, Mum) rather than alternating.
> - **Placeholders removed.** The kama's temptation bubble and the gyudon's cough bubble are gone; the stations only emit `lid_bait`, `lid_lifted_early` and `beef_charred`, and the parents answer.
> - **Feast lines.** The feast reactions, rank lines, Itadakimasu and Gochisōsama are already in `story.py`, ready for Phase 15.
> - **The door stays shut (added 2026-11-15).** Once the first station is finished (`progress.cooking_started`), holding E at the entrance no longer leaves: a hungry parent calls the player back with the next line of `story.LEAVING` (six lines, taking turns, getting hungrier), or of `LEAVING_WITH_FOOD_READY` once the feast is waiting to be served. Before any cooking the door works as before. The kitchen's progress lives only in the scene, so leaving would have lost it.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §10 (all), §5.4 (events), §15.2 (bubbles drawn after post-processing)
- Code:
  - `game/shared/world/npc.py` (`NPC`: bob, footprint, `blocks`, `in_range`, `label_point`)
  - `game/shared/animation.py` (`Clip`)
  - `game/shared/dialogue/box.py` (`DialogueBox(text, options, on_choose, speaker, voice)`)
  - `game/shared/dialogue/voice.py` (`get_voice(name_or_pitch)`, `Voice.blip`)
  - `game/locations/restaurant/story.py` (how `player_name`, pronouns and voice keys are chosen)
  - `game/app/constants.py` (`FISHERMEN`)

## Tasks

1. **Text** — `game/locations/kitchen/story.py`
   - Every line from proposal §10.3: intro, hints per stage, temptation lines, the charred line, the lid-lifted line, feast reactions (dish × stars), rank lines, Itadakimasu / Gochisōsama and their glosses.
   - Plus `player_name(state)`, `pronouns(state)` and `player_voice_key(state)`, the same choices as the restaurant (`shotei` / `player_male`).
   - No `arcade` import. A small test (`tests/test_kitchen_story.py`) checks that every template formats for both variants.
2. **Speech bubbles and emotes** — `game/locations/kitchen/bubbles.py`
   - **`SpeechBubble(text, anchor, voice=None, seconds=2.5)`:**
     - a rounded white pixel bubble with a dark outline and a tail
     - game-font (Fredoka) text, word-wrapped to about 280 px
     - pops in (scale 0 → 1.1 → 1 over 0.2 s)
     - Animalese blips as the text reveals, like `DialogueBox` does
   - **`Emote(kind, anchor)`:**
     - from `assets/effects/kitchen/emotes.png`, a 3×2 sheet in the order heart, exclaim, dots, hungry, note, sweat
     - stand-in: a bubble with a drawn pixel glyph
     - pops in, lasts 1.5 s, then fades
   - Both are drawn after post-processing, so lighting and blur never dim them.
3. **Parents** — `game/locations/kitchen/parents.py`
   - **`Parent`:** composes the shared `NPC` for the footprint, bob and range.
     - Seated art from `assets/characters/parents/{mum,dad}_sheet.png`:
       - slice 3 columns × 2 rows; columns are idle, eat, happy; rows are frames A and B
       - trim to the alpha bounds, align on the seat baseline
       - `Clip`s: idle 0.6 s, eat 0.25 s, happy 0.3 s
     - `play(action, seconds)` plays a clip, then returns to idle.
     - Stand-in when a sheet is missing: a seated pixel silhouette — brown bun with plum for Mum, grey hair with navy for Dad — drawn with `build_texture` or Pillow.
   - **Seats and voices:** seats from `layout.py`; voices `get_voice(1.15)` and `get_voice(0.95)` (raw pitches — do not edit `VOICES`).
   - The parents block walking: add `Parent.blocks` to `KitchenScene._can_stand`.
   - **Depth:** the parents are drawn in the depth sort with the player and the overlays.
4. **Behaviours** (subscribe to `KitchenEvents`):

   | Event | Reaction |
   | --- | --- |
   | `stage_changed` to `rice_kama` | ♥ from both (Phase 13 will move this into the intro) |
   | `step_finished` with 3★ | ♪ from a random parent, 50 % of the time |
   | `lid_bait` 1 | Mum's speech bubble "Just a little peek?" |
   | `lid_bait` 2 | Dad's speech bubble "Is it ready yet? It smells ready!" |
   | `lid_lifted_early` | Mum: "Oops! Grandma would be shaking her head~" |
   | `beef_charred` | Dad: sweat emote, "*cough* …smoky!", `cough` sound if present |
   | `dish_completed` | ♥ from both, and a happy clip for 1.2 s |
   | No progress for 30–45 s, outside panels and sequences | Hungry emote from a random parent |

   - Bubbles that fire while a panel is open are drawn at the panel's top-right corner, as a small "from the table" bubble with the speaker's name. Otherwise they appear above the parent.
   - Remove the Phase 06 and Phase 10 placeholder bubbles.
5. **Hints**
   - With the player in range of the table (serve stand spot, radius about 130 px), the prompt reads "Hold E — Talk".
   - It opens a `DialogueBox` with the current stage's hint (§10.3), speaker "Mum" or "Dad" (alternating), and that parent's voice.
   - In the `dishes` stage, the hint names only the dishes still missing.
6. **Check tool** (`check_phase_12`):
   - emit each event
   - assert the bubbles and emotes appear and expire
   - open a hint dialogue for both variants
   - save `12_parents.png` (both seated, with emotes) and `12_hint_dialogue.png`

## Acceptance checks

- [ ] The tests pass, including the story formatting test for both variants.
- [ ] The parents sit on the painted cushions, breathe (idle clip plus bob), and the player cannot walk through them.
- [ ] The temptation lines now come from the parents. A charred slice makes Dad cough.
- [ ] Holding E near the table gives the right hint for the stage. Iketei and Shōtei are both named correctly.
- [ ] The previews are saved.

## Report notes

Cover:
- event-driven NPC reactions (observer pattern pays off: no station code changed)
- Animalese voice pitches per character
- the speech-bubble UI drawn after post-processing
