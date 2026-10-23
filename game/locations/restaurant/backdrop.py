"""Restaurant map configuration and cached backdrop."""

import os


from game.app.constants import PROJECT_DIR, RESTAURANT_BACKGROUND


from game.shared.world.backdrop import Backdrop


class RestaurantBackdrop(Backdrop):
    PATH = RESTAURANT_BACKGROUND
    CACHE = "restaurant_island"
    LAND_OUTLINE = os.path.join(PROJECT_DIR, "assets", "data", "scene1_outline.json")
    START = (1190, 560)  # gravel in front of the restaurant (canvas, y up)


_RESTAURANT_BACKDROP = None


def get_restaurant_backdrop():
    """Read the home island once per run. Returns None if the file is
    missing, which sends the caller back to the painted backdrop."""
    global _RESTAURANT_BACKDROP
    if _RESTAURANT_BACKDROP is None:
        if not os.path.isfile(RESTAURANT_BACKGROUND):
            print(f"{os.path.relpath(RESTAURANT_BACKGROUND, PROJECT_DIR)} not "
                  "found - using the painted backdrop.")
            return None
        _RESTAURANT_BACKDROP = RestaurantBackdrop()
    return _RESTAURANT_BACKDROP
