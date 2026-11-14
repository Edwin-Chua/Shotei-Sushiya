# Phase 17 — Audio pass

**Goal:** Every sound in `audio_needed.md` is wired through one manifest and one mixer:
- music crossfades from afternoon to evening to feast
- ambience follows the time of day
- music ducks in panels and during the toss
- loops are owned by the stations and stop correctly
- footsteps on the wooden floor
- the jingles
- volumes follow the Settings sliders

**Depends on:** Phases 01–16.
**Requirement IDs:** S4-A01, S4-A02, S4-A03, S4-A04, S4-A06, S4-A08, S4-A09, S4-T02.

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/proposal.md` §12.6, §15.4
- `docs/kitchen/audio_needed.md` (every file, path and priority)
- Code:
  - `game/shared/audio.py` (`Music`, `get_music`, `SoundEffect`, `LoopingSoundEffect`, the existing getters)
  - `game/screens/settings.py` (`_set_music` updates a fixed list of tracks; `_set_sound` updates the click sound only)
  - `game/shared/player/character.py` (`walk` hard-codes `get_footstep_sound()`)
  - `game/locations/restaurant/scene.py` (music start/stop and `on_hide_view`)

## Tasks

1. **Manifest** — `game/locations/kitchen/sounds.py`
   - Every music track, ambience, jingle and SFX ID from `audio_needed.md`, mapped to a path stem.
   - The resolver tries `.wav`, then `.mp3` for that stem.
   - The base volume and the loop flag for each sound. Start from these targets on the 0-100 scale and adjust by ear:
     - one-shot effects 60-70, and louder (75-80) for the quietest ones: `star_ding`, `rice_press`, `plate_place`, `egg_crack`, `knife_slice`
     - station loops 45-55 at full intensity
     - music 15-25, always below the effects
     - ambience at about 35 % of the music level, as below
   - Replace every placeholder sound used in earlier phases (click-sound stand-ins, `COLLECTED_SFX` for J1, and so on) with manifest lookups. Keep the existing `water_pouring.mp3` for pouring and vinegar.
2. **Mixer** — `game/locations/kitchen/mixer.py`: `KitchenMixer`, owned by the scene.
   - **Master levels:** read once per frame:
     - music level: `get_island_music().volume` — the value the Settings music slider writes
     - sound level: `get_click_sound().volume` — the value the Sound slider writes
     - apply them as multipliers, so the kitchen follows Settings without editing `settings.py`
   - **Music crossfader:**
     - `afternoon` from the intro
     - `evening` on `time_of_day_changed('dusk')`
     - `feast` on `feast_started`
     - 2 s crossfades, built by ramping the `Music.volume` of two tracks
     - every track stops in `on_hide_view`; the credits use the title music
   - **Ducking:** ×0.5 while a station panel is open and ×0.3 between `rhythm_started` and `rhythm_finished`, smoothed over 0.3 s. The panel effects (slice, press, pour, plate) are recorded close and quiet, so a gentler duck lets the music bury them.
   - **Ambience:**
     - AMB1 ↔ AMB2 crossfade, following `time_of_day_changed` (the keyframe `ambience` value from Phase 14)
     - kept quiet, at about 35 % of the music level
   - **SFX helper:** `play(name, pitch_jitter=0.04, speed=None)` using the `SoundEffect(path, volume, speed)` speed parameter.
   - **Event jingles:**
     - J1 on `rice_ready` and `dish_completed`
     - J2 (if present) on `perfect`; otherwise `star_ding` at speed 1.5
     - J3 when the rank stamp lands (feast emits `rank_revealed`; add that event if it is missing)
   - **Pause:** owned loops stop (each station's `set_active(False)`); music keeps playing, as in the other scenes.
3. **Station loops:** audit `boil_loop`, `sizzle_loop` and `flame_loop` in every station.
   - Volume follows the state, re-applied each frame through `LoopingSoundEffect.set_active` plus the player volume.
   - They stop on step end, panel exit, pause and `on_hide_view`.
   - Add a check that asserts nothing is still playing after each of these.
4. **Wooden footsteps:** a tiny, additive shared change.
   - In `game/shared/player/character.py`, give `DirectionalCharacter` an optional instance attribute `footstep_sound = None`.
   - `walk()` uses `self.footstep_sound or get_footstep_sound()`. The default behaviour is unchanged for every other scene.
   - `KitchenCharacter` sets it to the `footstep_wood` `SoundEffect` when the file exists.
   - Record the change in `docs/project_structure.md` (shared code changes).
5. **Rhythm:** confirm the Phase 11 drums use the manifest sounds and still trigger within one frame of the beat. Log the differences once in the check tool.
6. **Check tool** (`check_phase_17`):
   - run the full flow with presenter keys
   - assert the expected music track at each stage, ducking during panels and rhythm, and no loop playing after pause, exit or hide
   - run with the kitchen audio folder hidden (or the manifest pointed at a missing folder) and assert it is silent and does not crash

## Acceptance checks

- [ ] With all files present, every event is audible and the mix is balanced: music under the SFX, ambience under the music.
- [ ] With the music playing, the quietest station effects (knife slice, rice press, plate place, egg crack) can be heard clearly inside their panels. Play each one with the music at the default Settings level.
- [ ] The crossfades are smooth: afternoon → evening at dusk → feast at "Itadakimasu!" → title music in the credits.
- [ ] The Settings sliders (open pause → Settings) change the kitchen music and SFX levels.
- [ ] The footsteps sound like wood in the kitchen and still like grass in the restaurant and farm.
- [ ] No sound continues after leaving a station, pausing, or leaving the scene. With no files present, it is silent and nothing crashes.

## Report notes

Cover:
- the audio architecture (manifest, mixer, events)
- crossfades and ducking as audio effects
- the ambience following the lighting arc
- pitch variation to avoid repetition
- the one shared hook, and why it was the least invasive option
