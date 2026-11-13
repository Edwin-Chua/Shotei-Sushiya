"""The kitchen's painted map and its walkable floor."""

import os

from game.app.constants import GENERATED_DIR, PROJECT_DIR
from game.locations.kitchen import art, layout
from game.shared.world.backdrop import Backdrop


class KitchenBackdrop(Backdrop):
    """assets/backgrounds/kitchen.jpg drawn through the shared Backdrop.

    It is cover-cropped onto the canvas. The walkable area is the floor
    outline in kitchen_outline.json minus its furniture (blocked_regions).
    The pond and the sea in the corners are outside the room, so there is no
    animated surf."""

    PATH = art.path("kitchen")
    CACHE = "kitchen"
    LAND_OUTLINE = layout.OUTLINE_JSON
    START = layout.ENTRANCE_INSIDE
    SURF_BANDS = 0

    @property
    def view_path(self):
        """The cover-cropped picture Backdrop wrote while loading.

        These are the exact pixels on screen, and depth.py cuts its
        furniture pieces from them."""
        return os.path.join(GENERATED_DIR, f"{self.CACHE}.png")


_KITCHEN_BACKDROP = None


def get_kitchen_backdrop():
    """Load the kitchen once per run.

    Returns None if the picture is missing; the scene then draws a plain
    floor."""
    global _KITCHEN_BACKDROP
    if _KITCHEN_BACKDROP is None:
        if not os.path.isfile(KitchenBackdrop.PATH):
            print(f"{os.path.relpath(KitchenBackdrop.PATH, PROJECT_DIR)} not found - "
                  "using a plain floor.")
            return None
        _KITCHEN_BACKDROP = KitchenBackdrop()
    return _KITCHEN_BACKDROP
