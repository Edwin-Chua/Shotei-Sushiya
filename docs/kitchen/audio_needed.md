# Scene 4 — Audio

The music, ambience and sound effects the kitchen needs, where each file goes, and how to get it. The design reasons are in [proposal.md](proposal.md) §12.6. Visual assets are in [assets_needed.md](assets_needed.md).

## Still to make (2026-11-14)

**Music and ambience (4):** `assets/audio/kitchen_evening.mp3` (M2), `assets/audio/kitchen_feast.mp3` (M3), `assets/audio/kitchen_ambience_afternoon.mp3` (AMB1), `assets/audio/kitchen_ambience_evening.mp3` (AMB2).

**Optional:** `assets/sound_effect/kitchen/footstep_wood.wav` (S01). The shared grass footstep plays until it exists.

Every other sound effect and jingle is delivered, and M1 is in. The checklist at the bottom has the counts.

**How to use this list**

1. Make or download each file. Music has a prompt for an AI music generator; sound effects have search keywords for free libraries (Freesound with the CC0 filter, Pixabay Sound Effects, Mixkit, Kenney).
2. Save it at the **exact path**. The manifest also accepts the same name with `.wav` or `.mp3`, so `sizzle_loop.wav` and `sizzle_loop.mp3` both work. Avoid `.ogg`: on Windows, pyglet may not decode it without FFmpeg.
3. Fill in the **Licence / source** column as you go. You need it for the credits screen (`assets/data/kitchen_credits.json`, Phase 16) and for your report.
4. Missing files are simply silent; the game never crashes on them.

**Format tips**

- **Loops** (sizzle, boil, flame): use **WAV**, because MP3 adds a tiny gap at the loop point. Music and ambience can be MP3, like the rest of the game.
- **Trim the silence at the start** of every one-shot. Timing matters for knife, taiko and ding sounds.
- 44.1 kHz. Mono is fine for sound effects. Keep peaks below −1 dBFS, and keep music roughly as loud as `assets/audio/farming_island.mp3`.
- **Normalise every sound effect** so its peak sits near −1 dBFS. A file that is much quieter than the rest can only be fixed by turning it up in code, which makes the others clip. The close-recorded one-shots (knife, rice press, plate, egg, star ding) are the usual culprits. Check them with the music on.

## Wanted first — for what is already in the game

| # | ID | Path | Plays when | Status |
| :-: | --- | --- | --- | :-: |
| 1 | M1 | `assets/audio/kitchen_afternoon.mp3` | All the time in the kitchen | ✅ |
| 2 | S04 | `assets/sound_effect/kitchen/boil_loop.wav` | The kama boiling | ✅ |
| 3 | S02 | `assets/sound_effect/kitchen/rice_pour.wav` | Each scoop of rice into the kama | ✅ |
| 4 | S03 | `assets/sound_effect/kitchen/gas_ignite.mp3` | The first turn of the gas knob | ✅ |
| 5 | S05 | `assets/sound_effect/kitchen/lid_rattle.wav` | The lid rattling | ✅ |
| 6 | S06 | `assets/sound_effect/kitchen/steam_hiss.wav` | Boiling over, peeking, the reveal | ✅ |
| 7 | S08 | `assets/sound_effect/kitchen/wood_thunk.wav` | The lid landing on the kama | ✅ |
| 8 | S20 | `assets/sound_effect/kitchen/star_ding.wav` | Each star after a step | ✅ |

All eight are in (2026-11-14). How they play:

- **M1** starts when the kitchen opens, at the Music setting's level, and the other scenes' tracks are stopped. It pauses while the Settings or Guide screen is open and picks up where it was.
- **S03** runs 16 s (it carries on burning after the ignition), so only its first 2.5 s are played.
- **S05** loops while the pot boils hard, louder the harder it boils, and stops when the boil drops. Each temptation rattle in the rest plays its first 0.9 s.
- **S20** is played a little higher for the 2nd and 3rd star, and louder than the click, because the file is quiet.

The files are only the raw sound; how they play is code, and that is the audio-effects part of the marks. For example, the boil gets louder as the pot boils, each star ding is pitched a little higher than the last, and loops stop on pause.

### Prompts

Paste a prompt into an AI music or sound-effect generator. If you would rather search a free library, the keywords are in sections B and E.

**1. M1 — Afternoon Kitchen** — save as `assets/audio/kitchen_afternoon.mp3`
```text
Instrumental cosy lo-fi Japanese cooking music for a pixel-art video game. Koto and shamisen melody over soft brushed drums, light shaker, warm upright bass and gentle Rhodes piano. 90 BPM, major key, relaxed and cheerful, sunny afternoon in a small seaside restaurant kitchen. No vocals. Seamless loop, about 2 minutes.
```

**2. S04 — boiling loop** — save as `assets/sound_effect/kitchen/boil_loop.wav` (WAV, so it loops without a gap)
```text
Seamless loop, about 8 seconds: water boiling hard inside a heavy iron rice pot with a wooden lid on - rolling bubbles and soft gurgling, steady and even, recorded close. No kitchen noise, no voices, no music. The end must join the start without a click.
```

