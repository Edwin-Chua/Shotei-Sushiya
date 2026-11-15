"""Farm map configuration and cached backdrop."""

import os
import threading


from game.app.constants import PROJECT_DIR, FARM_BACKGROUND


from game.shared.world.backdrop import Backdrop


class FarmBackdrop(Backdrop):

    PATH = FARM_BACKGROUND
    CACHE = "farm_island"
    SURF_BANDS = 0  # FarmSurf supplies the farm's broken shoreline waves.

    # This island's shoreline is a rock face, not a beach: the water mask stops
    # at the waterline and leaves the cliff dry, so without this the player can
    # stand on the rock wall. Grown out of the sea, so only the coastal rock is
    # taken - the boulders inland, the stone paving by the mill and the grey
    # barn roof are never connected to it.
    #
    # 40 rings is a little more than the widest part of the south face. Raise it
    # if any cliff is still standable, lower it if the grass at the top of the
    # cliff starts being taken; check with F1.
    CLIFF_REACH = 200
    # This island has a sand beach between the surf and the rock wall along the
    # south and west shores, so the search has to reach across it to find the
    # foot of the cliff.
    CLIFF_SEED_GAP = 34
    # The stone stair cut through the south wall, which is the only way down to
    # the beach. Same rock as the cliff either side of it, so it has to be named
    # rather than detected.
    CLIFF_KEEP = (
        (780, 766, 848, 916),     # steps from the south lawn to the sand
    )

    # Left, top, right, bottom in canvas pixels, y measured DOWNWARDS,
    # read off a 100px reference grid laid over the painting
    # (tools/farm_grid.py writes one).
    #
    # Buildings only, and each kept tight to its own walls. A rectangle is a
    # poor fit for anything else on this map: a box around a pine standing
    # beside a path blocks the path too, and a box around the rocky shore
    # takes the whole southern lawn with it. Fences, trees, rocks and crates
    # are therefore walk-through for the moment - see the module note on
    # finishing this off with a painted mask rather than more rectangles.
    OBSTACLES = (
        (855, 40, 1180, 288),     # the farmhouse
        (398, 128, 572, 272),     # the coop
        # NOTE: no rectangle for the barn or the rice mill. One box over
        # either roof blocks it too, and the roof is painted over grass the
        # player is meant to be able to walk behind. Both are described at
        # ground level instead, in game/locations/farm/colliders.py, and the scene
        # checks both sources.
        (1462, 452, 1542, 582),   # the cow on its plinth
        (1392, 588, 1602, 742),   # the stone forge out on the dock
        (1200, 780, 1740, 980),   # the moored boat
        (1400, 40, 1800, 350),    # the waterfall and the rocks around it
        (1330, 250, 1410, 305),   # the pond's west lip, left of that box
        (1615, 295, 1800, 445),   # the stream running down to the sea
    )

    # The dirt path just south-east of the rice mill, on the crossroads that
    # every other path on the island runs into - so the flood reaches the
    # whole network from here. Checked against the mask rather than guessed:
    # an earlier start sat inside the pine rectangle above, which flooded
    # nothing at all and left the island entirely un-walkable.
    START = (975, 480)


_FARM_BACKDROP = None
# A travel cutscene may build this in the background (game.app.travel.warm_up);
# the lock makes any other caller wait for that build instead of starting a
# second one alongside it (both write the same cache images).
_FARM_LOCK = threading.Lock()


def get_farm_backdrop():
    """Read the farming island once per run. Returns None if the file is
    missing, which sends the caller back to the painted backdrop."""
    global _FARM_BACKDROP
    with _FARM_LOCK:
        if _FARM_BACKDROP is None:
            if not os.path.isfile(FARM_BACKGROUND):
                print(f"{os.path.relpath(FARM_BACKGROUND, PROJECT_DIR)} not found - "
                      "using the painted backdrop.")
                return None
            _FARM_BACKDROP = FarmBackdrop()
    return _FARM_BACKDROP
