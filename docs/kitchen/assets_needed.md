# Scene 4 — Visual assets

Everything the kitchen scene shows, where each file goes, and how to make the ones that do not exist yet. Audio is in [audio_needed.md](audio_needed.md). The design reasons are in [proposal.md](proposal.md) §7 and §12.

## Still to make (2026-11-14)

**Needed (10):**

- Gyudon, first (the stove shows black boxes for them now; full prompts under *Wanted first*, #19–24): `frying_pan_empty`, `beef_slice_raw`, `sauce_jug`, `eggshell_halves`, `bowl_empty`, `bowl_rice`
- Fried rice plate (the plating step shows a black box for it now; full prompt under *Wanted first*, #25): `plate_empty`
- Characters (the parents and their emotes show as black boxes at the table now): `assets/characters/parents/mum_sheet.png`, `assets/characters/parents/dad_sheet.png`, `assets/effects/kitchen/emotes.png` — prompts CH-MUM, CH-DAD and FX-EMOTES under B2
- Serving: `tray` (the feast's tray shows as a black box over the player's head now)

The gyudon and serving files go in `assets/items/kitchen/`. The fish blocks, the knife, the three whole fish and the geta board are all in (the whole fish are the fishing scene's pictures in `assets/items/fish/`).

**Nice to have (4):** `wok`, `ui/badges`, `ui/rank_stamp`, `assets/backgrounds/feast_ending`. The game draws a stand-in without them; the badges and the rank stamp show as black boxes on the scorecard now.

**Not needed:** `kama_rice_raw` and `kama_rice_cooked` (the rice in the pot is drawn in code, so these are optional), `shamoji` (the scoop doubles as the paddle), `ui/gas_knob` and `ui/stars` (both are drawn in code).

Everything else on this page is delivered. The checklist at the bottom has the counts.

**How to use this list**

1. Generate an asset with its prompt. Attach the listed reference images; they are what keeps the style consistent.
2. Save it at the **exact path** shown, as a PNG with real transparency (RGBA), unless the entry says otherwise.
3. Run `python -m dev.run_kitchen`. The asset manifest picks the file up automatically. Until a file exists, the game shows a black box with its name in its place, so nothing is blocked.
4. Tick the **Status** column. Phase 18 does the final size, anchor and slicing tuning for everything delivered.

**Rules for every image**

- **Pixel art** with crisp edges, matching `assets/items/kitchen/*.png` and `assets/backgrounds/kitchen.jpg`: chunky clusters, 1–2 px dark brown outline, warm palette, light from the top-left, slightly elevated three-quarter view.
- **Real transparency** for sprites and sheets — not a painted checkerboard and not white. If a generator bakes a checkerboard or white background, remove it before saving (the jug was fixed this way); the game does not key backgrounds out.
- **No text** inside images (labels, logos, numbers). The game draws all text itself.
- **Size:** any size is fine. The code trims transparent margins and scales with nearest-neighbour. Typical generator sizes are 1024×1024 (props) and 1536×1024 (sheets, backdrops).
- **Sheets:** equal cells, generous transparent gaps, no grid lines or numbers. The character must stay the same size and stand on the same baseline in every cell.
- **Effects are code, not images.** Nothing here asks for an effect; flames, steam, sparks, light and the rest are made in code.

## Wanted first — for what is already in the game

These replace the objects the kama panel draws in code today, biggest improvement first. Each one has a complete prompt below: attach the listed reference images, paste the prompt, and save the result at the path.

**Effects are not on this list on purpose.** Anything that moves, glows or changes (flames, steam, smoke, sparks, splashes, heat shimmer, light, glow, transitions, shake) is made in code, because that is what the special-effects marks are for. The gas flames, for example, are a small fire simulation (`fire.py`). Only objects, backgrounds, characters and icons come from generated images.

| # | ID | Path | What it replaces | Status |
| :-: | --- | --- | --- | :-: |
| 1 | BG-RICE | `assets/backgrounds/kitchen_closeup_rice.png` | The plain stand-in background of the whole kama panel | ✅ |
| 2 | RT-KAMA-OPEN | `assets/items/kitchen/kama_open.png` | The pot with its lid off (was `kama.png` cut in half, plus drawn ellipses) | ✅ |
| 3 | RT-KAMA-LID | `assets/items/kitchen/kama_lid.png` | The lid that drops on, rattles and slides away | ✅ |
| 4 | RT-RICE-RAW | `assets/items/kitchen/kama_rice_raw.png` | The raw rice under water inside the pot | optional |
| 5 | RT-RICE-COOKED | `assets/items/kitchen/kama_rice_cooked.png` | The glossy cooked rice at the reveal | optional |
| 6 | N-JUG | `assets/items/kitchen/water_jug.png` | The jug that pours the water | ✅ |
| 7 | N-SCOOP | `assets/items/kitchen/rice_scoop.png` | The scoop dragged from the sack | ✅ |
| 8 | UI-KNOB | `assets/items/kitchen/ui/gas_knob.png` | The gas knob that turns with the flame | not needed |
| 9 | UI-FINGER | `assets/items/kitchen/ui/finger_gauge.png` | The finger beside the water gauge | ✅ |
| 10 | N-STARS | `assets/items/kitchen/ui/stars.png` | The stars after every step | not needed |
| 11 | FI-SALMON | `assets/items/kitchen/salmon_block.png` | The salmon block on the cutting board (a black box now) | ✅ |
| 12 | FI-RED | `assets/items/kitchen/red_tuna_block.png` | The red tuna block | ✅ |
| 13 | FI-WHITE | `assets/items/kitchen/white_tuna_block.png` | The white tuna block | ✅ |
| 14 | FI-KNIFE | `assets/items/kitchen/knife.png` | The knife that follows the mouse while slicing (a black box now) | ✅ |
| 15 | FI-SALMON-WHOLE | `assets/items/fish/salmon.png` | The whole salmon that arrives on the board (a black box now) | ✅ (the fishing scene's own fish picture, head to the left; no new file needed) |
| 16 | FI-RED-WHOLE | `assets/items/fish/red_tuna.png` | The whole red (bluefin) tuna | ✅ (the fishing scene's own fish picture, head to the left; no new file needed) |
| 17 | FI-WHITE-WHOLE | `assets/items/fish/white_tuna.png` | The whole white tuna (albacore) | ✅ (the fishing scene's own fish picture, head to the left; no new file needed) |
| 18 | SV-GETA | `assets/items/kitchen/sushi_geta.png` | The wooden board the three nigiri are served on | ✅ |
| 19 | GY-PAN | `assets/items/kitchen/frying_pan_empty.png` | The frying pan on the stove's burner (a black box now) | ☐ |
| 20 | GY-BEEF | `assets/items/kitchen/beef_slice_raw.png` | One raw slice of beef: dragged into the pan, browned and flipped | ☐ |
| 21 | GY-SAUCE | `assets/items/kitchen/sauce_jug.png` | The jug that pours the sauce into the pan | ☐ |
| 22 | GY-SHELL | `assets/items/kitchen/eggshell_halves.png` | The two halves of the cracked egg flying apart | ☐ |
| 23 | GY-BOWL | `assets/items/kitchen/bowl_empty.png` | The empty donburi bowl that pops onto the worktop | ☐ |
| 24 | GY-BOWL-RICE | `assets/items/kitchen/bowl_rice.png` | The same bowl filled with rice, before the toppings slide in | ☐ |
| 25 | FR-PLATE | `assets/items/kitchen/plate_empty.png` | The empty plate the fried rice is tipped onto | ☐ |

Everything delivered is wired in (2026-11-14). The pot stands on the burner painted in the backdrop, the lid sits on its rim, and a pointer that turns is drawn on the backdrop's painted brass knob, so UI-KNOB is not needed. The drawn stars are kept, so N-STARS is not needed either. The scoop arrived as an empty wooden scoop; the heap of rice in it is drawn in code. RT-RICE-RAW and RT-RICE-COOKED are optional: the rice inside the pot is drawn in code (raw grains under water, turning glossy white at the reveal), and those images would only replace that.

11–18 are for the cutting counter (Phases 08–09), which shows a black box in place of each until it exists. Each fish arrives whole (15–17): the player cuts off its head and tail and slices along its back, and it becomes its block (11–13), which is then sliced. The pictures appear as soon as they are saved. The game cuts the whole fish and the blocks into strips along the cut lines, so keep each block looking the same all along its length. Once the whole fish, the knife and the geta are in, say so: the head and tail cuts are lined up with each fish's gills and tail, the knife's tip with the pointer, and the nigiri with the geta's top.

19–24 are for the gyudon stove (Phase 10), which shows a black box in place of each until it exists. The fried egg is drawn in code, so its white can set from clear to white; the whole egg above the pan is the existing `egg.png`. The two bowls and `gyudon.png` are drawn the same width, so keep the bowl the same size in all three. Once they are in, a few numbers at the top of `game/locations/kitchen/stations/gyudon.py` may need measuring on the new pictures: the pan's inside, handle and lowest row (`PAN_INSIDE`, `PAN_HANDLE`, `PAN_BOTTOM`) and the jug's spout (`JUG_SPOUT`).

### Prompts

**1. BG-RICE** — save as `assets/backgrounds/kitchen_closeup_rice.png` (PNG or JPG, no transparency needed) · attach `assets/backgrounds/kitchen.jpg`
```text
Use case: style-matched game background. Asset: a close-up pixel-art BACKGROUND for a cooking-minigame panel in the cosy Japanese restaurant game Shōtei Sushiya. Attached reference: kitchen.jpg — match its EXACT pixel-art style, palette, wood textures and warm lighting. Landscape 3:2 canvas; the game crops a little from the top and bottom, so keep everything important in the middle band. View: close and slightly elevated, looking down at a worktop as if standing in front of it. Scene: a wooden rice-station bench. A warm cedar worktop fills the lower two-thirds. Slightly LEFT of centre, a small cast-iron single gas burner is set into the worktop with a round black grate (a rice pot will be placed on it by the game); the burner's front edge has room for one round brass dial knob below it. The rest of the worktop is clear, flat and evenly lit. Back wall: pale shoji paper panels between dark wood beams; a few hanging bamboo ladles only in the far top corners. Soft afternoon light from the left. No pots, no food, no rice, no people, no hands, no text, no letters, no UI, no watermark. Crisp pixel art, no blur, no painterly or photographic rendering.
```

**2. RT-KAMA-OPEN** — save as `assets/items/kitchen/kama_open.png` · attach `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference image EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: the SAME iron kama rice pot as the reference but WITHOUT its wooden lid, so the round opening shows from above as a dark ellipse with a visible inner rim; the pot is EMPTY inside; keep exactly the same body shape, colours, flange and side handles. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background. No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**3. RT-KAMA-LID** — save as `assets/items/kitchen/kama_lid.png` · attach `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference image EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: ONLY the wooden lid of the reference kama pot: a thick round cedar lid with two raised wooden handle bars, the same planks and colours, seen from the same angle, nothing else. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background. No background, no pot, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**4. RT-RICE-RAW** — save as `assets/items/kitchen/kama_rice_raw.png` · attach `assets/items/kitchen/kama.png` and `assets/items/plant/rice.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: ONLY the surface inside a rice pot: a wide, flat OVAL (about four times wider than it is tall) of uncooked white rice grains under a thin layer of clear water, with a soft light reflection and a few tiny bubbles. The oval is filled edge to edge; there is no pot, no rim and nothing outside the oval. Centred, filling about 70% of the canvas width. TRUE transparent alpha background outside the oval. No text, no letters, no watermark, no shadow, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**5. RT-RICE-COOKED** — save as `assets/items/kitchen/kama_rice_cooked.png` · attach `assets/items/kitchen/kama.png` and `assets/items/plant/rice.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: ONLY the surface inside a rice pot: a wide, flat OVAL (about four times wider than it is tall) of freshly cooked glossy white rice, plump shiny grains, a few small steam holes and a soft white highlight. The oval is filled edge to edge; there is no pot, no rim and nothing outside the oval. Centred, filling about 70% of the canvas width. TRUE transparent alpha background outside the oval. No steam, no text, no letters, no watermark, no shadow, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**6. N-JUG** — save as `assets/items/kitchen/water_jug.png` · attach `assets/items/kitchen/kama.png` and `assets/items/kitchen/hangiri.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a ceramic water pitcher with a pale celadon glaze, standing upright, its spout pointing LEFT and its handle on the right. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background. No water pouring, no background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**7. N-SCOOP** — save as `assets/items/kitchen/rice_scoop.png` · attach `assets/items/kitchen/kama.png` and `assets/items/plant/rice.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a small square wooden measuring cup (masu) of pale cedar, filled to the brim with raw white rice grains. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background. No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**8. UI-KNOB** — save as `assets/items/kitchen/ui/gas_knob.png` · attach `assets/items/kitchen/kama.png`
```text
Use case: style-matched game UI element. Asset: ONE pixel-art GAS DIAL KNOB for the cosy Japanese restaurant game Shōtei Sushiya, matching the attached reference in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm palette. View: seen STRAIGHT ON from the front, so the knob is a perfect circle, not tilted (the game rotates it). A round brass knob with a darker rim and a raised grip bar running from top to bottom, with a small red pointer dot at the very TOP (12 o'clock). Centred, filling about 70% of a square canvas. TRUE transparent alpha background. No stove, no markings around it, no text, no numbers, no shadow, no blur.
```

**9. UI-FINGER** — save as `assets/items/kitchen/ui/finger_gauge.png` · attach `assets/characters/female_fisher_man/female_fisher_man.png` (for the skin tone)
```text
Use case: style-matched game UI element. Asset: ONE pixel-art FINGER for a water-level gauge in the cosy Japanese restaurant game Shōtei Sushiya, matching the attached reference in style and skin tone. An index finger pointing straight DOWN, seen from the side: the fingertip at the bottom and the first knuckle crease clearly visible about halfway up; the finger is cut off cleanly and straight just above the second knuckle (no hand, no arm). Tall and narrow, centred, filling about 80% of the canvas height. TRUE transparent alpha background. No water, no pot, no text, no shadow, no blur.
```

**10. N-STARS** — save as `assets/items/kitchen/ui/stars.png` · attach `assets/items/kitchen/gyudon.png` (for the outline style)
```text
Use case: game UI icons. Asset: a pixel-art STAR ICON SHEET for the cosy Japanese restaurant game Shōtei Sushiya, crisp pixel art with a 2 px dark brown outline, in the style of the attached reference. Layout: exactly 2 columns x 1 row, two equal square cells, generous transparent separation, no grid lines. Cell 1: an EMPTY star (dark outline, pale cream inside). Cell 2: a FULL golden star with a small white highlight. The same star size and position in both cells. TRUE transparent alpha background. No text, no numbers, no sparkles, no shadow, no blur.
```

**11. FI-SALMON** — save as `assets/items/kitchen/salmon_block.png` · attach `assets/items/kitchen/salmon_slices.png` and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style and colour: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a rectangular block of raw salmon fillet for sashimi (a saku block): bright orange flesh with evenly spaced diagonal white fat lines running across it, exactly the colours of the attached salmon_slices.png, clean straight-cut ends, lying flat and horizontal with its long side running left to right, about two and a half times as long as it is wide, and looking the same all along its length. Single object only, centred, filling about 80% of the canvas width, generous transparent margin. TRUE transparent alpha background. No plate, no cutting board, no knife, no background, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**12. FI-RED** — save as `assets/items/kitchen/red_tuna_block.png` · attach `assets/items/kitchen/red_tuna_slices.png` and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style and colour: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a rectangular block of lean red tuna for sashimi (an akami saku block): deep ruby-red glossy flesh with faint lighter grain lines running across it, exactly the colours of the attached red_tuna_slices.png, clean straight-cut ends, lying flat and horizontal with its long side running left to right, about two and a half times as long as it is wide, and looking the same all along its length. Single object only, centred, filling about 80% of the canvas width, generous transparent margin. TRUE transparent alpha background. No plate, no cutting board, no knife, no background, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**13. FI-WHITE** — save as `assets/items/kitchen/white_tuna_block.png` · attach `assets/items/kitchen/white_tuna_slices.png` and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style and colour: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a rectangular block of white tuna for sashimi (an albacore saku block): pale pinkish-white flesh with soft lighter streaks running across it, exactly the colours of the attached white_tuna_slices.png, clean straight-cut ends, lying flat and horizontal with its long side running left to right, about two and a half times as long as it is wide, and looking the same all along its length. Single object only, centred, filling about 80% of the canvas width, generous transparent margin. TRUE transparent alpha background. No plate, no cutting board, no knife, no background, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**14. FI-KNIFE** — save as `assets/items/kitchen/knife.png` · attach `assets/backgrounds/kitchen_closeup_counter.png` (its knife block) and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left. Subject: a long thin Japanese sashimi knife (yanagiba): a narrow single-edged steel blade with a bright highlight along its cutting edge, a plain light-wood handle and a dark collar between them. It lies diagonally at 45 degrees with the sharp BLADE TIP in the bottom-LEFT corner and the end of the handle in the top-RIGHT corner; the blade is about two thirds of the whole length. Single object only, filling about 80% of a square canvas, generous transparent margin. TRUE transparent alpha background. No hand, no cutting board, no fish, no background, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**15. FI-SALMON-WHOLE** — save as `assets/items/kitchen/salmon_whole.png` · attach `assets/items/kitchen/salmon_slices.png` and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a whole fresh Atlantic salmon, just caught: silvery sides with a soft pink sheen, a darker blue-grey back with small black spots, a pale belly, a clear round eye and a forked tail. It lies on its side, flat and horizontal, with its HEAD on the LEFT and its tail on the right, about three times as long as it is tall, seen from the side and a little from above, as if it were lying on a cutting board. Single object only, centred, filling about 85% of the canvas width, generous transparent margin. TRUE transparent alpha background. No cutting board, no plate, no knife, no ice, no background, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**16. FI-RED-WHOLE** — save as `assets/items/kitchen/red_tuna_whole.png` · attach `assets/items/kitchen/red_tuna_slices.png` and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a whole fresh bluefin tuna, just caught: a deep navy-blue back, a bright silver belly, a row of small yellow finlets near the tail, short dark fins and a crescent-shaped tail. It lies on its side, flat and horizontal, with its HEAD on the LEFT and its tail on the right, about three times as long as it is tall, seen from the side and a little from above, as if it were lying on a cutting board. Single object only, centred, filling about 85% of the canvas width, generous transparent margin. TRUE transparent alpha background. No cutting board, no plate, no knife, no ice, no background, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**17. FI-WHITE-WHOLE** — save as `assets/items/kitchen/white_tuna_whole.png` · attach `assets/items/kitchen/white_tuna_slices.png` and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a whole fresh albacore (white) tuna, just caught: a dark steel-blue back fading to a silvery-white belly, very long pectoral fins along its side and a crescent-shaped tail. It lies on its side, flat and horizontal, with its HEAD on the LEFT and its tail on the right, about three times as long as it is tall, seen from the side and a little from above, as if it were lying on a cutting board. Single object only, centred, filling about 85% of the canvas width, generous transparent margin. TRUE transparent alpha background. No cutting board, no plate, no knife, no ice, no background, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**18. SV-GETA** — save as `assets/items/kitchen/sushi_geta.png` · attach `assets/items/kitchen/salmon_sushi.png` and `assets/items/kitchen/kama.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left. Subject: an EMPTY wooden sushi serving board (a geta), seen from the FRONT and slightly from above, NOT isometric and NOT rotated: the long edges run perfectly horizontal, left to right. A long, low, rectangular plank of pale hinoki wood with a fine straight grain: the flat top surface is a wide strip taking the upper two-thirds of the picture, with the thick front edge of the plank below it and two short wooden feet underneath, near the left and right ends. About four times as wide as it is tall overall, with a clear flat top wide enough for three nigiri side by side. Single object only, centred, filling about 85% of the canvas width, generous transparent margin. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares), no gradient, no glow, no light streaks. No sushi, no food, no leaves, no chopsticks, no table, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering.
```


**19. GY-PAN** — save as `assets/items/kitchen/frying_pan_empty.png` · attach `assets/items/kitchen/pan.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: the SAME dark cast-iron frying pan as the attached pan.png, but completely EMPTY: no spatula, no food, nothing inside, only the dark seasoned cooking surface showing as a wide oval. Keep the same round body and rim, the same angle, and the same long dark handle pointing to the UPPER-RIGHT. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares). No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**20. GY-BEEF** — save as `assets/items/kitchen/beef_slice_raw.png` · attach `assets/items/kitchen/beef_slice.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: ONE single thin slice of raw marbled beef for gyudon, like one of the slices on the attached beef_slice.png but on its own with no plate: lying flat, wavy and slightly folded, about twice as wide as it is tall, bright raw red meat with fine white fat marbling, not cooked. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares). No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**21. GY-SAUCE** — save as `assets/items/kitchen/sauce_jug.png` · attach `assets/items/kitchen/gyudon.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: a small Japanese ceramic pouring jug (katakuchi) with one lipped spout, glazed dark indigo with a cream rim, dark brown sauce visible at the top, standing upright with its spout pointing to the LEFT. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares). No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**22. GY-SHELL** — save as `assets/items/kitchen/eggshell_halves.png` · attach `assets/items/animal/egg.png`
```text
Use case: style-matched game prop sheet. Asset: a pixel-art sheet of TWO pieces for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference image EXACTLY in style and colour: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left. Layout: exactly 2 columns x 1 row, two equal cells side by side, generous transparent gap between them, no grid lines, no numbers. Left cell: the LEFT half of a cracked brown chicken eggshell, an empty curved cup with a jagged broken edge, its open side facing RIGHT. Right cell: the RIGHT half, the same size, its open side facing LEFT. The same egg colour as the attached egg.png. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares). No yolk, no egg white, no drips, no cast shadow, no text, no letters, no watermark. Hard pixel edges, no blur. A clean usable RGBA sprite sheet, not a presentation mockup.
```

**23. GY-BOWL** — save as `assets/items/kitchen/bowl_empty.png` · attach `assets/items/kitchen/gyudon.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: the SAME blue-and-white donburi bowl as the attached gyudon.png, at the same size and angle, but EMPTY, showing the clean white glaze inside; keep the same outside pattern and the round cartouche shape on the front, with no readable text. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares). No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**24. GY-BOWL-RICE** — save as `assets/items/kitchen/bowl_rice.png` · attach `assets/items/kitchen/gyudon.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: the SAME blue-and-white donburi bowl as the attached gyudon.png, at the same size and angle, filled with a smooth mound of plain fluffy white steamed rice and no toppings, a few pixels suggesting grains; keep the same outside pattern and the round cartouche shape on the front, with no readable text. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares). No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

**25. FR-PLATE** — save as `assets/items/kitchen/plate_empty.png` · attach `assets/items/kitchen/fried_rice.png`
```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference image EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: the SAME wide, shallow beige plate-bowl as the one holding the fried rice in the attached fried_rice.png, at the same size and angle, but completely EMPTY: just the clean inside of the dish with its dark rim and the same small lettering on the front, no rice, no food, no steam. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background (a real transparent PNG, not a painted checkerboard or grey squares). No background, no table or floor, no cast shadow, no text other than the lettering already on the dish, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

---

## A. Already in the repo (reused as they are)

| Path | Used for |
| --- | --- |
| `assets/backgrounds/kitchen.jpg` | The walkable kitchen |
| `assets/items/kitchen/kama.png` | Style reference for the kama prompts (the panel draws `kama_open.png` and `kama_lid.png`) |
| `assets/items/kitchen/hangiri.png` | Hangiri tub |
| `assets/items/kitchen/ohitsu.png` | Ohitsu, closed |
| `assets/items/kitchen/pan.png` | Fried-rice pan (its spatula suits tossing) |
| `assets/items/kitchen/cutting_board.png` | Map and HUD icon only (the knife is baked in, so the slicing panel uses a board painted into its backdrop) |
| `assets/items/kitchen/beef.png` | Pantry icon (beef) |
| `assets/items/kitchen/beef_slice.png` | Plate of raw slices in the gyudon panel |
| `assets/items/kitchen/{salmon,red_tuna,white_tuna}_slices.png` | Result of slicing each fish; salmon also as the pantry fish icon |
| `assets/items/kitchen/{salmon,red_tuna,white_tuna}_sushi.png` | Finished nigiri pieces |
| `assets/items/kitchen/gyudon.png` | Finished gyudon |
| `assets/items/kitchen/fried_rice.png` | Finished fried rice |
| `assets/items/kitchen/egg.png` (the kitchen's own egg, to be added; not the farm's) | Egg (gyudon, fried rice, pantry icon) |
| `assets/items/plant/rice.png` | Rice sack (kama panel, pantry icon) |
| `assets/items/plant/{carrot,onion,corn}.png` | Fried-rice vegetables (they burst into dice) |
| `assets/characters/team/*-poses.png` | Credits portraits |
| `assets/items/settings_component.jpg` (via `game/screens/showcase.py`) | Wood-and-parchment frames for panels and the scorecard, if the slicing fits |
| `assets/fonts/Fredoka-Variable.ttf` (already in the game) | All in-game text, through `game_font()` |

---

## B. Must have (29)

### B1. Close-up backdrops (3)

All three: landscape 3:2 (e.g. 1536×1024), saved as PNG or JPG (no transparency needed). The game crops a little from the top and bottom to fit 16:9, so keep important things in the middle. Attach `assets/backgrounds/kitchen.jpg` as the style reference.

| ID | Path | Status |
| --- | --- | :-: |
| BG-RICE | `assets/backgrounds/kitchen_closeup_rice.png` | ✅ |
| BG-COUNTER | `assets/backgrounds/kitchen_closeup_counter.png` | ✅ |
| BG-STOVE | `assets/backgrounds/kitchen_closeup_stove.png` | ✅ |

**BG-RICE** — used by the Kama and Hangiri visits. Its prompt is under *Wanted first* (#1).

**BG-COUNTER** — used by the Slice and Mould steps.
```text
Use case: style-matched game background. Asset: a close-up pixel-art BACKGROUND for a cooking-minigame panel in the cosy Japanese restaurant game Shōtei Sushiya. Attached reference: kitchen.jpg — match its EXACT pixel-art style, palette, wood textures and warm lighting. Landscape 3:2 canvas; keep everything important in the middle band. View: close and slightly elevated, looking down at a sushi counter as if standing behind it as the chef. Scene: a long pale hinoki-wood counter top filling the lower three-quarters. In the centre-left lies a LARGE EMPTY light-wood cutting board, completely clear (no knife, no food). The right third of the counter is clear for a serving board. Along the far edge only: a wooden knife block (handles only), a tiny dish of pickled ginger, a rolled bamboo sushi mat. Back wall of dark wood with the bottom edge of an indigo noren curtain along the very top. Warm lantern light. No food on the board, no knife on the board, no people, no hands, no text, no letters, no UI, no watermark. Crisp pixel art, no blur.
```

**BG-STOVE** — used by the Gyudon and Fried Rice visits.
```text
Use case: style-matched game background. Asset: a close-up pixel-art BACKGROUND for a cooking-minigame panel in the cosy Japanese restaurant game Shōtei Sushiya. Attached reference: kitchen.jpg — match its EXACT pixel-art style, palette and warm lighting; the stove matches the steel range in the reference. Landscape 3:2 canvas; keep everything important in the middle band. View: close and slightly elevated, looking down at a cooking range as if standing in front of it. Scene: a dark brushed-steel stove top with ONE large gas burner and black cast-iron grate in the CENTRE (a pan will be placed on it by the game), two round knobs on the front lip. Clear steel or wooden counter space on the left and right of the burner for ingredient bowls. Behind: a backsplash of small cream ceramic tiles, a hanging rail with one ladle and one spatula only in the top corners. Warm light, faint soot near the burner. No pan, no pot, no food, no people, no hands, no text, no letters, no UI, no watermark. Crisp pixel art, no blur.
```

### B2. Characters and emotes (3)

| ID | Path | Layout | Status |
| --- | --- | --- | :-: |
| CH-MUM | `assets/characters/parents/mum_sheet.png` | 3 columns × 2 rows | ☐ |
| CH-DAD | `assets/characters/parents/dad_sheet.png` | 3 columns × 2 rows | ☐ |
| FX-EMOTES | `assets/effects/kitchen/emotes.png` | 3 columns × 2 rows | ☐ |

Columns are **idle**, **eating** and **happy**; rows are **frame A** and **frame B**. Attach `assets/characters/female_fisher_man/female_fisher_man.png` (the player sheet — style, proportions, outline) and `assets/backgrounds/kitchen.jpg` (so they fit the dining table and cushions).

**CH-MUM**
```text
Use case: style-matched character sprite sheet. Asset: a pixel-art SPRITE SHEET of one seated NPC for the cosy Japanese restaurant game Shōtei Sushiya. Reference image 1 is the player character sheet — match its EXACT pixel-art style, outline weight, head size, body proportions and palette; the player is this woman's child, so give her the same warm brown hair colour. Reference image 2 shows the restaurant's low dining table and floor cushions. Character: MUM, a kind woman in her early 50s, warm brown hair in a neat low bun, gentle smile, plum-purple yukata with a cream obi. Pose: kneeling in seiza (sitting on her heels), seen from the same elevated three-quarter angle as the player sheet, body turned to face FRONT-LEFT towards a low table in front of her (do NOT draw the table or a cushion). Layout: exactly 3 columns x 2 rows, six equally sized cells, generous transparent separation, no grid lines, no numbers. Column 1 = IDLE: row 1 hands resting on her lap; row 2 the same with shoulders slightly raised (a breathing frame). Column 2 = EATING: row 1 holding chopsticks raised to her mouth; row 2 chewing with chopsticks lowered and eyes happily closed. Column 3 = HAPPY: row 1 hands clasped together in delight with a big smile; row 2 both hands raised a little, eyes closed, beaming. Same size, same position and the same seat baseline in every cell; the body must not drift between cells. TRUE transparent alpha background. No cushion, no table, no floor, no shadow, no text, no other characters. Crisp pixel art, no blur. A clean usable RGBA sprite sheet, not a presentation mockup.
```

**CH-DAD**
```text
Use case: style-matched character sprite sheet. Asset: a pixel-art SPRITE SHEET of one seated NPC for the cosy Japanese restaurant game Shōtei Sushiya. Reference image 1 is the player character sheet — match its EXACT pixel-art style, outline weight, head size, body proportions and palette; the player is this man's child. Reference image 2 shows the restaurant's low dining table and floor cushions. Character: DAD, a cheerful man in his mid 50s, short greying dark-brown hair, round wire glasses, neat short stubble, a navy jinbei (two-piece summer kimono-style outfit). Pose: kneeling in seiza (sitting on his heels), seen from the same elevated three-quarter angle as the player sheet, body turned to face FRONT-LEFT towards a low table in front of him (do NOT draw the table or a cushion). Layout: exactly 3 columns x 2 rows, six equally sized cells, generous transparent separation, no grid lines, no numbers. Column 1 = IDLE: row 1 hands resting on his knees; row 2 the same with shoulders slightly raised (a breathing frame). Column 2 = EATING: row 1 holding a rice bowl and chopsticks raised to his mouth; row 2 chewing with eyes closed, bowl lowered. Column 3 = HAPPY: row 1 a grinning thumbs-up; row 2 one hand on his belly, laughing. Same size, same position and the same seat baseline in every cell; the body must not drift between cells. TRUE transparent alpha background. No cushion, no table, no floor, no shadow, no text, no other characters. Crisp pixel art, no blur. A clean usable RGBA sprite sheet, not a presentation mockup.
```

**FX-EMOTES** — attach `assets/items/kitchen/gyudon.png` as a style reference.
```text
Use case: style-matched game UI icons. Asset: a pixel-art EMOTE ICON SHEET for the cosy Japanese restaurant game Shōtei Sushiya, in the same crisp pixel-art style and outline weight as the attached reference. Layout: exactly 3 columns x 2 rows, six equally sized square cells, generous transparent separation, no grid lines, no numbers. Each cell is a small white rounded speech bubble with a dark outline and a short tail at the bottom-left, all bubbles the same size and position, containing: row 1 — (1) a red heart, (2) an orange exclamation mark, (3) three grey dots; row 2 — (4) a tiny steaming bowl of white rice, (5) a blue music note, (6) a light-blue sweat drop. TRUE transparent alpha background outside the bubbles. No text, no letters, no shadow. Crisp pixel art, no blur.
```

### B3. Rice tools (9)

Attach `assets/items/kitchen/kama.png`, `assets/items/kitchen/ohitsu.png` and `assets/items/kitchen/hangiri.png` as style references. Square canvas.

| ID | Path | Status |
| --- | --- | :-: |
| RT-KAMA-OPEN | `assets/items/kitchen/kama_open.png` | ✅ |
| RT-KAMA-LID | `assets/items/kitchen/kama_lid.png` | ✅ |
| RT-RICE-RAW | `assets/items/kitchen/kama_rice_raw.png` | optional |
| RT-RICE-COOKED | `assets/items/kitchen/kama_rice_cooked.png` | optional |
| RT-SHAMOJI | `assets/items/kitchen/shamoji.png` | not needed (`rice_scoop.png` doubles as the paddle) |
| RT-UCHIWA | `assets/items/kitchen/uchiwa.png` | ✅ |
| RT-VINEGAR | `assets/items/kitchen/vinegar_bottle.png` | ✅ (its glass neck has a painted checkerboard and there is a soft shadow under it; optional touch-up) |
| RT-OHITSU-OPEN | `assets/items/kitchen/ohitsu_open.png` | ✅ |
| RT-OHITSU-LID | `assets/items/kitchen/ohitsu_lid.png` | ✅ |

Every prop prompt uses the same frame; only the **Subject** line changes. Copy the block and replace `{SUBJECT}`:

```text
Use case: style-matched game prop. Asset: ONE pixel-art prop sprite for the cosy Japanese restaurant game Shōtei Sushiya. Match the attached reference images EXACTLY in style: crisp chunky pixel clusters, 1-2 px dark brown outline, warm cosy palette, soft light from the top-left, the same slightly elevated three-quarter view. Subject: {SUBJECT}. Single object only, centred, filling about 70% of a square canvas, generous transparent margin. TRUE transparent alpha background. No background, no table or floor, no cast shadow, no text, no letters, no labels, no watermark, no UI, no other objects. Hard pixel edges, no blur, no painterly rendering. A clean usable RGBA sprite, not a presentation mockup.
```

| ID | `{SUBJECT}` |
| --- | --- |
| RT-KAMA-OPEN | full prompt under *Wanted first* (#2) |
| RT-KAMA-LID | full prompt under *Wanted first* (#3) |
| RT-RICE-RAW | full prompt under *Wanted first* (#4) |
| RT-RICE-COOKED | full prompt under *Wanted first* (#5) |
| RT-SHAMOJI | a flat wooden rice paddle (shamoji) of pale bamboo wood with a rounded paddle head and a straight handle, lying diagonally with the paddle head at the upper-left |
| RT-UCHIWA | a round Japanese paper hand fan (uchiwa): cream washi paper face with a simple blue wave pattern, thin bamboo ribs visible, short bamboo handle pointing down-right |
| RT-VINEGAR | a small glass bottle of sushi vinegar: clear glass, pale amber liquid, cork stopper, a plain cream paper label with NO writing, standing upright |
| RT-OHITSU-OPEN | the SAME wooden ohitsu rice container as reference ohitsu.png but with its lid REMOVED, showing the hollow empty inside with light wooden staves and the same hoops |
| RT-OHITSU-LID | ONLY the round flat wooden lid of reference ohitsu.png, the same wood and colours, seen from the same angle, nothing else |

### B4. Fish and knife (7)

Each has a full prompt under *Wanted first* (#11–17).

| ID | Path | `{SUBJECT}` | Status |
| --- | --- | --- | :-: |
| FI-SALMON | `assets/items/kitchen/salmon_block.png` | full prompt under *Wanted first* (#11) | ✅ |
| FI-RED | `assets/items/kitchen/red_tuna_block.png` | full prompt under *Wanted first* (#12) | ✅ |
| FI-WHITE | `assets/items/kitchen/white_tuna_block.png` | full prompt under *Wanted first* (#13) | ✅ |
| FI-KNIFE | `assets/items/kitchen/knife.png` | full prompt under *Wanted first* (#14) | ✅ |
| FI-SALMON-WHOLE | `assets/items/fish/salmon.png` | full prompt under *Wanted first* (#15) | ✅ (uses the fishing scene's picture) |
| FI-RED-WHOLE | `assets/items/fish/red_tuna.png` | full prompt under *Wanted first* (#16) | ✅ (uses the fishing scene's picture) |
| FI-WHITE-WHOLE | `assets/items/fish/white_tuna.png` | full prompt under *Wanted first* (#17) | ✅ (uses the fishing scene's picture) |

### B5. Gyudon items (6)

Each has a full prompt under *Wanted first* (#19–24).

| ID | Path | `{SUBJECT}` | Status |
| --- | --- | --- | :-: |
| GY-PAN | `assets/items/kitchen/frying_pan_empty.png` | full prompt under *Wanted first* (#19) | ☐ |
| GY-BEEF | `assets/items/kitchen/beef_slice_raw.png` | full prompt under *Wanted first* (#20) | ☐ |
| GY-SAUCE | `assets/items/kitchen/sauce_jug.png` | full prompt under *Wanted first* (#21) | ☐ |
| GY-SHELL | `assets/items/kitchen/eggshell_halves.png` | full prompt under *Wanted first* (#22) | ☐ |
| GY-BOWL | `assets/items/kitchen/bowl_empty.png` | full prompt under *Wanted first* (#23) | ☐ |
| GY-BOWL-RICE | `assets/items/kitchen/bowl_rice.png` | full prompt under *Wanted first* (#24) | ☐ |
| FR-PLATE | `assets/items/kitchen/plate_empty.png` | full prompt under *Wanted first* (#25) | ☐ |

### B6. Serving (2)

Same prop prompt frame. Attach `assets/items/kitchen/salmon_sushi.png` and `assets/items/kitchen/gyudon.png`.

| ID | Path | `{SUBJECT}` | Status |
| --- | --- | --- | :-: |
| SV-GETA | `assets/items/kitchen/sushi_geta.png` | full prompt under *Wanted first* (#18) | ✅ |
| SV-TRAY | `assets/items/kitchen/tray.png` | an empty rectangular lacquered wooden serving tray (obon) in deep red-brown lacquer with a black rim, wide enough to carry three dishes, seen from the same angle | ☐ |

### B7. Kama panel controls (2)

Both prompts are under *Wanted first* (#8 and #9).

| ID | Path | Status |
| --- | --- | :-: |
| UI-KNOB | `assets/items/kitchen/ui/gas_knob.png` | not needed (the backdrop's painted knob is used) |
| UI-FINGER | `assets/items/kitchen/ui/finger_gauge.png` | ✅ |

---

## C. Nice to have (7)

Without these the game shows a black box with the name (the wok borrows the existing pan, and the stars are drawn). Same prop prompt frame unless a full prompt is given.

| ID | Path | `{SUBJECT}` or prompt | Stand-in without it | Status |
| --- | --- | --- | --- | :-: |
| N-SCOOP | `assets/items/kitchen/rice_scoop.png` | full prompt under *Wanted first* (#7) | Black box | ✅ |
| N-JUG | `assets/items/kitchen/water_jug.png` | full prompt under *Wanted first* (#6) | Black box | ✅ |
| N-WOK | `assets/items/kitchen/wok.png` | a round carbon-steel wok with one long wooden handle on the right and a dark seasoned interior | Existing `pan.png` | ☐ |
| N-STARS | `assets/items/kitchen/ui/stars.png` | full prompt under *Wanted first* (#10) | Drawn pixel stars | not needed |
| N-BADGES | `assets/items/kitchen/ui/badges.png` | see the prompt below | Black box | ☐ |
| N-STAMP | `assets/items/kitchen/ui/rank_stamp.png` | see the prompt below | Black box | ☐ |
| N-ENDING | `assets/backgrounds/feast_ending.png` | see the prompt below | Black box | ☐ |

**N-BADGES**
```text
Use case: game UI icons. Asset: a pixel-art BADGE MEDAL SHEET for the cosy Japanese restaurant game Shōtei Sushiya, crisp pixel art with a dark outline. Layout: exactly 2 columns x 2 rows, four equal square cells, generous transparent separation. Each cell is a round golden medal with a red ribbon tail, the same size and position, with a different emblem in the centre: (1) a black iron rice pot over small flames, (2) a sashimi knife, (3) an egg with a bright golden yolk, (4) a golden bowl of glowing fried rice with sparkles. TRUE transparent alpha background. No text, no letters, no numbers, no shadow, no blur.
```

**N-STAMP**
```text
Use case: game UI element. Asset: a pixel-art HANKO STAMP FRAME for the cosy Japanese restaurant game Shōtei Sushiya: a round red-ink seal impression with a thick double outer ring and slightly uneven ink texture, the centre EMPTY (the game writes the rank name inside), slightly tilted. Crisp pixel art. TRUE transparent alpha background. No text, no letters, no kanji, no shadow, no blur.
```

**N-ENDING** — attach `kitchen.jpg`, the two parent sheets and the player sheet.
```text
Use case: style-matched game illustration. Asset: a pixel-art ENDING ILLUSTRATION for the cosy Japanese restaurant game Shōtei Sushiya, matching the attached references exactly in style and character design. Landscape 16:9. Night inside the restaurant: warm paper lanterns glowing, the family kneeling around the low wooden dining table — Mum (brown hair bun, plum yukata), Dad (glasses, navy jinbei) and their child (the player character, long brown hair and brown wide-brim hat) — laughing together. On the table: a wooden board with three nigiri (salmon, red tuna, white tuna), a blue-and-white bowl of gyudon with an egg yolk, a plate of golden fried rice, cups of tea, steam rising. Cosy, warm, joyful. Leave the upper third calmer (the game scrolls credits over it). No text, no letters, no UI, no watermark. Crisp pixel art, no blur.
```

---

## D. Made by script (nothing to generate)

| What | Path | Made by | Phase |
| --- | --- | --- | :-: |
| Particle texture sheet: steam ×4, smoke ×4, spark ×3, droplet ×2, grain ×2, petal ×2, heart, glint ×2, cube, foam ×2, mote; 16×16 cells; palette sampled from `kitchen.jpg` | `assets/effects/kitchen/particles.png` + `particles.json` | `tools/make_kitchen_fx_textures.py` | 04 |
| Furniture depth pieces cut from the painting (counter, table, screen, posts, tubs, jars) so the player can walk behind them | Cut at load time, no files | `game/locations/kitchen/depth.py`, outlines in `layout.py` | 01 |
| Gas flames under the kama (and later the pans): a "Doom fire" cellular automaton, redrawn into its texture every frame | Simulated at run time, no files | `game/locations/kitchen/fire.py`, `fx/fire.py` | 06 |
| Rice ball, rice mound on the map hangiri, scrambled egg bits, egg white and yolk, diced vegetables, geta platter composite, tray composite, light pools, sunbeams | Drawn in code at run time | Kitchen `art.py` / `fx` | 06–15 |

The particle sheet is committed as a real asset. The depth pieces are re-cut from the painting every run, so they can never drift from it. For the report, both count as procedurally generated textures.

---

## E. Delivery checklist

| Group | Items | Delivered |
| --- | --- | :-: |
| Backdrops | BG-RICE, BG-COUNTER, BG-STOVE | 3 / 3 |
| Characters | CH-MUM, CH-DAD, FX-EMOTES | 0 / 3 |
| Rice tools | RT-KAMA-OPEN, RT-KAMA-LID, RT-RICE-RAW, RT-RICE-COOKED, RT-SHAMOJI, RT-UCHIWA, RT-VINEGAR, RT-OHITSU-OPEN, RT-OHITSU-LID | 6 / 6 (raw and cooked rice optional; RT-SHAMOJI not needed) |
| Kama controls | UI-KNOB, UI-FINGER | 1 / 1 (UI-KNOB not needed) |
| Fish | FI-SALMON, FI-RED, FI-WHITE, FI-KNIFE, FI-SALMON-WHOLE, FI-RED-WHOLE, FI-WHITE-WHOLE | 7 / 7 |
| Gyudon | GY-PAN, GY-BEEF, GY-SAUCE, GY-SHELL, GY-BOWL, GY-BOWL-RICE | 0 / 6 |
| Fried rice | FR-PLATE | 0 / 1 |
| Serving | SV-GETA, SV-TRAY | 1 / 2 |
| Nice to have | N-SCOOP, N-JUG, N-WOK, N-STARS, N-BADGES, N-STAMP, N-ENDING | 2 / 6 (N-STARS not needed) |

When you add a generated file, note the tool, date and prompt in the asset folder (as `assets/characters/team/README.md` does) — useful evidence for the report.
