"""Fishing map configuration and cached backdrop.

Momoshima's painted island: where the sea is, where there is dry land to
stand on, and the foam rolling up its sand, all read out of the picture by
the shared Backdrop. Also used as the front screens' painting.

The rectangles and the start point were first measured on the fishing
prototype's 960x620 window. They are converted here onto the shared
1920x1080 canvas: the painting covers both, so each prototype x becomes
(x + 88) * 1.741 - 30 and each y becomes y * 1.742 (the prototype trimmed
88px off either side of the painting, this canvas trims 30px). Rectangles
that ran to the prototype's right or bottom edge run to the canvas's own.
"""

import os


from game.app.constants import PROJECT_DIR, FISHING_BACKGROUND


from game.shared.world.backdrop import Backdrop


class IslandBackdrop(Backdrop):

    PATH = FISHING_BACKGROUND
    CACHE = "fishing_island"
    SURF_CACHE = "fishing_surf"

    # Dry land the picture shows as standing on, but which he has no
    # business walking over: the house and its fenced garden, the boat shed,
    # the crate on the jetty, the moored boat, the tide pool and the rocks
    # ringing it, and the rocks standing offshore. Canvas pixels, y measured
    # DOWNWARDS.
    #
    # The jetty itself is open - the planks in front of the shed (y 768 to
    # its front edge at 855) and the strip down its west side from the sand
    # by the crane (x 1392-1462) - because Captain Hook stands out on it.
    OBSTACLES = (
        (1107, 0, 1729, 463),     # thatched house and its fenced garden
        (1462, 502, 1920, 768),   # boat shed, its crane and lean-to
        (1812, 785, 1872, 840),   # the crate of fish at the jetty's far end
        (1293, 857, 1920, 1080),  # the moored fishing boat
        (472, 739, 1314, 1080),   # the tide pool and the rocks around it
        (1182, 648, 1392, 822),   # the rock spur running out towards the shed
        (590, 0, 876, 206),       # rocks standing out of the water, north-west
        (1678, 0, 1920, 216),     # rocks standing out of the water, north-east
    )

    # Out on the pier between its two rails (Arcade coordinates, y up).
    START = (384, 549)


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
