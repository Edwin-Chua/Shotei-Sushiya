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
Since then the house, its garden and the boat shed have been traced to the
foot of their walls instead of boxed whole, and the palms added: their
trunks as rectangles, and their leaves read off the painting.
"""

import os

import numpy as np
from PIL import Image

from game.app.constants import GENERATED_DIR, PROJECT_DIR, FISHING_BACKGROUND, SCREEN_HEIGHT
from game.shared.art import border_seed, components, flood_from, grow_by, shrink_by
from game.shared.world.backdrop import Backdrop


class IslandBackdrop(Backdrop):

    PATH = FISHING_BACKGROUND
    CACHE = "fishing_island"
    SURF_CACHE = "fishing_surf"
    # The palms by the north shore hang their leaves out over the sea. Left
    # to itself the surf would foam round the leaves as if they were the
    # shore - and leave a ring of foam behind when the wind sways the crowns
    # (game/locations/fishing/wind.py) - so it fades out near leaves, as the
    # restaurant's does round its trees.
    SURF_AVOID_LEAVES = True

    # Dry land the picture shows as standing on, but which he has no
    # business walking over: the house and its fenced garden, the boat shed,
    # the crate on the jetty, the moored boat, the tide pool and the rocks
    # ringing it, the rocks standing offshore, and the palms' trunks. Canvas
    # pixels, y measured DOWNWARDS.
    #
    # The buildings are traced to the foot of their walls rather than boxed
    # whole, so the sand round them is open: up to the house's door and its
    # noticeboard, along the beach east of the garden, and over the open sand
    # between the garden and the shed. The jetty itself is open too - the
    # planks in front of the shed (y 768 to its front edge at 855) and the
    # strip down its west side by the crane (x 1392-1450) - because Captain
    # Hook stands out on it.
    OBSTACLES = (
        # The thatched house and its fenced garden.
        (1156, 0, 1440, 378),     # the house, down to the foot of its walls
        (1293, 0, 1380, 394),     # the porch over its door
        (1252, 396, 1284, 416),   # the noticeboard's post by the door
        (1128, 362, 1148, 382),   # the lamp post at its west corner
        (1412, 0, 1676, 452),     # the garden to its fence, the palm in it
        # The boat shed.
        (1518, 538, 1676, 768),   # the shed, roof to doorway
        (1590, 520, 1630, 538),   # its chimney
        (1668, 584, 1784, 768),   # the lean-to on its east side
        (1450, 560, 1520, 768),   # the crane's frame and stone foot, the barrel and rope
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
        # The coconut palms' trunks, from where each meets the sand up into
        # its leaves (PALM_GROVES), so a tree is solid from the ground to the
        # tips of its fronds and the boots go round it.
        (772, 270, 810, 381),     # the three by the north shore
        (874, 320, 913, 426),
        (918, 370, 956, 478),
        (917, 650, 961, 764),     # the three in the middle of the island
        (985, 615, 1025, 719),
        (1062, 650, 1101, 762),
    )

    # And the palms' leaves, which block the boots as the trunks do: nobody
    # walks in under a canopy, where they would be drawn over its leaves
    # rather than under them. Read off the painting inside each grove's box
    # (y DOWNWARDS, like OBSTACLES): the leaf-green there (Backdrop's
    # LEAF_GREEN_OVER), grown CANOPY_BRIDGE px so the dark outline round each
    # frond joins the fronds into one canopy, kept only in blobs too big to
    # be a tuft of beach grass. The gaps between the fronds are filled, and
    # so is the shade under each canopy, down to its trunk's rectangle.
    PALM_GROVES = (
        (700, 200, 1040, 500),    # the three by the north shore
        (840, 540, 1180, 800),    # the three in the middle of the island
    )
    CANOPY_BRIDGE = 3
    CANOPY_MIN_AREA = 6000        # px: a grove's leaves, not a tuft of grass

    GROVE_MARGIN = 8              # px round a grove searched for sand it shuts in

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.canopies = self._canopies()
        self.land &= ~self.canopies
        # Any sand the leaves now shut in is let go of as well, so nothing
        # walkable-looking is left where nobody can reach it. Only round each
        # grove, where leaves can shut anything in: whatever there still
        # reaches the edge of its box is still joined to the rest of the
        # island, and flooding the whole island again would cost seconds.
        height, width = self.land.shape
        for left, top, right, bottom in self.PALM_GROVES:
            top, left = max(top - self.GROVE_MARGIN, 0), max(left - self.GROVE_MARGIN, 0)
            bottom = min(bottom + self.GROVE_MARGIN, height)
            right = min(right + self.GROVE_MARGIN, width)
            region = self.land[top:bottom, left:right]
            self.land[top:bottom, left:right] = flood_from(region, border_seed(region.shape))

    def view_image(self):
        """The picture exactly as it is drawn on the canvas, as the shared
        Backdrop cropped and saved it while loading."""
        return Image.open(os.path.join(GENERATED_DIR, f"{self.CACHE}.png"))

    def draw(self, elapsed=0.0, painting=None):
        """The island and its surf - over `painting` instead of the picture
        itself when one is given: the fishing island's, with the palms'
        crowns and the grass patched out for the wind to sway
        (game/locations/fishing/wind.py). The front screens draw the picture
        as it is."""
        if painting is None:
            super().draw(elapsed)
            return
        picture, self.sprites = self.sprites, painting
        try:
            super().draw(elapsed)
        finally:
            self.sprites = picture

    def _canopies(self):
        """Every palm's leaves, as a mask the size of the canvas."""
        view = np.asarray(self.view_image().convert("RGB")).astype(np.int16)
        red, green, blue = view[..., 0], view[..., 1], view[..., 2]
        leaves = ((green > red + self.LEAF_GREEN_OVER)
                  & (green > blue + self.LEAF_GREEN_OVER))
        canopies = np.zeros(leaves.shape, dtype=bool)
        for left, top, right, bottom in self.PALM_GROVES:
            joined = grow_by(leaves[top:bottom, left:right], self.CANOPY_BRIDGE)
            kept = np.zeros(joined.shape, dtype=bool)
            for blob in components(joined):
                if blob.sum() >= self.CANOPY_MIN_AREA:
                    kept |= blob
            # The trunks too, so the shade between a canopy and its trunk is
            # shut in and filled rather than left as a pocket to step into.
            for x0, y0, x1, y1 in self.OBSTACLES:
                kept[max(y0 - top, 0):max(y1 - top, 0),
                     max(x0 - left, 0):max(x1 - left, 0)] = True
            outside = flood_from(~kept, border_seed(kept.shape))
            canopies[top:bottom, left:right] = shrink_by(~outside, 1)
        return canopies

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
