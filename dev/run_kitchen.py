"""Developer launcher: boot straight into the kitchen (Scene 4).

Run from the repository root:
    python -m dev.run_kitchen [--male] [--stage kama|hangiri|dishes|dusk] [--no-shaders]

Uses the same GameWindow and GameState as the normal game. The state is
seeded as if the player had finished Scenes 1-3: the family documents are
in hand and the pantry holds enough for every dish.
"""

import argparse

import arcade

from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.kitchen.progress import Pantry
from game.locations.kitchen.scene import KitchenScene


def seeded_state(character="female"):
    """A GameState as it would be on arriving home with every ingredient."""
    state = GameState(character=character)
    state.has_letter = state.has_map = state.has_menu = True
    Pantry(state).top_up()
    return state


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Boot straight into the kitchen.")
    parser.add_argument("--male", action="store_true",
                        help="play as Iketei instead of Shotei")
    parser.add_argument("--stage", choices=sorted(KitchenScene.STAGE_SHORTCUTS),
                        help="start part-way through, earlier stations done with three stars")
    parser.add_argument("--no-shaders", action="store_true",
                        help="draw without shaders (not available yet)")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.no_shaders:
        print("--no-shaders is not available yet - there are no shaders to switch off.")
    window = GameWindow()
    scene = KitchenScene(seeded_state("male" if args.male else "female"))
    if args.stage:
        scene.skip_to_stage(args.stage)
    window.show_view(scene)
    arcade.run()


if __name__ == "__main__":
    main()
