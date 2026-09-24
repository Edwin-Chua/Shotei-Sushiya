"""
Dev launcher: boot straight into Scene 3, the farming island.

TEMPORARY - a development convenience, not part of the game's architecture.
It is deliberately absent from docs/project_structure.md. main.py stays the
one real entry point, and the finished Scene 3 is reached through the normal
title -> character select -> scene chain; this file just saves clicking
through all of that on every run while the scene is being built. Delete it
when Scene 3 is wired into the full program.

    python run_farm.py

The window, the 1920x1080 canvas scaling and the F11 / Alt+Enter fullscreen
toggle all come from main.AuraTableWindow, so this launcher and the game
proper are looking at exactly the same display setup.

The scene is handed a fresh GameState, since nothing has run before it to
build one. `character` defaults to "female" (Shotei) - edit the GameState()
call below to launch as Iketei instead, or to arrive carrying something:

    GameState(character="male")
"""

import arcade

from core.state import GameState
from main import AuraTableWindow
from scenes.farm_island import FarmIslandScene


def main():
    window = AuraTableWindow()
    window.show_view(FarmIslandScene(GameState()))
    arcade.run()


if __name__ == "__main__":
    main()
