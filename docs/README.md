# Shōtei Sushiya

A Python Arcade dining adventure built around the restaurant, fishing island,
farm, and kitchen. The current normal game flow reaches the restaurant;
the farm and the kitchen also have direct developer launchers.

Run from the repository root using the project Python environment:

```powershell
python main.py
python -m dev.run_farm
python -m dev.run_kitchen
```

With uv, use `uv run main.py`, `uv run python -m dev.run_farm` or
`uv run python -m dev.run_kitchen`.

- [Project structure and team ownership](docs/project_structure.md)
- [Gameplay and artwork implementation notes](docs/gameplay_mechanics.md)
- [Scene 1 requirements](docs/Scene1_Req.md)
- [Scene 4 kitchen design and build phases](docs/kitchen/README.md)

Shared features live in `game/shared/`, application screens in `game/screens/`,
and each location's implementation in `game/locations/`. Start with
`game/locations/restaurant/scene.py` to follow the opening gameplay.

Verification:

```powershell
python -m unittest discover -s tests -v
python tools/check_gameplay.py
python tools/check_about.py
python tools/check_kitchen.py
```

The graphical checks require a desktop/OpenGL context. See the architecture
guide for the before/after Scene 1 baseline workflow and current limitations.
