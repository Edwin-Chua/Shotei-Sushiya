"""Restaurant map configuration and cached backdrop."""

import os
import threading


from game.app.constants import PROJECT_DIR, RESTAURANT_BACKGROUND


from game.shared.world.backdrop import Backdrop


class RestaurantBackdrop(Backdrop):
    PATH = RESTAURANT_BACKGROUND
    CACHE = "restaurant_island"
    LAND_OUTLINE = os.path.join(PROJECT_DIR, "assets", "data", "scene1_outline.json")
    START = (1190, 560)  # gravel in front of the restaurant (canvas, y up)
    # The north shore's tree tops are painted over the sea: keep foam off them.
    SURF_AVOID_LEAVES = True
    # Stronger, quicker waves than the default (tuned in dev/scene1_lab.py).
    SURF_ALPHA = 110     # 92 x 1.2
    SURF_SPEED = 2.625   # 1.5 x 1.75


_RESTAURANT_BACKDROP = None
# A travel cutscene may build this in the background (game.app.travel.warm_up);
# the lock makes any other caller wait for that build instead of starting a
# second one alongside it (both write the same cache images).
_RESTAURANT_LOCK = threading.Lock()


def get_restaurant_backdrop():
    """Read the home island once per run. Returns None if the file is
    missing, which sends the caller back to the painted backdrop."""
    global _RESTAURANT_BACKDROP
    with _RESTAURANT_LOCK:
        if _RESTAURANT_BACKDROP is None:
            if not os.path.isfile(RESTAURANT_BACKGROUND):
                print(f"{os.path.relpath(RESTAURANT_BACKGROUND, PROJECT_DIR)} not "
                      "found - using the painted backdrop.")
                return None
            _RESTAURANT_BACKDROP = RestaurantBackdrop()
    return _RESTAURANT_BACKDROP
