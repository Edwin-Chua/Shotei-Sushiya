"""Developer launcher: boot directly into the farming island.

Run from the repository root with python -m dev.run_farm. The root
run_farm.py wrapper remains available. This uses the same GameWindow and
GameState as the normal title-to-restaurant game entry point."""

import arcade

from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.farm.scene import FarmIslandScene


def main():
    window = GameWindow()
    window.show_view(FarmIslandScene(GameState()))
    arcade.run()


if __name__ == "__main__":
    main()
