# Scene 4 — Audio

The music, ambience and sound effects the kitchen needs, where each file goes, and how to get it. The design reasons are in [proposal.md](proposal.md) §12.6. Visual assets are in [assets_needed.md](assets_needed.md).

**How to use this list**

1. Make or download each file. Music has a prompt for an AI music generator; sound effects have search keywords for free libraries (Freesound with the CC0 filter, Pixabay Sound Effects, Mixkit, Kenney).
2. Save it at the **exact path**. The manifest also accepts the same name with `.wav` or `.mp3`, so `sizzle_loop.wav` and `sizzle_loop.mp3` both work. Avoid `.ogg`: on Windows, pyglet may not decode it without FFmpeg.
3. Fill in the **Licence / source** column as you go. You need it for the credits screen (`assets/data/kitchen_credits.json`, Phase 16) and for your report.
4. Missing files are simply silent; the game never crashes on them.

**Format tips**

- **Loops** (sizzle, boil, flame): use **WAV**, because MP3 adds a tiny gap at the loop point. Music and ambience can be MP3, like the rest of the game.
- **Trim the silence at the start** of every one-shot. Timing matters for knife, taiko and ding sounds.
- 44.1 kHz. Mono is fine for sound effects. Keep peaks below −1 dBFS, and keep music roughly as loud as `assets/audio/farming_island.mp3`.

---

## A. Already in the repo (reused)

| File | Used for |
| --- | --- |
| `assets/sound_effect/water_pouring.mp3` | Water into the kama; cut short for the vinegar |
| `assets/sound_effect/received_an_item.mp3` | Fallback for the dish-complete jingle (the shared banner already plays it) |
| `assets/sound_effect/clicked.mp3` | UI buttons (scorecard) |
| `assets/audio/main_menu.mp3` | Credits music (the game ends where it began) |
| `assets/audio/animalese.wav` | Voices: Mum (pitch 1.15), Dad (0.95), player (Shōtei 1.25 / Iketei 1.00) |

---

## B. Music (must)

| ID | Path | Length | Used | Licence / source |
| --- | --- | --- | --- | --- |
| M1 | `assets/audio/kitchen_afternoon.mp3` | 90–150 s loop | Cooking (intro → 3rd dish) | |
| M2 | `assets/audio/kitchen_evening.mp3` | 90–150 s loop | Dusk, lanterns, serving | |
| M3 | `assets/audio/kitchen_feast.mp3` | 60–120 s loop | "Itadakimasu!" → scorecard | |

**M1 — Afternoon Kitchen**
```text
Instrumental cosy lo-fi Japanese cooking music for a pixel-art video game. Koto and shamisen melody over soft brushed drums, light shaker, warm upright bass and gentle Rhodes piano. 90 BPM, major key, relaxed and cheerful, sunny afternoon in a small seaside restaurant kitchen. No vocals. Seamless loop, about 2 minutes.
```

**M2 — Lantern Evening**
```text
Instrumental calm evening Japanese music for a pixel-art video game. Shakuhachi flute and soft koto over warm pads, distant wind chimes, very light percussion. 70 BPM, peaceful and nostalgic, paper lanterns glowing at dusk while dinner is almost ready. No vocals. Seamless loop, about 2 minutes.
```

**M3 — Family Feast**
```text
Instrumental festive Japanese celebration music for a pixel-art video game. Taiko drums, shamisen, shinobue flute and hand claps, bright and joyful, a family dinner that feels like a summer matsuri. 110 BPM, major key. No vocals. Seamless loop, about 90 seconds.
```

## C. Jingles

| ID | Path | Length | Used | Priority | Licence / source |
| --- | --- | --- | --- | :-: | --- |
| J1 | `assets/sound_effect/kitchen/jingle_dish_complete.mp3` | 2–3 s | Rice Ready, each dish complete | must | |
| J2 | `assets/sound_effect/kitchen/sting_perfect.mp3` | 0.5–1 s | Perfect judgements (otherwise a high-pitched star ding) | nice | |
| J3 | `assets/sound_effect/kitchen/fanfare_feast_rank.mp3` | 5–8 s | Feast Rank stamp | must | |

- **J1:** "Short 2–3 second bright victory jingle: a quick koto glissando landing on a soft chime, cheerful, ends cleanly with no tail."
- **J2:** "Very short sparkling chime sting, 0.5–1 second, magical and bright, for a perfect action in a cosy game."
- **J3:** "Festive 6-second fanfare: one big taiko hit, a shamisen flourish and a cymbal swell, triumphant and warm, ending on a held major chord."

## D. Ambience (must)

