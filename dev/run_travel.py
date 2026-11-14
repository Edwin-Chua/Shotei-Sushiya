"""Developer launcher: play the sailing cutscene and arrive on an island.

    python -m dev.run_travel                   Scene 1 -> Farming Island
    python -m dev.run_travel home              Farming Island -> Scene 1
    python -m dev.run_travel farming --from home

Starts straight at the map (there is no island to fade out of first).
"""

import argparse

import arcade

from game.app.session import GameState
from game.app.travel import ISLANDS, is_open
from game.app.window import GameWindow
from game.screens.sailing import SailingScene


def main():
    parser = argparse.ArgumentParser(description="Test travel between islands.")
    parser.add_argument("destination", nargs="?", default="farming", choices=sorted(ISLANDS))
    parser.add_argument("--from", dest="origin", choices=sorted(ISLANDS),
                        help="island to sail from (default: home, or farming when sailing home)")
    args = parser.parse_args()
    origin = args.origin or ("farming" if args.destination == "home" else "home")
    if not is_open(args.destination):
        parser.error(f"{ISLANDS[args.destination].name} is not built in this checkout yet")

    window = GameWindow()
    state = GameState(island=origin, has_letter=True, has_map=True, has_menu=True)
    window.show_view(SailingScene(state, origin, args.destination))
    arcade.run()


if __name__ == "__main__":
    main()