**3. S02 — rice pour** — save as `assets/sound_effect/kitchen/rice_pour.mp3`
```text
About 1.5 seconds: one cup of dry uncooked rice poured quickly into an empty iron pot - a rush of hard little grains pattering on metal, recorded close, ending cleanly. No music, no voices.
```

**4. S03 — gas ignite** — save as `assets/sound_effect/kitchen/gas_ignite.mp3`
```text
About 1 second: a gas stove knob turned on - two quick sharp igniter clicks, then a soft whoosh as the blue flame catches. Recorded close and clean. No music, no voices.
```

**5. S05 — lid rattle** — save as `assets/sound_effect/kitchen/lid_rattle.mp3`
```text
About 1 second: a heavy wooden lid rattling on a boiling iron pot as steam lifts it - three quick hollow wooden knocks against the iron rim. Recorded close. No music, no voices.
```

**6. S06 — steam hiss** — save as `assets/sound_effect/kitchen/steam_hiss.mp3`
```text
About 1 second: a burst of hot steam escaping from under a pot lid - a sharp hiss that fades out quickly. Recorded close and clean. No music, no voices.
```

**7. S08 — wooden thunk** — save as `assets/sound_effect/kitchen/wood_thunk.mp3`
```text
Under half a second: a thick wooden lid set down on top of a pot - one soft, low, hollow wooden thunk with no ringing. Recorded close. No music, no voices.
```

**8. S20 — star ding** — save as `assets/sound_effect/kitchen/star_ding.wav` (the game plays it higher for the 2nd and 3rd star)
```text
Under half a second: one bright, clean bell ding for earning a star in a cosy video game - soft attack, a short sparkly tail, a single note. No music bed, no voices.
```

Trim any silence at the start of each one-shot before saving.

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

