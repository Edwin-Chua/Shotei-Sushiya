# Phase 15 — Serving, feast and scorecard

**Goal:** The climax. Pick up the tray, carry it to the table, and say "Itadakimasu!". The parents taste each dish and react according to its stars while the Happiness meter fills. Then "Gochisōsama deshita!", the Feast Rank stamp and the badge reveal, with Play again / Finish.

**Depends on:** Phases 01–14.
**Requirement IDs:** S4-F19, S4-F20, S4-F21, S4-G03, S4-G04, S4-V13 (feast camera), S4-V17.

> **As built (2026-11-15).**
> - **Files.** `feast.py` (`Tray`, `HappinessMeter`, `FeastSequence`) and `scorecard.py` (`Scorecard`); the scene wires them in. There is no `sequence.py` (Phase 13 was dropped): the feast is a list of beats, each a few timed cues, and F8 skips a beat by firing the rest of its cues at once, so no star or reaction is lost.
> - **No dusk.** The `serve` stage comes straight after the dishes. Its objective reads "Pick up the feast at the pass" until the tray is taken, then "Serve the feast at the table"; glowing rings mark the pass and then the table.
> - **Camera.** `WorldCamera` gained a settable `zoom_in`, so the feast can ease in to the table at 1.4 and pan from dish to dish.
> - **Stars to the scorecard.** Read from `scoring.py` (`dish_stars`, `happiness`, `feast_rank`, `badges`); there is no `dish_results()`.
> - **Presenter run.** The stage shortcuts now record a three-star result for every real step id (`progress.STATION_STEPS`), so `--stage feast` (the tray in hand at the table) ends in Legendary Feast with all four badges.
> - **Sounds.** The dish banner plays `jingle_dish_complete` in place of the shared item chime; the stamp plays `stamp_thump` and `fanfare_feast_rank`; earned badges play `badge_reveal`; the stars pop with `star_ding` at 1.0, 1.12 and 1.26.
> - **Stand-ins.** The tray, the rank stamp and the badges are black boxes with their names until delivered; the rank name is written on the stamp either way.
> - **Length.** The meal itself takes about 33 s (each tasting 8 s), then the scorecard reveals over about 3 s; F8 shortens both.
> - **The rank line** appears as a speech bubble on the scorecard, under the stamp, so it is not hidden behind the card.
> - **Finish** goes back to the title. That is the ending: Phase 16 (credits) was dropped.
> - **No Play again (the user's call).** The game is played once through: the kitchen will be locked until the islands before it are done, so replaying it on its own is not allowed. The scorecard has only Finish, and the kitchen no longer tops up the pantry when entered. `Pantry.top_up` and `Pantry.reset_for_replay` stay in `progress.py` for developers (the launcher fills the pantry with `top_up`).

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §11.3 (steps 2–3), §11.4, §8.2–8.4, §10.3 (reactions and rank lines), §13 (Happiness meter)
- Code:
  - `game/locations/kitchen/sequence.py`, `camera.py`, `parents.py`, `bubbles.py`, `story.py`
  - `scoring.py`, `progress.py`, `panel.py` (frame for the scorecard), `fx/` (`hearts`, `petals`)
  - `game/screens/showcase.py` (buttons)

## Tasks

1. **Tray pickup**
   - In stage `serve`, the pass hotspot shows "Hold E — Pick up the feast". The three dish sprites at the pass disappear.
   - A tray composite floats above the player's head: `tray.png` plus the three dish sprites scaled down, or a stand-in plank.
     - It is anchored to `feet` plus the sprite height, so it does not follow the walking bob exactly.
     - It bobs 3 px of its own, with soft steam from the gyudon and fried rice.
   - Walking speed becomes 0.8× while carrying.
   - The objective becomes "Serve the feast at the table".
2. **Serving:** "Hold E — Serve" at the serve spot starts `FeastSequence` in `game/locations/kitchen/feast.py`, built on `sequence.py`.
   1. **Arrive.** Lock input. Place the player at the serve spot facing the table. The camera eases to the table centre at zoom 1.4 over 0.8 s.
   2. **Dishes land.** The tray disappears. The dishes pop onto the three dish spots 0.3 s apart, each with a `steam` puff (none for the nigiri) and `plate_place`.
   3. **"Itadakimasu!"**
      - big game-font text with the gloss "Let's eat!" underneath
      - a `petals` burst and `taiko_don`
      - emit `feast_started` (Phase 17 crossfades the music)
   4. **Tasting** — for each dish in the order nigiri → gyudon → fried rice:
      - the camera pans to the dish (0.6 s)
      - both parents play their `eat` clip for 2 s
      - the dish's stars pop above it one at a time, with `star_ding` at speeds 1.0 / 1.12 / 1.26
      - the reaction line from `story.py` for (dish, stars) plays as a speech bubble with the speaker's voice
      - a `hearts` burst of 2/4/7 hearts for 1/2/3 stars
      - the **Happiness meter** (top-centre, 9 segments) fills by that dish's stars, segment by segment, with sparkles
      - emit `dish_tasted`
   5. **"Gochisōsama deshita!"** with the gloss "Thank you for the meal!". Both parents play `happy`.
   6. Stage `scorecard`; open the scorecard.
3. **Scorecard** (the panel frame from `panel.py`):
   - **Dish rows:** each with its icon (existing sprites) and stars, plus Happiness x/9.
   - **Feast Rank stamp:**
     - `rank_stamp.png`, or a drawn red double ring
     - drops in, scaling 2.0 → 1.0 over 0.35 s
     - a 6 px shake, `stamp_thump` and a dust (`smoke`) burst
     - the rank name is written inside the stamp in the game font
     - the rank line from a parent follows as a bubble
   - **Badges:** four slots flip in one by one (`scale_x` 0 → 1, 0.25 s, staggered 0.2 s).
     - Earned: the colour icon (`badges.png` cell, or a procedural medal) with a shine sweep, and `badge_reveal` if present.
     - Missed: a dark silhouette marked "???" with the §8.4 hint below it.
   - **Buttons:** Play again and Finish. Mouse hover and click; arrow keys plus Enter. Enter defaults to Finish. Clicks play the existing `clicked.mp3`.
   - **Play again:**
     - `Pantry.reset_for_replay()` (which tops up again)
     - then `window.show_view(KitchenScene(self.state))`
   - **Finish:** Phase 16 opens the credits. Until then, call `navigation.open_title(self)`.
4. **Data:** every number comes from `scoring.py` and `progress.dish_results()`. Do not recalculate in the UI.
5. **Presenter:** F8 skips the current sequence beat. `--stage feast` starts at serving with every dish at 3★, which shows Legendary Feast and all four badges.
6. **Check tool** (`check_phase_15`):
   - run from `--stage serve` with mixed star results
   - assert the meter total, the rank and the badges shown
   - save `15_tray.png`, `15_itadakimasu.png`, `15_tasting.png` and `15_scorecard.png`

## Acceptance checks

- [ ] Carrying the tray looks right in front of and behind furniture (the depth sort includes the tray).
- [ ] The feast flows without input and feels like a reward. Its length is about 60–75 s, and F8 shortens it.
- [ ] The reactions match each dish's stars. The meter total equals the sum of the dish stars, and the rank matches §8.3.
- [ ] The badges are correct for scripted runs (all four earned on an F8 run; none on a deliberately sloppy run).
- [ ] Play again starts a clean kitchen with topped-up stock. Finish leaves the scene, stopping all loops.
- [ ] The previews are saved.

## Report notes

Cover:
- the feast as the "dining experience" payoff
- the camera tour (pan and zoom tweens)
- staged reveals: star dings with rising pitch, the meter fill, stamp physics, badge flips
- variable rewards (hidden badges and replay)
