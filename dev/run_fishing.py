"""Developer launcher: boot directly into the fishing island (Scene 2).

Run from the repository root with python -m dev.run_fishing. This uses the
same GameWindow and GameState as the normal title-to-restaurant game entry
point; in the full game, the restaurant's departure sign leads here."""

import arcade

from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.fishing.scene import FishIslandScene


def main():
    window = GameWindow()
    # As if the player had sailed here: on the fishing island, with the
    # letter, map and checklist from Scene 1, so M and Tab/I work and the
    # map's pin is on Momoshima.
    state = GameState(island="fishing", has_letter=True, has_map=True, has_menu=True)
    window.show_view(FishIslandScene(state))
    arcade.run()


if __name__ == "__main__":
    main()
