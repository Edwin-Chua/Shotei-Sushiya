"""
Digital Image Processing: procedural texture building, checkerboard-alpha
recovery, and the island backdrop's sea/land collision masks.

Moved verbatim from the scene2 prototype (run.py). Two drawn assets in
this project arrive as flat JPEGs with no real alpha channel, and this
module is what gets usable transparency and collision masks back out of
them - see IslandBackdrop below for the mask recovery mechanism.

Every drawn asset is optional: get_island_backdrop() returns None if the
painting is missing, and the caller falls back to a painted backdrop -
the game never hard-fails on a missing asset.
"""

import math
import os
import random

import arcade
import numpy as np
from PIL import Image

from core.constants import (
    GENERATED_DIR,
    PROJECT_DIR,
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FISHING_BACKGROUND,
    TEX_SCALE,
)


# ---------------------------------------------------------------------------
# Procedural texture builder - THIS is what replaces "using my provided asset"
#
# We render each sprite with Pillow, save it as a small PNG into
# generated_assets/, then load it with arcade.load_texture(). Going
# through a real file (instead of calling arcade.Texture() directly)
# keeps this compatible across different Arcade versions, since the
# Texture() constructor's exact signature has changed between releases.
# ---------------------------------------------------------------------------
def build_texture(name, grid, palette, scale=TEX_SCALE):
    height = len(grid)
    width = len(grid[0])
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            px[x, y] = (0, 0, 0, 0) if ch == "." else palette[ch]
    img = img.resize((width * scale, height * scale), Image.NEAREST)

    file_path = os.path.join(GENERATED_DIR, f"{name}.png")
    img.save(file_path)
    return arcade.load_texture(file_path)


def make_sprite(texture, x, y, scale=1.0):
    sprite = arcade.Sprite(scale=scale)
    sprite.texture = texture
    sprite.center_x = x
    sprite.center_y = y
    return sprite


# ---------------------------------------------------------------------------
# Mask helpers
#
# Both drawn assets are flat JPEGs, and both need something read back out of
# them that a JPEG cannot carry: which pixels of the sprite sheet are meant
# to be transparent, and which pixels of the island are sea. Colour alone is
# not enough for either - the whites of his eyes are the same grey-white as
# the checkerboard behind him, and the tide pool on the beach is the same
# blue as the ocean around it. What separates them is what they join up
# with, so both jobs come down to: mark the candidate pixels, then keep only
# the ones connected to somewhere known.
# ---------------------------------------------------------------------------
def flood_from(mask, seed):
    """Every True cell of `mask` that is 4-connected to a True cell of
    `seed`. Grown a pixel at a time with whole-array numpy shifts, which
    beats a per-pixel queue in Python and cannot blow the recursion limit."""
    reach = mask & seed
    while True:
        grown = reach.copy()
        grown[1:, :] |= reach[:-1, :]
        grown[:-1, :] |= reach[1:, :]
        grown[:, 1:] |= reach[:, :-1]
        grown[:, :-1] |= reach[:, 1:]
        grown &= mask
        if grown.sum() == reach.sum():
            return reach
        reach = grown


def border_seed(shape):
    """A seed made of the whole outside edge of the image."""
    seed = np.zeros(shape, dtype=bool)
    seed[0, :] = seed[-1, :] = True
    seed[:, 0] = seed[:, -1] = True
    return seed


def shrink_by(mask, margin):
    """Peel `margin` pixels off every edge of a mask. Used to keep a cast
    out of the slivers of water showing between two planks of the pier: they
    are water, but they are not somewhere to drop a hook."""
    for _ in range(margin):
        peeled = mask.copy()
        peeled[1:, :] &= mask[:-1, :]
        peeled[:-1, :] &= mask[1:, :]
        peeled[:, 1:] &= mask[:, :-1]
        peeled[:, :-1] &= mask[:, 1:]
        mask = peeled
    return mask


def _opaque_runs(alpha, row):
    """The runs of consecutive non-transparent pixels along one row, as
    (first_x, last_x) pairs."""
    runs, start = [], None
    for x in range(alpha.width):
        opaque = alpha.getpixel((x, row)) > 0
        if opaque and start is None:
            start = x
        elif not opaque and start is not None:
            runs.append((start, x - 1))
            start = None
    if start is not None:
        runs.append((start, alpha.width - 1))
    return runs


def key_checkerboard(path, native):
    """Read a sheet whose transparency was flattened onto a checkerboard,
    and give back an RGBA image with that transparency put back, resampled
    to `native`, the (width, height) the art was really drawn at.

    Both drawn sheets in this project arrived this way, on checkerboards of
    different greys, and the same three steps recover both.

    NOTE: the prototype defaulted `native` to the character sheet's own
    (400, 400). Here it is required, so this module never has to import the
    sheet's dimensions back out of core/player.py - which imports from
    here."""
    image = Image.open(path).convert("RGB").resize(native, Image.LANCZOS)
    pixels = np.asarray(image).astype(np.int16)
    neutral = (pixels.max(axis=2) - pixels.min(axis=2)) <= 14
    lighter_than_the_outlines = pixels.mean(axis=2) >= 62
    background = flood_from(neutral & lighter_than_the_outlines,
                            border_seed(neutral.shape))
    alpha = np.where(background, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([np.asarray(image), alpha]))


