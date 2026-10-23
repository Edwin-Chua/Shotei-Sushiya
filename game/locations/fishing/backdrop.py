"""Fishing map configuration and cached backdrop.

Currently used as the front-screen painting. The inherited prototype's
obstacles/spawn are still in its 960x620 coordinate space, so its walkable
mask is empty on the current canvas. Retune these when implementing fishing
gameplay; the source reorganization preserves the existing mask behavior.
"""

import os


from game.app.constants import PROJECT_DIR, FISHING_BACKGROUND


from game.shared.world.backdrop import Backdrop


class IslandBackdrop(Backdrop):

    PATH = FISHING_BACKGROUND
    CACHE = "fishing_island"
    SURF_CACHE = "fishing_surf"

    # Dry land the picture shows as standing on, but which he has no
    # business walking over: the house and its fenced garden, the boat shed
    # and its dock, the moored boat, the tide pool and the rocks ringing it,
    # and the rocks standing offshore.
    OBSTACLES = (
        (565, 0, 922, 266),     # thatched house and its fenced garden
        (735, 288, 960, 466),   # boat shed, its crane and the dock beneath
        (672, 452, 960, 620),   # the moored fishing boat
        (200, 424, 684, 620),   # the tide pool and the rocks around it
        (608, 372, 748, 472),   # the rock spur running out towards the shed
        (268, 0, 432, 118),     # rocks standing out of the water, north-west
        (893, 0, 960, 124),     # rocks standing out of the water, north-east
    )

    # Out on the pier between its two rails.
    START = (150, 315)


_ISLAND_BACKDROP = None


def get_island_backdrop():
    """Read the fishing island once per run. Returns None if the file is
    missing, which sends the caller back to the painted backdrop."""
    global _ISLAND_BACKDROP
    if _ISLAND_BACKDROP is None:
        if not os.path.isfile(FISHING_BACKGROUND):
            print(f"{os.path.relpath(FISHING_BACKGROUND, PROJECT_DIR)} not found - "
                  "using the painted backdrop.")
            return None
        _ISLAND_BACKDROP = IslandBackdrop()
    return _ISLAND_BACKDROP
