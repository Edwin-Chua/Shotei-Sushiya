<img width="1280" height="720" alt="trailer_poster" src="https://github.com/user-attachments/assets/ce8c9b0d-b125-4fe9-9310-7a46d706f04b" /><div align="center">

<img src="docs/screenshots/title.jpg" alt="Shōtei Sushiya title screen" width="100%">

# 🍣 Shōtei Sushiya

**A cosy pixel-art dining adventure: sail the islands, gather every ingredient,<br>
and cook a homecoming feast for Mama and Papa.**

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![Arcade](https://img.shields.io/badge/Python%20Arcade-3.3-E8743B)
![Pillow](https://img.shields.io/badge/Pillow-11-4B8BBE)
![NumPy](https://img.shields.io/badge/NumPy-2-013243?logo=numpy&logoColor=white)

*Imaging and Special Effects · Group Assignment · APU 2026*

[Trailer](#-trailer) · [The journey](#%EF%B8%8F-the-journey) · [Special effects](#-special-effects) · [Run it](#-run-it) · [Team](#-the-team)

</div>

---

## 🎬 Trailer

<!--
  The picture below links to the video file. To make the trailer play right here
  on the page instead: edit this README on github.com, drag
  docs/screenshots/trailer.mp4 into the editor on the line below this comment,
  and GitHub turns it into a video player.
-->

<div align="center">
<a href="<img width="1280" height="720" alt="trailer_poster" src="https://github.com/user-attachments/assets/8b3ce0fc-a6b9-4b05-86cc-784349dc0d17" />">
  <img src="docs/screenshots/trailer_poster.jpg" alt="Watch the Shōtei Sushiya trailer" width="85%">
</a>
<br><sub>From the postman's letter to the feast and its score, with Scene 1's music. Click to watch (52 s).</sub>
</div>

---

## 🗺️ The journey

Shōtei runs a little sushi restaurant on a quiet island. One sunny morning a postman rows
up to her dock with a letter from home: **Mama and Papa are coming to visit.** With a map
and an ingredient checklist in hand, she sails off to gather everything for the feast.

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/screenshots/scene1_boat.jpg" alt="Scene 1: the postman sails in to Shōtei Sushiya">
<h3>🏠 1 · Shōtei Sushiya</h3>
The postman sails in under the morning sunbeams with a letter from home, a map and
an ingredient checklist.
</td>
<td width="50%" valign="top">
<img src="docs/screenshots/fishing.jpg" alt="Scene 2: Momoshima Fishing Island">
<h3>🎣 2 · Momoshima Fishing Island</h3>
Catch salmon, red tuna and white tuna, and hunt the rainbow Mythical Fish for
Captain Hook.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/screenshots/farm.jpg" alt="Scene 3: Farming Island">
<h3>🌾 3 · Farming Island</h3>
Grow carrots, onions and corn, mill the rice, collect eggs from the hens and brush the
cows for the Barn Keeper's beef.
</td>
<td width="50%" valign="top">
<img src="docs/screenshots/kitchen_gyudon.jpg" alt="Scene 4: cooking gyudon in the kitchen">
<h3>🍳 4 · The kitchen</h3>
With all ten ingredients in, the restaurant door opens. Cook nigiri, gyudon and fried
rice, serve Mama and Papa, and see your score.
</td>
</tr>
</table>

---

## ✨ Special effects

Every effect is made in code (Arcade drawing, Pillow and NumPy image processing), not
baked into the art.

| | Effects |
|:---:|---|
| 🏠 | Moving sunbeams under drifting cloud shadow · dust motes · sea foam · flickering lantern glow · animated waterfalls and mist · the postman's bow wave, wake and docking splash · footstep dust |
| 🗺️ | An iris closing on the player and opening at the destination · a boat that finds its own route through open water, with a wake, cloud shadows and seagulls |
| 🎣 | Surf and shoreline foam · fish in the shallows · bites and splashes · punches, stars and the net · the rainbow Mythical Fish |
| 🌾 | Crop growth stages · rice-mill shake and dust · sun rays, butterflies, birds and waterfalls · *"Collected!"* banners |
| 🍳 | Gas flames · rising steam · sizzling smoke · knife trails · star ratings · the feast's reactions and happiness meter |
| 💬 | Typewriter dialogue with Animalese voice blips · unfolding letter, map and checklist |

---

## 🚀 Run it

You need **Python 3.11, 3.12 or 3.13** and a desktop with OpenGL and audio. Run
everything from the repository root, using **one** of these two ways.

**Option A: uv** (uses `pyproject.toml` and `uv.lock`)

```powershell
uv sync
uv run main.py
```

**Option B: venv + pip** (uses `requirements.txt`)

```powershell
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

`requirements.txt` is a full `pip freeze`; the game itself only needs `arcade`, `pillow`
and `numpy`.

<details>
<summary>Project layout</summary>

```
main.py                  Starts the game at the title screen
game/
├── app/                 Window, session state, constants, island travel
├── screens/             Title, character select, settings, guide, about, sailing, doors
├── shared/              Player, dialogue, journal (letter / map / checklist), widgets, audio
└── locations/
    ├── restaurant/      Scene 1: Shōtei Sushiya
    ├── fishing/         Scene 2: Momoshima Fishing Island
    ├── farm/            Scene 3: Farming Island and the barn
    └── kitchen/         Scene 4: the kitchen and the feast
assets/                  Art, audio, fonts and map data
dev/                     Developer launchers and test labs
docs/                    Design notes, mechanics, screenshots and the trailer
tests/                   Unit tests
```

More in [`docs/project_structure.md`](docs/project_structure.md) and
[`docs/gameplay_mechanics.md`](docs/gameplay_mechanics.md).
</details>

The first launch is a little slower while the game builds its island masks into
`generated_assets/`.

---

## 👥 The team

| | Member | Built |
|:---:|---|---|
| 🏠 | **Edwin** | Scene 1, the title, character select, settings, guide, about and pause screens, player movement, the journal and island travel |
| 🎣 | **Hong Yi** | Scene 2: Momoshima Fishing Island and Captain Hook |
| 🌾 | **Joanne** | Scene 3: Farming Island, the barn and the Barn Keeper |
| 🍳 | **Jack** | Scene 4: the kitchen, cooking stations and the feast |

<div align="center">
<br>
<sub>Made with 🍣 and Python Arcade · Imaging and Special Effects · APU 2026</sub>
</div>
