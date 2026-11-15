"""Fishing map configuration and cached backdrop.

Momoshima's painted island: where the sea is, where there is dry land to
stand on, and the foam rolling up its sand, all read out of the picture by
the shared Backdrop. Also used as the front screens' painting.

The rectangles and the start point were first measured on the fishing
prototype's 960x620 window and converted onto the shared 1920x1080 canvas.
The island has since been repainted (assets/backgrounds/island.jpeg, 2752x
1536, which covers the canvas with 7px trimmed off either side) with almost
everything where it was; the rectangles that moved - the crate on the
jetty and the rocks round the tide pool - were measured again on the canvas.
"""

import os


from game.app.constants import PROJECT_DIR, FISHING_BACKGROUND, SCREEN_HEIGHT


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
        (1794, 776, 1854, 832),   # the crate of fish at the jetty's far end
        (1293, 857, 1920, 1080),  # the moored fishing boat
        # The tide pool and the rocks ringing it, then the rocks along the
        # bay to its east: steps traced down the rocks' top edge, since the
        # beach runs right up to them, each running on into the sea below.
        (530, 875, 570, 1080),
        (570, 825, 610, 1080),
        (610, 795, 650, 1080),
        (650, 772, 850, 1080),    # the pool itself, under the ring's top
        (850, 818, 890, 1080),
        (890, 853, 910, 1080),
        (910, 880, 1010, 1080),
        (1010, 850, 1110, 1080),
        (1110, 828, 1150, 1080),
        (1150, 812, 1170, 1080),
        (1170, 785, 1190, 1080),
        (1182, 648, 1392, 822),   # the rock spur running out towards the shed
        (590, 0, 876, 206),       # rocks standing out of the water, north-west
        (1678, 0, 1920, 216),     # rocks standing out of the water, north-east
    )

    # Out on the pier between its two rails (Arcade coordinates, y up).
    START = (384, 549)

    # The boards, where footsteps sound of wood: the pier out to the west,
    # rails and all, as far as the crates where it meets the beach; the
    # jetty, along the front of the boat shed and up the strip down the
    # shed's west side; and the gangplank down into the moored boat and the
    # boat's deck, walked only on the way aboard with the captain
    # (game/locations/fishing/ferry.py). Measured on the canvas like
    # OBSTACLES, so y is DOWNWARDS too.
    PLANKS = (
        (115, 460, 562, 600),     # the pier
        (1392, 686, 1462, 768),   # the jetty's strip beside the shed
        (1392, 762, 1896, 857),   # the jetty in front of the shed
        (1577, 857, 1637, 917),   # the gangplank, below the jetty's edge
        (1310, 905, 1755, 1000),  # the moored boat's deck
    )

    def on_planks(self, x, y):
        """Whether (x, y) - Arcade coordinates, y up - is on the boards."""
        down = SCREEN_HEIGHT - y
        return any(left <= x < right and top <= down < bottom
                   for left, top, right, bottom in self.PLANKS)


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