| ID | Path | Length | Used | Licence / source |
| --- | --- | --- | --- | --- |
| AMB1 | `assets/audio/kitchen_ambience_afternoon.mp3` | 60–120 s loop | Afternoon → sunset | |
| AMB2 | `assets/audio/kitchen_ambience_evening.mp3` | 60–120 s loop | Dusk → night | |

- **AMB1:** "Japanese garden afternoon ambience: gentle birdsong (bush warbler, sparrows), distant soft waves, light breeze, an occasional wind chime. Seamless loop." Keywords: `japanese garden ambience birds`, `uguisu`, `seaside afternoon ambience`.
- **AMB2:** "Japanese summer night ambience: crickets and bell crickets (suzumushi), soft breeze, distant waves, very calm. Seamless loop." Keywords: `crickets night ambience loop`, `suzumushi`, `summer night japan ambience`.

## E. Sound effects

All paths start with `assets/sound_effect/kitchen/`.

| ID | File | Used for | Priority | Search keywords | Licence / source |
| --- | --- | --- | :-: | --- | --- |
| S01 | `footstep_wood.wav` | Walking on the kitchen floor (one soft step; the game varies the pitch) | must | footstep wooden floor soft indoor single | |
| S02 | `rice_pour.mp3` | Raw rice poured into the kama | must | uncooked rice pouring pot, rice grains pour | |
| S03 | `gas_ignite.mp3` | First turn of the gas knob | must | gas stove ignition click whoosh | |
| S04 | `boil_loop.wav` | Kama boiling (volume follows the boil) | must | boiling water pot bubbling loop | |
| S05 | `lid_rattle.mp3` | Kama lid rattling, temptation moments | must | pot lid rattle boiling, lid clatter | |
| S06 | `steam_hiss.mp3` | Steam bursts, reveal, sauce explosion | must | steam hiss burst, steam release | |
| S07 | `rice_scoop.mp3` | Paddle scoops of cooked rice | must | scoop rice paddle, sticky rice squish soft | |
| S08 | `wood_thunk.mp3` | Wooden lids placed (kama, ohitsu) | must | wooden lid close knock, small wood thud | |
| S09 | `fan_whoosh.mp3` | Each fan stroke (pitch follows speed) | must | paper fan whoosh, hand fan swish | |
| S10 | `knife_slice.mp3` | Each sashimi cut | must | knife slice cutting board, sashimi cut | |
| S11 | `rice_press.mp3` | Moulding presses | must | soft squish press, dough press | |
| S12 | `plate_place.mp3` | Nigiri on the board, dishes on the table | must | ceramic plate set down, plate clink | |
| S13 | `sizzle_burst.mp3` | Beef or ingredients hitting the hot pan | must | meat hitting hot pan sizzle | |
| S14 | `sizzle_loop.wav` | Frying (volume follows the heat) | must | frying pan sizzle loop | |
| S15 | `egg_crack.mp3` | Egg crack | must | egg crack | |
| S16 | `pan_toss.mp3` | Fried-rice toss (whoosh with a metal clang) | must | wok toss, pan flip whoosh metal | |
| S17 | `flame_burst.mp3` | Wok-hei flare on a Perfect toss | must | fire whoosh flare, flambe | |
| S18 | `taiko_don.wav` | Toss beats; "Itadakimasu!" hit | must | taiko drum hit, japanese drum don | |
| S19 | `taiko_ka.wav` | Count-in clicks | must | taiko rim hit, drum rim click | |
| S20 | `star_ding.wav` | Each star (pitched up for the 2nd and 3rd) | must | bell ding bright short, achievement ding | |
| S21 | `lantern_light.mp3` | Each lantern lighting (pitch rises through the cascade) | must | soft bell chime, single wind chime | |
| S22 | `stamp_thump.mp3` | Feast Rank stamp landing | must | stamp thump, heavy rubber stamp | |
| S23 | `flame_loop.wav` | Gas flame under the kama and pans | nice | gas burner flame loop | |
| S24 | `oil_pop.mp3` | Oil crackles while searing | nice | oil crackle pops | |
| S25 | `station_whoosh.mp3` | Zoom into or out of a station | nice | soft swoosh transition | |
| S26 | `badge_reveal.mp3` | Badge flip on the scorecard | nice | magic shimmer short | |
| S27 | `cough.mp3` | Dad coughing at charred beef | nice | man cough short cartoon | |

---

## F. Delivery checklist

| Group | Items | Delivered |
| --- | --- | :-: |
| Music | M1, M2, M3 | 0 / 3 |
| Jingles | J1, J3 (must), J2 (nice) | 0 / 3 |
| Ambience | AMB1, AMB2 | 0 / 2 |
| Sound effects (must) | S01–S22 | 0 / 22 |
| Sound effects (nice) | S23–S27 | 0 / 5 |
