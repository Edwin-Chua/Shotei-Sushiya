"""Developer launcher: boot directly into the farming island.

Run from the repository root with python -m dev.run_farm, matching the
other dev launchers (run_fishing.py, run_kitchen.py, run_travel.py). This
uses the same GameWindow and GameState as the normal title-to-restaurant
game entry point."""

import arcade

from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.farm.scene import FarmIslandScene


def main():
    window = GameWindow()
    # As if the player had sailed here: on the farm, with the letter, map and
    # checklist from Scene 1, so M and Tab/I work and the map pin is right.
    state = GameState(island="farming", has_letter=True, has_map=True, has_menu=True)
    window.show_view(FarmIslandScene(state))
    arcade.run()


if __name__ == "__main__":
    main()