# ---------------------------------------------------------------------------
# The fishing scene's island - assets/backgrounds/island.jpeg
#
# A top-down map, drawn behind the whole scene. It is not just wallpaper:
# the scene asks it where the sea is (so a cast lands in water and the fish
# stay in it) and where there is dry land (so he walks the beach and the
# pier instead of strolling out to sea). Both answers are read straight out
# of the picture, so the shoreline the player sees IS the shoreline the game
# enforces, right down to the little lagoon on the west shore.
#
# NOTE: OBSTACLES/START below are pixel rectangles measured against the
# prototype's native 960x620 canvas. They are moved verbatim (no logic
# change) even though this project now renders at 1920x1080 - the
# obstacle/collision framing will need re-tuning for the new canvas size
# as a follow-up task once a scene actually uses collision (menu screens
# only call .draw(), which covers-and-crops to whatever SCREEN_WIDTH/
# SCREEN_HEIGHT are, so the backdrop itself still fills the window).
# ---------------------------------------------------------------------------
class IslandBackdrop:

    # Dry land the picture shows as standing on, but which he has no
    # business walking over: the house and its fenced garden, the boat shed
    # and its dock, the moored boat, the tide pool and the rocks ringing it,
    # and the rocks standing offshore. Left, top, right, bottom in screen
    # pixels with y measured DOWNWARDS, which is how they were read off the
    # picture - and they describe this picture only.
    OBSTACLES = (
        (565, 0, 922, 266),     # thatched house and its fenced garden
        (735, 288, 960, 466),   # boat shed, its crane and the dock beneath
        (672, 452, 960, 620),   # the moored fishing boat
        (200, 424, 684, 620),   # the tide pool and the rocks around it
        (608, 372, 748, 472),   # the rock spur running out towards the shed
        (268, 0, 432, 118),     # rocks standing out of the water, north-west
        (893, 0, 960, 124),     # rocks standing out of the water, north-east
    )

    # Out on the pier between its two rails, which is where the walkable
    # area is grown from as well - anything the obstacles cut off from here
    # (a stray rock, the far side of the house) drops out of the map on its
    # own, without needing a rectangle of its own.
    START = (150, 315)

    # Sea waves, half two: foam rolling up onto the sand. Three soft bands
    # of foam sitting at three depths in the shallows, brought up and down
    # a third of a cycle apart so the bright one travels shorewards. They
    # follow every inlet and every offshore rock exactly, because they are
    # cut from the same shoreline the rest of the scene is measured against.
    SURF_REACH = 15    # how far out from the sand the shallows run, in px
    SURF_BANDS = 3
    SURF_FEATHER = 6   # how far either side of its depth a band fades out
    SURF_SPEED = 1.5   # radians per second - roughly a wave every four
    SURF_LAG = math.tau / 3   # each band a third of a cycle behind the last
    SURF_ALPHA = 92    # how white the foam goes at the top of its swell

    def __init__(self):
        image = Image.open(FISHING_BACKGROUND).convert("RGB")
        # Cover the window rather than fit it: the map is wider than the
        # window, and the strips this trims off the sides are open sea.
        zoom = max(SCREEN_WIDTH / image.width, SCREEN_HEIGHT / image.height)
        image = image.resize((round(image.width * zoom), round(image.height * zoom)),
                             Image.LANCZOS)
        left = (image.width - SCREEN_WIDTH) // 2
        top = (image.height - SCREEN_HEIGHT) // 2
        view = image.crop((left, top, left + SCREEN_WIDTH, top + SCREEN_HEIGHT))

        path = os.path.join(GENERATED_DIR, "fishing_island.png")
        view.save(path)
        self.sprites = arcade.SpriteList()
        self.sprites.append(make_sprite(arcade.load_texture(path),
                                        SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))

        pixels = np.asarray(view).astype(np.int16)
        red, _, blue = pixels[..., 0], pixels[..., 1], pixels[..., 2]
        # Everything wet: the blue of the sea, plus the white surf breaking
        # along the shore, which is blue nowhere but is certainly not beach.
        # Then keep only what joins up with the edge of the map, which is
        # what stops the tide pool up on the beach - the same blue, but
        # landlocked - from counting as sea.
        wet = flood_from((blue > red + 45) & (blue > 110)
                         | (pixels.min(axis=2) > 200),
                         border_seed(red.shape))
        # Castable water is the sea pulled back from everything it touches,
        # so a cast lands in open water rather than in the surf at his feet
        # or in the crack between two planks of the pier.
        self.sea = shrink_by(wet, 5)
        self._sea_rows, self._sea_cols = np.nonzero(self.sea)

        # How far every pixel of the shallows sits from the sand, peeled off
        # the shoreline a ring at a time. Bands cut straight out of a mask
        # came out as hard-edged stripes lying on the water; measuring the
        # depth first lets each one fade in and out of the sea instead.
        # Measured a feather's width further out than the outermost band
        # sits, or that band would be cut off mid-fade and leave a hard line
        # ruled across the water.
        shallows = self.SURF_REACH + self.SURF_FEATHER
        depth = np.full(wet.shape, shallows * 4, dtype=np.int16)
        ring = wet
        for step in range(shallows):
            inner = shrink_by(ring, 1)
            depth[ring & ~inner] = step
            ring = inner
        self.surf = arcade.SpriteList()
        for band in range(self.SURF_BANDS):
            sits_at = (band + 0.5) * self.SURF_REACH / self.SURF_BANDS
            self.surf.append(self._foam_sprite(depth, sits_at, band))

        standing = ~wet
        for x0, y0, x1, y1 in self.OBSTACLES:
            standing[y0:y1, x0:x1] = False
        start = np.zeros(standing.shape, dtype=bool)
        start[self._row(self.START[1]), self._col(self.START[0])] = True
        self.land = flood_from(standing, start)

    @classmethod
    def _foam_sprite(cls, depth, sits_at, index):
        """One band of foam as a full-screen sprite: whitest where the water
        is `sits_at` pixels off the sand, fading away over SURF_FEATHER
        pixels either side of that and clear everywhere else.

        The whole band is drawn at once and swelled by the sprite's own
        alpha, so animating the surf costs one number a frame rather than a
        mask recomputed pixel by pixel."""
        off_centre = np.clip(np.abs(depth - sits_at) / cls.SURF_FEATHER, 0.0, 1.0)
        foam = np.zeros(depth.shape + (4,), dtype=np.uint8)
        foam[..., :3] = (243, 253, 255)
        foam[..., 3] = (127.5 * (1.0 + np.cos(off_centre * math.pi))).astype(np.uint8)
        path = os.path.join(GENERATED_DIR, f"fishing_surf_{index}.png")
        Image.fromarray(foam).save(path)
        return make_sprite(arcade.load_texture(path),
                           SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

    @staticmethod
    def _row(y):
        """Arcade counts y up from the bottom, images count rows down."""
        return min(max(int(SCREEN_HEIGHT - 1 - y), 0), SCREEN_HEIGHT - 1)

    @staticmethod
    def _col(x):
        return min(max(int(x), 0), SCREEN_WIDTH - 1)

    def _on(self, mask, x, y):
        if not (0 <= x < SCREEN_WIDTH and 0 <= y < SCREEN_HEIGHT):
            return False
        return bool(mask[self._row(y), self._col(x)])

    def is_sea(self, x, y):
        return self._on(self.sea, x, y)

    def is_land(self, x, y):
        return self._on(self.land, x, y)

    def nearest_sea(self, x, y):
        """The closest patch of open water to a point, searched outwards in
        rings. Used to keep the hook honest when he walks the line inland or
        aims at the beach."""
        for radius in range(12, 420, 8):
            for step in range(24):
                angle = math.tau * step / 24
                sea_x = x + math.cos(angle) * radius
                sea_y = y + math.sin(angle) * radius
                if self.is_sea(sea_x, sea_y):
                    return sea_x, sea_y
        return x, y

    def random_sea_point(self):
        index = random.randrange(len(self._sea_rows))
        return (float(self._sea_cols[index]),
                float(SCREEN_HEIGHT - 1 - self._sea_rows[index]))

    def draw(self, elapsed=0.0):
        self.sprites.draw()
        for index, band in enumerate(self.surf):
            # The band furthest out crests first and each one inside it
            # follows a third of a cycle later, which is what turns three
            # bands breathing on the spot into a swell running up the sand.
            swell = math.sin(elapsed * self.SURF_SPEED + index * self.SURF_LAG)
            band.alpha = int(self.SURF_ALPHA * (0.5 + 0.5 * swell))
        self.surf.draw()


_ISLAND_BACKDROP = None


def get_island_backdrop():
    """Read the island once per run. Returns None if the file is missing,
    which sends the caller back to the painted backdrop."""
    global _ISLAND_BACKDROP
    if _ISLAND_BACKDROP is None:
        if not os.path.isfile(FISHING_BACKGROUND):
            print(f"{os.path.relpath(FISHING_BACKGROUND, PROJECT_DIR)} not found - "
                  "using the painted backdrop.")
            return None
        _ISLAND_BACKDROP = IslandBackdrop()
    return _ISLAND_BACKDROP
