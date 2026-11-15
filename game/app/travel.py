"""Travel between islands: which scene each island opens, and how to sail there.

A location starts a trip with `travel_to(scene, "farming")`. That takes a
snapshot of the island being left, plays the sailing cutscene
(game/screens/sailing.py) and then opens the destination scene, faded in by
the window. The shared GameState travels with the player and remembers the
island they are on (`state.island`).

Scene classes are looked up by name and imported only when needed, so an
island whose scene is not built in a checkout simply reports itself as
closed instead of breaking the import of this module.
"""

import importlib
import itertools
import threading
from dataclasses import dataclass

import arcade


@dataclass(frozen=True)
class Island:
    key: str            # also the island's key in documents.MAP_ISLANDS
    name: str           # shown to the player
    module: str         # where its scene class lives
    scene: str          # the scene class name
    arrival: tuple = None   # (x, y) where the player steps ashore; None = scene default
    # "module:function" that loads the island's slow, cached parts (its
    # backdrop masks). Run in the background while the boat sails.
    warm: str = None


ISLANDS = {
    "home": Island("home", "Shotei Sushiya", "game.locations.restaurant.scene",
                   "Scene1RestaurantScene", arrival=(1205, 192),
                   warm="game.locations.restaurant.backdrop:get_restaurant_backdrop"),
    "fishing": Island("fishing", "Momoshima Fishing Island", "game.locations.fishing.scene",
                      "FishIslandScene"),
    # The farm's pier is not walkable yet, so the player steps ashore at the
    # top of the dock, by its lantern post (clear of the barn door's prompt).
    "farming": Island("farming", "Farming Island", "game.locations.farm.scene",
                      "FarmIslandScene", arrival=(1330, 380),
                      warm="game.locations.farm.backdrop:get_farm_backdrop"),
}


_SNAPSHOTS = itertools.count()


def scene_class(key):
    """The island's scene class, or None if it is not built in this checkout.
    Only a genuinely missing module counts as "not built": a real error
    inside an existing scene still shows up."""
    island = ISLANDS[key]
    try:
        module = importlib.import_module(island.module)
    except ModuleNotFoundError as missing:
        if missing.name != island.module:
            raise
        return None
    return getattr(module, island.scene, None)


def is_open(key):
    return scene_class(key) is not None


def build_scene(key, state):
    """The destination scene, with the player at the island's arrival spot."""
    cls = scene_class(key)
    arrival = ISLANDS[key].arrival
    return cls(state, spawn_at=arrival) if arrival else cls(state)


_WARMING = {}


def warm_up(key):
    """Start loading the island's slow parts in the background. Returns the
    thread (or None if there is nothing to load); the scene is built once it
    finishes, so arriving does not sit on a black screen. Asking again while
    it is still loading returns the same thread rather than starting another."""
    target = ISLANDS[key].warm
    if not target or not is_open(key):
        return None
    return _warm(key, target, ISLANDS[key].name)


def _warm(name, target, label):
    """Run "module:function" once in a background thread (shared by name)."""
    running = _WARMING.get(name)
    if running is not None and running.is_alive():
        return running
    module, function = target.split(":")

    def load():
        try:
            getattr(importlib.import_module(module), function)()
        except Exception as error:      # the scene will load it itself
            print(f"background load of {label} failed ({error})")

    thread = threading.Thread(target=load, name=f"warm-{name}", daemon=True)
    thread.start()
    _WARMING[name] = thread
    return thread


# -- doors: walking into a building and back out --------------------------------
# Scene 1: where the player stands after walking back out of the restaurant
# (just below its front door), and the kitchen's slow part to pre-load.
RESTAURANT_DOOR_OUTSIDE = (1195, 585)   # just clear of the door prompt's range
KITCHEN_WARM = "game.locations.kitchen.backdrop:get_kitchen_backdrop"


def warm_kitchen():
    """Start loading the kitchen while the player stands at the door."""
    return _warm("kitchen", KITCHEN_WARM, "the kitchen")


def through_door(scene, build, loading=None):
    """Leave `scene` through a door: a circle closes on the player, `build`
    (called with the GameState) makes the next scene, and a circle opens on
    the player there. `loading` is a background load to wait for first."""
    from game.screens.doorway import DoorTransition

    scene.window.show_view(DoorTransition(scene.state, build, snapshot(scene),
                                          focus(scene), loading))


def enter_kitchen(scene):
    """Scene 1's front door -> the kitchen (Scene 4), at its entrance."""
    def build(state):
        from game.locations.kitchen.scene import KitchenScene
        return KitchenScene(state)
    through_door(scene, build, warm_kitchen())


def leave_kitchen(scene):
    """The kitchen's entrance -> back outside Scene 1's front door."""
    def build(state):
        from game.locations.restaurant.scene import Scene1RestaurantScene
        return Scene1RestaurantScene(state, spawn_at=RESTAURANT_DOOR_OUTSIDE)
    through_door(scene, build)


def enter_barn(scene):
    """The farm's barn door -> the barn interior (Scene 3's barn)."""
    def build(state):
        from game.locations.farm.barn import BarnInteriorScene
        return BarnInteriorScene(state, return_to=scene.character.feet)
    through_door(scene, build)


def leave_barn(scene):
    """The barn's own doorway -> back outside, at the farm's barn doors."""
    def build(state):
        from game.locations.farm.scene import FarmIslandScene
        return FarmIslandScene(state, spawn_at=scene.return_to)
    through_door(scene, build)


def focus(scene):
    """The player's middle on screen (canvas coordinates), for the iris."""
    character = getattr(scene, "character", None)
    if character is None:
        return None
    x, y = character.feet
    return x, y + 45


def snapshot(scene):
    """The scene as it looks right now, as a texture the cutscene fades out."""
    scene.on_draw()
    return arcade.Texture(arcade.get_image().convert("RGBA"),
                          hash=f"travel-snapshot-{next(_SNAPSHOTS)}")


def travel_to(scene, destination):
    """Leave `scene` for the island `destination` through the sailing cutscene."""
    from game.screens.sailing import SailingScene

    origin = getattr(scene.state, "island", "home")
    scene.window.show_view(SailingScene(scene.state, origin, destination, snapshot(scene),
                                        focus(scene)))
