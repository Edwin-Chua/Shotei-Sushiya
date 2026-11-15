"""Developer launcher: boot straight into the kitchen (Scene 4).

Run from the repository root:
    python -m dev.run_kitchen [--male] [--stage kama|hangiri|dishes|serve|feast] [--station gyudon|nigiri|...] [--no-shaders]

Uses the same GameWindow and GameState as the normal game. The state is
seeded as if the player had finished Scenes 1-3: the family documents are
in hand and the pantry holds enough for every dish.
"""

import argparse

import arcade

from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.kitchen import layout
from game.locations.kitchen.progress import Pantry
from game.locations.kitchen.scene import KitchenScene

STATION_ALIASES = {
    "kama": "kama",
    "hangiri": "hangiri",
    "counter": "counter",
    "nigiri": "counter",
    "sushi": "counter",
    "gyudon": "stove_gyudon",
    "stove_gyudon": "stove_gyudon",
    "fried_rice": "stove_fried",
    "stove_fried": "stove_fried",
}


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
    parser.add_argument("--station", choices=sorted(STATION_ALIASES),
                        help="open a station panel immediately on launch (e.g. gyudon, nigiri, fried_rice)")
    parser.add_argument("--no-shaders", action="store_true",
                        help="draw the way computers without shader support do")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    window = GameWindow()
    scene = KitchenScene(seeded_state("male" if args.male else "female"))
    if args.no_shaders:
        scene.post.available = False
    if args.stage:
        scene.skip_to_stage(args.stage)
    if args.station:
        target_station = STATION_ALIASES[args.station]
        # Automatically skip prerequisite stages if not explicitly specified
        if target_station in ("counter", "stove_gyudon", "stove_fried") and not args.stage:
            scene.skip_to_stage("dishes")
        elif target_station == "hangiri" and not args.stage:
            scene.skip_to_stage("hangiri")
        scene.character.place_feet(*layout.STAND_SPOTS[target_station])
        scene.character.update_animation(0.0)
    window.show_view(scene)
    if args.station:
        scene.open_station(STATION_ALIASES[args.station])
    arcade.run()


if __name__ == "__main__":
    main()
