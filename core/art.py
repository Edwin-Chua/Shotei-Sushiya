"""
Digital Image Processing: procedural texture building, checkerboard-alpha
recovery, and the painted backdrops' sea/land collision masks.

Shared texture generation, transparency cleanup, backdrop rendering, and
colour-derived or authored-polygon collision masks.

Every drawn asset is optional: get_island_backdrop() and
get_farm_backdrop() return None if the painting is missing, and the caller
falls back to a painted backdrop - the game never hard-fails on a missing
asset.
"""

import math
import json
import os
import random

import arcade
import numpy as np
from PIL import Image, ImageDraw

from core.constants import (
    GENERATED_DIR,
    ITEMS_DIR,
    PROJECT_DIR,
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FISHING_BACKGROUND,
    FARM_BACKGROUND,
    RESTAURANT_BACKGROUND,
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


_EGG_TEXTURE = None

# The hand-drawn egg sprite for the collection popup. A drawn asset now
# exists (assets/items/animal/egg.png); the earlier procedural placeholder
# built with build_texture() is gone, so if that file is ever removed this
# falls back to the fallback path below rather than silently drawing nothing.
EGG_SPRITE = os.path.join(str(ITEMS_DIR), "animal", "egg.png")

# Kept as the fallback: a small procedural egg icon, drawn the same way
# playground.py's stall_texture() is, for the case the art file above is
# missing (a fresh checkout without assets/, say).
EGG_GRID = [
    "..DDDD..",
    ".DWWWWD.",
    "DWWWWWWD",
    "DWWWWWWD",
    "DWWWWWWD",
    ".DWWWWD.",
    "..DDDD..",
]
EGG_PALETTE = {
    "D": (196, 154, 92, 255),    # shell outline, a warm brown
    "W": (250, 236, 208, 255),   # the shell itself
}


def egg_texture():
    """The egg icon for the collection popup: the drawn sprite if it is
    there, a small procedural placeholder if it is not - the same
    missing-asset fallback pattern every other drawn asset in this project
    uses, so a fresh checkout without art still runs."""
    global _EGG_TEXTURE
    if _EGG_TEXTURE is None:
        if os.path.isfile(EGG_SPRITE):
            _EGG_TEXTURE = arcade.load_texture(EGG_SPRITE)
        else:
            print(f"{os.path.relpath(EGG_SPRITE, PROJECT_DIR)} not found - "
                  "using a procedural placeholder icon.")
            _EGG_TEXTURE = build_texture("egg_icon", EGG_GRID, EGG_PALETTE,
                                         scale=12)
    return _EGG_TEXTURE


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


def grow_by(mask, margin):
    """The opposite of shrink_by: push every edge of a mask outwards by
    `margin` pixels, 4-connected, matching flood_from's neighbourhood.

    Used a ring at a time by Backdrop._cliff_mask() to walk outward from the
    sea into the rock face, which is why the step size is a parameter rather
    than baked in at one."""
    for _ in range(margin):
        spread = mask.copy()
        spread[1:, :] |= mask[:-1, :]
        spread[:-1, :] |= mask[1:, :]
        spread[:, 1:] |= mask[:, :-1]
        spread[:, :-1] |= mask[:, 1:]
        mask = spread
    return mask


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
# Painted top-down maps
#
# A map drawn behind a whole scene. It is not just wallpaper: the scene asks
# it where the sea is (so a cast lands in water and the fish stay in it) and
# where there is dry land (so the player walks the beach and the paths
# instead of strolling out to sea). Both answers are read straight out of
# the picture, so the shoreline the player sees IS the shoreline the game
# enforces, right down to the little lagoon on the west shore.
#
# Backdrop holds the mechanism, which is the same for any painted map:
#
#   1. cover-crop the picture onto the canvas
#   2. mark the water by colour, then keep only the water joined to the edge
#      of the map - which is what stops a landlocked pond from counting as
#      open sea
#   3. take the dry pixels, subtract the obstacles the picture cannot be
#      asked about (buildings, fences, trees), and grow the walkable area out
#      from one known-good spot
#
# A subclass supplies one picture and that picture's own obstacles. Two maps
# use it so far:
#   IslandBackdrop - Scene 2's fishing island (assets/backgrounds/island.jpeg)
#   FarmBackdrop   - Scene 3's farming island (assets/backgrounds/farm_island.png)
# ---------------------------------------------------------------------------
class Backdrop:
    """One painted map, its water/land masks, and its animated surf.

    A subclass sets PATH and CACHE, then says what the picture cannot be
    asked about directly:

      OBSTACLES  Dry land the picture shows as standing on, but which has no
                 business being walked over - buildings, moored boats, rocks.
                 Left, top, right, bottom in canvas pixels with y measured
                 DOWNWARDS, which is how they are read off the picture.
      START      One point the walkable area is grown out from, in Arcade's
                 own coordinates (y counted UP from the bottom). Anything the
                 obstacles cut off from here - a stray offshore rock, the far
                 side of the house - drops out of the map on its own, without
                 needing a rectangle of its own. None to skip the flood and
                 take every dry pixel as walkable.

    Note the two disagree on which way y runs. That is inherited from the
    prototype, where the rectangles were measured off the image in an editor
    (rows down) and the start point was read off the running game (Arcade's
    y up). It is kept rather than quietly corrected, because the fishing
    island's numbers were tuned against it."""

    PATH = None
    CACHE = "backdrop"
    SURF_CACHE = None      # defaults to f"{CACHE}_surf"
    OBSTACLES = ()
    START = None
    LAND_OUTLINE = None    # Optional JSON perimeter; interior collision stays separate.

    # What counts as water. The sea is blue-dominant; the surf breaking along
    # the shore is blue nowhere but is certainly not beach, so near-white
    # counts too.
    WATER_BLUE_OVER_RED = 45
    WATER_BLUE_MIN = 110
    WATER_WHITE_MIN = 200
    # Castable water is the sea pulled back from everything it touches, so a
    # cast lands in open water rather than in the surf at his feet or in the
    # crack between two planks of the pier.
    SEA_SHRINK = 5

    # -- the cliff face -------------------------------------------------------
    #
    # A second stage after the water mask, for maps whose shoreline is a rock
    # face rather than a beach. The water mask stops at the waterline, which
    # leaves the cliff itself dry and therefore walkable - so the player can
    # stand on a vertical rock wall.
    #
    # This grows outward FROM the detected sea into rock-coloured pixels, one
    # ring at a time, for at most CLIFF_REACH rings. Three properties fall out
    # of doing it that way, and they are what keep it from over-reaching:
    #
    #   connected   a ring can only ever reach pixels touching what it already
    #               has, and it starts at the sea - so an inland boulder, a
    #               stone path or a grey roof is never reached, however rocky
    #               it looks.
    #   bounded     it stops after CLIFF_REACH pixels, so it cannot crawl up a
    #               long rocky ridge running inland from the shore.
    #   colour-led  it only enters pixels that look like rock, so it does not
    #               eat the grass on top of the cliff.
    #
    # Off by default (CLIFF_REACH = 0), so a map that does not need it - the
    # fishing island, whose shoreline is sand - is completely unaffected.
    CLIFF_REACH = 0
    # Rock is grey: its channels sit close together. Sand and grass do not.
    CLIFF_CHROMA_MAX = 34      # max(r,g,b) - min(r,g,b)
    # ...and it is neither black nor white, which rules out outlines and foam.
    CLIFF_VALUE_MIN = 55
    CLIFF_VALUE_MAX = 200
    # Rectangles kept OUT of the cliff mask, in canvas pixels with y measured
    # DOWNWARDS like OBSTACLES.
    #
    # A stone stair cut into a cliff is the same grey rock as the cliff, so the
    # growth takes it and the way down to the beach closes. There is no colour
    # that separates a step from the wall it is cut into - the difference is
    # intent - so the few places a player is meant to cross the rock are named
    # here. Applied after the growth, so it never changes what the growth can
    # reach THROUGH, only what ends up blocked.
    CLIFF_KEEP = ()
    # When True the KEEP rectangles also stop the growth entering them, rather
    # than being cut out afterwards. For a map whose stair leads onto a path
    # of the same grey as the rock. Off by default: the farm island's tuning
    # depends on growth travelling through its stair.
    CLIFF_KEEP_SHIELDS = False
    # How far inland the search may START from, to cross a beach.
    #
    # On a map where sand lies between the water and the rock, the cliff is not
    # adjacent to the sea at all, and a growth seeded strictly at the waterline
    # stops dead in the first ring of sand. This lets the seed reach a little
    # way inland to find the foot of the cliff. Keep it near the width of the
    # beach: it only ever seeds ROCK-coloured pixels, so widening it cannot
    # take grass, but widening it far enough would let it seed a boulder
    # sitting just inland.
    CLIFF_SEED_GAP = 1

    # -- landlocked water -----------------------------------------------------
    #
    # Ponds, streams and pools the sea flood does not reach stay standable by
    # default (the farm island blocks its pond with an OBSTACLES rectangle).
    # A map crossed by a winding stream has no sensible rectangle for it, so
    # it can opt in to having every leftover water-coloured pixel blocked.
    POND_BLOCK = False
    POND_MARGIN = 2
    # Rectangles (canvas pixels, y DOWNWARDS) handed back as walkable after
    # the ponds are blocked: a bridge deck painted over the water.
    POND_KEEP = ()

    # Sea waves, half two: foam rolling up onto the sand. Three soft bands
    # of foam sitting at three depths in the shallows, brought up and down
    # a third of a cycle apart so the bright one travels shorewards. They
    # follow every inlet and every offshore rock exactly, because they are
    # cut from the same shoreline the rest of the scene is measured against.
    SURF_REACH = 15    # how far out from the sand the shallows run, in px
    SURF_BANDS = 3     # 0 for a map that wants no animated foam
    SURF_FEATHER = 6   # how far either side of its depth a band fades out
    SURF_SPEED = 1.5   # radians per second - roughly a wave every four
    SURF_LAG = math.tau / 3   # each band a third of a cycle behind the last
    SURF_ALPHA = 92    # how white the foam goes at the top of its swell

    def __init__(self, path=None, obstacles=None, start=None):
        self.path = str(path or self.PATH)
        obstacles = self.OBSTACLES if obstacles is None else obstacles
        start = self.START if start is None else start
        surf_cache = self.SURF_CACHE or f"{self.CACHE}_surf"

        view = self._cover_crop(self.path)
        page = os.path.join(GENERATED_DIR, f"{self.CACHE}.png")
        view.save(page)
        self.sprites = arcade.SpriteList()
        self.sprites.append(make_sprite(arcade.load_texture(page),
                                        SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))

        wet = self._water_mask(view)
        self.sea = shrink_by(wet, self.SEA_SHRINK)
        self._sea_rows, self._sea_cols = np.nonzero(self.sea)
        self.surf = self._surf_bands(wet, surf_cache)

        # The rock face between the waterline and the grass, grown out of the
        # sea itself. Empty unless the subclass asks for it.
        self.cliff = self._cliff_mask(view, wet)

        self.ponds = self._pond_mask(view, wet)

        if self.LAND_OUTLINE is not None:
            self.land = self._outline_mask()
        else:
            # Colour-derived collision is used by maps without an outline.
            standing = ~(wet | self.cliff | self.ponds)
            for x0, y0, x1, y1 in obstacles:
                standing[y0:y1, x0:x1] = False
            if start is None:
                self.land = standing
            else:
                seed = np.zeros(standing.shape, dtype=bool)
                seed[self._row(start[1]), self._col(start[0])] = True
                self.land = flood_from(standing, seed)
        self._warn_if_unwalkable(start)

    def _outline_mask(self):
        """Rasterize authored terrain using the backdrop's cover/crop transform."""
        with open(self.LAND_OUTLINE, encoding="utf-8") as source:
            outline = json.load(source)
        ref_width, ref_height = outline["reference_size"]
        zoom = max(SCREEN_WIDTH / ref_width, SCREEN_HEIGHT / ref_height)
        offset_x = (round(ref_width * zoom) - SCREEN_WIDTH) // 2
        offset_y = (round(ref_height * zoom) - SCREEN_HEIGHT) // 2

        def transform(points):
            return [(round(x * zoom) - offset_x, round(y * zoom) - offset_y)
                    for x, y in points]

        mask = Image.new("L", (SCREEN_WIDTH, SCREEN_HEIGHT), 0)
        painter = ImageDraw.Draw(mask)
        painter.polygon(transform(outline["points"]), fill=255)
        for region in outline.get("blocked_regions", []):
            painter.polygon(transform(region["points"]), fill=0)
        return np.asarray(mask) > 0

    def _warn_if_unwalkable(self, start):
        """Say so when the flood fill came back with next to nothing.

        A START that has drifted off dry land - because the canvas was
        resized under it, say - silently produces an empty map that a
        character can then not stand anywhere on. Worth one line of output
        rather than a puzzling scene."""
        share = self.land.mean()
        if share >= 0.02:
            return
        where = f" from START={tuple(start)}" if start else ""
        print(f"{type(self).__name__}: only {share:.2%} of the canvas is "
              f"walkable{where} - START may be off dry land, or the "
              "OBSTACLES may be cutting the map off.")

    # -- reading the picture --------------------------------------------------
    @staticmethod
    def _cover_crop(path):
        """The picture scaled to cover the canvas and cropped to it, rather
        than fitted inside it: a map wider than the canvas has open sea down
        its sides, and that is what gets trimmed."""
        image = Image.open(path).convert("RGB")
        zoom = max(SCREEN_WIDTH / image.width, SCREEN_HEIGHT / image.height)
        image = image.resize((round(image.width * zoom), round(image.height * zoom)),
                             Image.LANCZOS)
        left = (image.width - SCREEN_WIDTH) // 2
        top = (image.height - SCREEN_HEIGHT) // 2
        return image.crop((left, top, left + SCREEN_WIDTH, top + SCREEN_HEIGHT))

    @classmethod
    def _wet_pixels(cls, view):
        """Every pixel that is water-coloured, connected to the sea or not."""
        pixels = np.asarray(view).astype(np.int16)
        red, _, blue = pixels[..., 0], pixels[..., 1], pixels[..., 2]
        return ((blue > red + cls.WATER_BLUE_OVER_RED)
                & (blue > cls.WATER_BLUE_MIN)
                | (pixels.min(axis=2) > cls.WATER_WHITE_MIN))

    @classmethod
    def _water_mask(cls, view):
        """Everything wet, kept only where it joins up with the edge of the
        map - which is what stops a landlocked pond of exactly the same blue
        from counting as open sea."""
        wet = cls._wet_pixels(view)
        return flood_from(wet, border_seed(wet.shape))

    def _pond_mask(self, view, wet):
        """Landlocked water: water-coloured pixels the sea flood never
        reached - ponds, streams and the pool under a waterfall.

        Empty unless POND_BLOCK is set, so a map that handles its ponds with
        OBSTACLES rectangles (the farm island) behaves exactly as before.
        POND_KEEP carves rectangles back out, for a bridge deck or a
        stepping-stone crossing that is painted over the water."""
        if not self.POND_BLOCK:
            return np.zeros(wet.shape, dtype=bool)
        ponds = self._wet_pixels(view) & ~wet
        # A one-pixel skin round each pond, so the painted bank is not
        # standable right at the water's edge.
        ponds = grow_by(ponds, self.POND_MARGIN)
        for x0, y0, x1, y1 in self.POND_KEEP:
            ponds[y0:y1, x0:x1] = False
        return ponds

    @classmethod
    def _rock_like(cls, view):
        """Every pixel that looks like bare rock, judged on colour alone.

        Grey: its three channels sit close together, which separates rock from
        grass and from the tan of sand and dirt. Neither black nor white, which
        drops the ink outlines and the surf.

        On its own this marks every rock on the map, cliff or not - the inland
        boulders, the stone paving, a grey roof. It is only ever used as the
        territory _cliff_mask() is allowed to grow INTO, never as the answer."""
        pixels = np.asarray(view).astype(np.int16)
        chroma = pixels.max(axis=2) - pixels.min(axis=2)
        value = pixels.max(axis=2)
        return ((chroma <= cls.CLIFF_CHROMA_MAX)
                & (value >= cls.CLIFF_VALUE_MIN)
                & (value <= cls.CLIFF_VALUE_MAX))

    def _cliff_mask(self, view, wet):
        """The rock face between the waterline and the land above it.

        Grown outward from the detected sea, a ring at a time, into rock-
        coloured pixels only, for at most CLIFF_REACH rings. The water mask and
        its border flood are left exactly as they were - this runs afterwards
        and takes `wet` as its seed.

        Why a bounded ring-by-ring growth rather than one flood fill: a plain
        flood into rock-coloured pixels would follow a rocky ridge as far
        inland as the rock happens to continue. Counting rings puts a hard
        ceiling on how far from the water it can travel, which is what makes
        "the cliff at the shore" different from "all the rock on the island".

        Returns an all-False mask when CLIFF_REACH is 0, so a map with a sandy
        shoreline pays nothing and behaves exactly as it did before."""
        if not self.CLIFF_REACH:
            return np.zeros(wet.shape, dtype=bool)
        rock = self._rock_like(view) & ~wet
        if self.CLIFF_KEEP_SHIELDS:
            # Keep rectangles are taken out of the territory itself, so the
            # growth cannot pass through a stair onto the grey gravel path
            # at the top of it.
            for x0, y0, x1, y1 in self.CLIFF_KEEP:
                rock[y0:y1, x0:x1] = False
        # The foot of the cliff: rock within CLIFF_SEED_GAP of the water. The
        # gap is what lets the search step over a beach; intersecting with rock
        # is what stops the gap itself taking any sand or grass.
        reach = grow_by(wet, max(1, self.CLIFF_SEED_GAP)) & rock
        frontier = reach
        for _ in range(self.CLIFF_REACH):
            # One ring outwards from what we have, kept to rock we have not
            # taken yet. Reusing grow_by keeps the neighbourhood definition
            # the same as everywhere else in this module.
            ring = grow_by(frontier, 1) & rock & ~reach
            if not ring.any():
                break
            reach |= ring
            frontier = ring
        # The ways down. Cut out last, so a stair does not stop the growth
        # travelling along the wall it is set into - only the stair itself is
        # handed back as walkable.
        for x0, y0, x1, y1 in self.CLIFF_KEEP:
            reach[y0:y1, x0:x1] = False
        return reach

    def _surf_bands(self, wet, cache):
        """How far every pixel of the shallows sits from the sand, peeled off
        the shoreline a ring at a time, turned into one sprite per band.

        Bands cut straight out of a mask came out as hard-edged stripes lying
        on the water; measuring the depth first lets each one fade in and out
        of the sea instead. Measured a feather's width further out than the
        outermost band sits, or that band would be cut off mid-fade and leave
        a hard line ruled across the water."""
        bands = arcade.SpriteList()
        if not self.SURF_BANDS:
            return bands
        shallows = self.SURF_REACH + self.SURF_FEATHER
        depth = np.full(wet.shape, shallows * 4, dtype=np.int16)
        ring = wet
        for step in range(shallows):
            inner = shrink_by(ring, 1)
            depth[ring & ~inner] = step
            ring = inner
        for band in range(self.SURF_BANDS):
            sits_at = (band + 0.5) * self.SURF_REACH / self.SURF_BANDS
            bands.append(self._foam_sprite(depth, sits_at, f"{cache}_{band}"))
        return bands

    @classmethod
    def _foam_sprite(cls, depth, sits_at, name):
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
        path = os.path.join(GENERATED_DIR, f"{name}.png")
        Image.fromarray(foam).save(path)
        return make_sprite(arcade.load_texture(path),
                           SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

    # -- asking it questions --------------------------------------------------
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

    def is_cliff(self, x, y):
        """Whether this point is on the rock face grown out of the shoreline.
        Not needed for movement - is_land() already excludes it - but useful
        when tuning CLIFF_REACH and the colour thresholds."""
        return self._on(self.cliff, x, y)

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

    def nearest_land(self, x, y):
        """The closest spot the boots may stand on. The counterpart to
        nearest_sea, for putting a character down on a map without having to
        know its paths by heart."""
        if self.is_land(x, y):
            return x, y
        for radius in range(8, 600, 8):
            for step in range(32):
                angle = math.tau * step / 32
                land_x = x + math.cos(angle) * radius
                land_y = y + math.sin(angle) * radius
                if self.is_land(land_x, land_y):
                    return land_x, land_y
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

    def blocked_overlay(self):
        """The walkable area as a full-screen sprite: clear where the boots
        may go, red where they may not.

        For checking a map's collision against the art by eye while the game
        runs, which beats reading rectangles off an image editor and hoping.
        Built on demand, since nothing needs it unless a debug key is
        pressed."""
        blocked = ~self.land
        tint = np.zeros(blocked.shape + (4,), dtype=np.uint8)
        tint[..., 0] = 255
        tint[..., 1] = 45
        tint[..., 2] = 45
        tint[..., 3] = np.where(blocked, 105, 0).astype(np.uint8)
        path = os.path.join(GENERATED_DIR, f"{self.CACHE}_blocked.png")
        Image.fromarray(tint).save(path)
        overlay = arcade.SpriteList()
        overlay.append(make_sprite(arcade.load_texture(path),
                                   SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))
        return overlay


# ---------------------------------------------------------------------------
# Scene 2's fishing island - assets/backgrounds/island.jpeg
#
# NOTE: OBSTACLES/START below are pixel rectangles measured against the
# prototype's native 960x620 canvas. They are kept verbatim (no logic
# change) even though this project now renders at 1920x1080 - the
# obstacle/collision framing will need re-tuning for the new canvas size
# as a follow-up task once a scene actually uses collision (menu screens
# only call .draw(), which covers-and-crops to whatever SCREEN_WIDTH/
# SCREEN_HEIGHT are, so the backdrop itself still fills the window).
#
# The practical effect of that mismatch today: START=(150, 315) lands in
# open water on the larger canvas, so the flood fill returns nothing and
# is_land() is False everywhere. Harmless while only the menus use this
# backdrop, and now reported at load time by _warn_if_unwalkable().
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Scene 3's farming island - assets/backgrounds/farm_island.png
#
# Drawn at 1672x941, exactly 16:9, so the cover-crop scales it up to
# 1920x1080 and trims nothing. Unlike the fishing island's, every rectangle
# below is therefore measured against the canvas the game actually runs at.
#
# The water needs no rectangles at all. The flood fill takes the sea and the
# white surf ring, and the pond under the waterfall stays un-walkable for
# free: it is the same blue as the sea but joins up with nothing, so it fails
# the border test. What is left to describe by hand is what has been built or
# grown on the island.
# ---------------------------------------------------------------------------
class FarmBackdrop(Backdrop):

    PATH = FARM_BACKGROUND
    CACHE = "farm_island"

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
        # ground level instead, in scenes/farm_colliders.py, and the scene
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


# ---------------------------------------------------------------------------
# Scene 1's home island - assets/backgrounds/scene1.png
#
# Scene 1 uses authored polygons for terrain and saved F4 rectangles for
# props. Sea colour detection remains available for animated water effects.
# ---------------------------------------------------------------------------
class RestaurantBackdrop(Backdrop):
    PATH = RESTAURANT_BACKGROUND
    CACHE = "restaurant_island"
    LAND_OUTLINE = os.path.join(PROJECT_DIR, "assets", "data", "scene1_outline.json")
    START = (1190, 560)  # gravel in front of the restaurant (canvas, y up)


_ISLAND_BACKDROP = None
_FARM_BACKDROP = None
_RESTAURANT_BACKDROP = None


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


def get_farm_backdrop():
    """Read the farming island once per run. Returns None if the file is
    missing, which sends the caller back to the painted backdrop."""
    global _FARM_BACKDROP
    if _FARM_BACKDROP is None:
        if not os.path.isfile(FARM_BACKGROUND):
            print(f"{os.path.relpath(FARM_BACKGROUND, PROJECT_DIR)} not found - "
                  "using the painted backdrop.")
            return None
        _FARM_BACKDROP = FarmBackdrop()
    return _FARM_BACKDROP