**M1 — Afternoon Kitchen** — its prompt is under *Wanted first* (#1).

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
| J1 | `assets/sound_effect/kitchen/jingle_dish_complete.wav` | 2–3 s | Rice Ready, each dish complete | must | |
| J2 | `assets/sound_effect/kitchen/sting_perfect.wav` | 0.5–1 s | Perfect judgements (otherwise a high-pitched star ding) | nice | |
| J3 | `assets/sound_effect/kitchen/fanfare_feast_rank.wav` | 5–8 s | Feast Rank stamp | must | |

All three jingles are in (2026-11-14), as `.wav`.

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

Delivered (2026-11-14): every row below except S01. They arrived as `.wav`, apart from `gas_ignite.mp3`; the game finds a sound by its name with either ending, so the endings in the table do not matter.

| ID | File | Used for | Priority | Search keywords | Licence / source |
| --- | --- | --- | :-: | --- | --- |
| S01 | `footstep_wood.wav` | Walking on the kitchen floor (one soft step; the game varies the pitch) | nice | footstep wooden floor soft indoor single | |
| S02 | `rice_pour.wav` | Raw rice poured into the kama | must | uncooked rice pouring pot, rice grains pour | |
| S03 | `gas_ignite.mp3` | First turn of the gas knob | must | gas stove ignition click whoosh | |
| S04 | `boil_loop.wav` | Kama boiling (volume follows the boil) | must | boiling water pot bubbling loop | |
| S05 | `lid_rattle.wav` | Kama lid rattling, temptation moments | must | pot lid rattle boiling, lid clatter | |
| S06 | `steam_hiss.wav` | Steam bursts, reveal, sauce explosion | must | steam hiss burst, steam release | |
| S07 | `rice_scoop.mp3` | Paddle scoops of cooked rice | must | scoop rice paddle, sticky rice squish soft | |
| S08 | `wood_thunk.wav` | Wooden lids placed (kama, ohitsu) | must | wooden lid close knock, small wood thud | |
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

## E2. Prompts for the remaining sound effects

Paste each prompt into an AI sound-effect generator, pick the best of the variants it gives you, trim the silence at the start and save it at the path shown. All paths start with `assets/sound_effect/kitchen/`. `.wav` or `.mp3` both work. Loops must be **WAV**. S02–S06, S08 and S20 are already delivered, so they are not repeated here.

Every prompt ends with "No music, no voices" so the generator does not add a background bed. The one exception is S27, which is a voice on purpose.

**Walking and prep**

**S01 — footstep (optional)** — `footstep_wood.wav` — the kitchen already walks with the shared grass footstep, so skip this unless you want a wooden sound
```text
Under 0.3 seconds: one soft footstep of a person in slippers on a wooden kitchen floor - a single muted, low wooden tap, no echo, no squeak. Recorded close. No music, no voices.
```

**S07 — rice scoop** — `rice_scoop.mp3`
```text
About 0.8 seconds: a wooden rice paddle scooping soft, warm, sticky cooked rice out of a wooden tub - one soft squish with a faint rustle of wet grains, ending cleanly. Recorded close. No music, no voices.
```

**S09 — fan whoosh** — `fan_whoosh.mp3`
```text
About 0.5 seconds: one stroke of a handheld paper fan cooling a bowl of rice - a quick, soft, airy whoosh that rises and falls, no tonal ring. Recorded close. No music, no voices.
```

**S10 — knife slice** — `knife_slice.mp3`
```text
About 0.6 seconds: a sharp sushi knife drawn once through a fresh fillet of raw fish on a wooden cutting board - one smooth, clean slice ending with a soft tap on the board. Recorded close. No music, no voices.
```

**S11 — rice press** — `rice_press.mp3`
```text
About 0.5 seconds: fingers pressing a small handful of warm sushi rice into a wooden mould - one soft squish and compress, quiet and close. No music, no voices.
```

**S12 — plate place** — `plate_place.mp3`
```text
About 0.6 seconds: a small ceramic plate set down gently on a wooden table - one soft clink and a short ceramic settle, no ringing. Recorded close. No music, no voices.
```

**Frying (Gyudon and fried rice)**

**S13 — sizzle burst** — `sizzle_burst.mp3`
```text
About 1.5 seconds: slices of beef dropped onto a very hot oiled frying pan - a sudden loud sizzle burst that settles into a lighter crackle. Recorded close. No music, no voices.
```

**S14 — sizzle loop** — `sizzle_loop.wav` (WAV, so it loops without a gap)
```text
Seamless loop, about 8 seconds: steady sizzling of beef and vegetables frying in a hot pan - even and constant, no single loud pop standing out, recorded close. The end must join the start without a click. No music, no voices.
```

**S15 — egg crack** — `egg_crack.mp3`
```text
Under 0.5 seconds: one raw egg cracked on the rim of a bowl - a single sharp crack, then a tiny soft plop of egg into the bowl. Recorded close. No music, no voices.
```

**S16 — pan toss** — `pan_toss.mp3`
```text
About 1 second: a cook tossing fried rice in a steel wok - a quick whoosh of rice leaving the pan, then a short metallic clang as the wok comes back down. Recorded close. No music, no voices.
```

**S17 — flame burst** — `flame_burst.mp3`
```text
About 1 second: a big burst of flame flaring up from a wok over a hot gas burner - a deep, warm whoomph that fades out fast. Recorded close. No music, no voices.
```

**S23 — flame loop** — `flame_loop.wav` (WAV, so it loops without a gap)
```text
Seamless loop, about 6 seconds: a gas stove burner burning steadily - a soft, even blue-flame hiss with a low airy roar, no clicks, no pot or pan sounds. The end must join the start without a click. No music, no voices.
```

**S24 — oil pops** — `oil_pop.mp3`
```text
About 1 second: hot cooking oil crackling in a pan - three or four small random oil pops and crackles, quiet, recorded close. No music, no voices.
```

**Taiko and feast**

**S18 — taiko don** — `taiko_don.wav`
```text
Under 1.5 seconds: one strike on the centre of a large Japanese taiko drum - a single deep, round "don" with a short natural boom, dry, nothing else playing. No music, no voices.
```

**S19 — taiko ka** — `taiko_ka.wav`
```text
Under 0.4 seconds: one sharp tap on the rim of a Japanese taiko drum - a high, dry "ka" click with no ring. No music, no voices.
```

**S21 — lantern light** — `lantern_light.mp3` (the game raises the pitch for each lantern, so it must be one clean note)
```text
About 1 second: one soft, glassy chime bell - a single clean note with a gentle warm tail, like a paper lantern lighting up. No music, no voices.
```

**S22 — stamp thump** — `stamp_thump.mp3`
```text
Under 0.7 seconds: a heavy rubber stamp pressed hard onto thick paper - one dull, solid thump with a tiny paper rustle, no ringing. Recorded close. No music, no voices.
```

**Extras (nice to have)**

**S25 — station whoosh** — `station_whoosh.mp3`
```text
About 0.6 seconds: a soft, smooth swoosh for a camera zooming in - a gentle airy rise and fall, no pitched tone. No music, no voices.
```

**S26 — badge reveal** — `badge_reveal.mp3`
```text
About 1 second: a short magical shimmer for a badge being revealed - a quick rising sparkle of tiny bells that ends in a soft twinkle. No music bed, no voices.
```

**S27 — cough** — `cough.mp3`
```text
Under 1 second: a middle-aged man giving one short, polite cough, slightly cartoonish, as if he has breathed in a bit of kitchen smoke. Dry, no echo, no music.
```

---

## F. Delivery checklist

| Group | Items | Delivered |
| --- | --- | :-: |
| Music | M1, M2, M3 | 1 / 3 |
| Jingles | J1, J3 (must), J2 (nice) | 3 / 3 |
| Ambience | AMB1, AMB2 | 0 / 2 |
| Sound effects (must) | S02–S22 | 21 / 21 |
| Sound effects (nice) | S01, S23–S27 | 5 / 6 (S01 still wanted) |
