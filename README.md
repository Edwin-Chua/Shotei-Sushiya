# Shōtei Sushiya

An interactive dining adventure built with [Python Arcade](https://api.arcade.academy/)
and Pillow, for the CT029-3-2 Imaging and Special Effects group assignment (APU 2026).

Shōtei runs a little restaurant on a tranquil island. A postman arrives by boat with a
letter from her family, a map, and an ingredient checklist. She island-hops across the
fishing island and the farm, then returns to her kitchen to cook a feast.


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
.venv\Scripts\activate # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

> `requirements.txt` is a full `pip freeze`. The game itself only imports `arcade`,
> `pillow` and `numpy`, so the other packages in it are not needed to play.