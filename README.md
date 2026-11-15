# Shōtei Sushiya

An interactive dining adventure built with [Python Arcade](https://api.arcade.academy/)
and Pillow, for the CT029-3-2 Imaging and Special Effects group assignment (APU 2026).

Shōtei runs a little restaurant on a tranquil island. A postman arrives by boat with a
letter from her family, a map, and an ingredient checklist. She island-hops across the
fishing island and the farm, then returns to her kitchen to cook a feast.

**Current state:** the title screens and the restaurant opening (Scene 1) are playable,
and the restaurant's travel map sails to the fishing island (Scene 2), where the
fishing, the catching encounter and Captain Hook's trade on the jetty are playable; once
he has his fish, the two of them walk down to his boat and he sails the player on to the
island they pick on his chart. The
farm (Scene 3) is playable, and also through a developer launcher. The kitchen (Scene 4)
is not finished yet. See
[docs/project_structure.md](docs/project_structure.md#3-current-implementation-status).

## Requirements

- **Python 3.11, 3.12 or 3.13.** Python 3.14 is not supported (`pyproject.toml` pins
  `>=3.11, <3.14`).
- A desktop with working OpenGL, and audio output.
- Dependencies: `arcade`, `pillow`, `numpy`.

## Setup and run

Run everything from the repository root. Pick **one** of the two ways below.

### Option A: uv (uses `pyproject.toml` and `uv.lock`)

```powershell
uv sync
uv run main.py
```

`uv sync` creates `.venv` and installs the locked versions. If you have an older `.venv`
built on a different Python version, uv rebuilds it automatically.

### Option B: pip (uses `requirements.txt`)

```powershell
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

> `requirements.txt` is a full `pip freeze`. The game itself only imports `arcade`,
> `pillow` and `numpy`, so the other packages in it are not needed to play.

## Run the fishing island directly

Skip the title and the restaurant and start on the fishing island:

```powershell
python -m dev.run_fishing       # or: uv run python -m dev.run_fishing
```

## Run the farm directly

Skip the earlier scenes and start on the farm:

```powershell
python -m dev.run_farm          # or: uv run python -m dev.run_farm
```

## Controls

| Key | Action |
| --- | --- |
| `W` `A` `S` `D` | Walk |
| Hold `Shift` while walking | Run |
| `Space` | Hop |
| Hold `E` | Interact (talk, open doors, use stations) |
| `Q` | Toggle fishing rod (where enabled) |
| `X` (mash) | Punch a hooked fish to stun it before the net (fishing encounter) |
| `M` | Open the map (after the restaurant's delivery: restaurant, fishing island, farm) |
| `Tab` / `I` | Open the ingredient checklist (after the restaurant's delivery: restaurant, fishing island, farm) |
| `Esc` | Close the current popup, or open the pause menu |
| `F11` / `Alt+Enter` | Toggle fullscreen |
| `F1` | Show the terrain mask (restaurant, farm and fishing island, debugging) |
| `F4` | Collider editor (restaurant, farm and fishing island, development) |
| `F2` `F3` `F5` `F6` | Fishing island developer keys: a mythical fish nearby, colliders, effects off, object labels |

## Barn brushing

At the farm, enter the barn and hold E near the Barn Keeper. Choose
**Brush the cows**, then hold the mouse and move across each cow's coat.
After brushing both cows and the hearts and moo celebration, the Barn Keeper
thanks you. Dismiss his dialogue to collect one beef.
Esc cancels the popup without a reward.

## Tests and checks

```powershell
python -m unittest discover -s tests -v    # or: uv run python -m unittest discover -s tests -v
python tools/check_gameplay.py             # cross-screen navigation (needs a desktop/OpenGL)
python tools/check_about.py                # About screen (needs a desktop/OpenGL)
```

## Project layout

| Path | Contents |
| --- | --- |
| `main.py` | Normal game launcher |
| `game/app/` | Window, navigation, shared session (`GameState`), constants |
| `game/screens/` | Title, character select, settings, guide, About |
| `game/locations/` | One package per scene: `restaurant`, `fishing`, `farm`, `kitchen` |
| `game/shared/` | Reusable player, dialogue, pause, journal, world and widget code |
| `dev/` | Farm launcher and the collider editor |
| `tools/` | Command-line checks and asset utilities |
| `assets/` | Art, audio, fonts and saved level data |
| `docs/` | Architecture guide, gameplay notes, Scene 1 requirements |

## More documentation

- [Project structure and team ownership](docs/project_structure.md)
- [Gameplay and artwork implementation notes](docs/gameplay_mechanics.md)
- [Scene 1 requirements](docs/Scene1_Req.md)
