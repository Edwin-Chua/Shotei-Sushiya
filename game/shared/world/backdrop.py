"""Reusable backdrop rendering and terrain-mask generation."""

import math
import json
import os
import random

import arcade
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from game.app.constants import GENERATED_DIR, SCREEN_WIDTH, SCREEN_HEIGHT


from game.shared.art import make_sprite, flood_from, border_seed, grow_by, shrink_by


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
    # The foam follows every edge of the sea, so on a map whose tree tops are
    # painted out over the water it rings every tree as well. When True, the
    # foam fades out wherever leafy green is close by: a real shore is rock
    # or sand, never leaves. Off by default, so other maps are unchanged.
    SURF_AVOID_LEAVES = False
    LEAF_GREEN_OVER = 8      # green this far above both red and blue is a leaf
    LEAF_CLEARANCE = 22      # px of open water kept clear of foam round leaves
    LEAF_SOFTEN = 6          # blur on that edge, so the foam fades rather than stops

    def __init__(self, path=None, obstacles=None, start=None):
        self.path = str(path or self.PATH)
        obstacles = self.OBSTACLES if obstacles is None else obstacles
        start = self.START if start is None else start
        surf_cache = self.SURF_CACHE or f"{self.CACHE}_surf"

        view = self._cover_crop(self.path)
        page = os.path.join(GENERATED_DIR, f"{self.CACHE}.png")
        view.save(page)
        # lazy: no graphics-card work until first drawn, so a backdrop can be
        # built in the background while a travel cutscene plays.
        self.sprites = arcade.SpriteList(lazy=True)
        self.sprites.append(make_sprite(arcade.load_texture(page),
                                        SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))

        wet = self._water_mask(view)
        self.sea = shrink_by(wet, self.SEA_SHRINK)
        self._sea_rows, self._sea_cols = np.nonzero(self.sea)
        self.surf = self._surf_bands(wet, surf_cache, view)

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

    def _surf_bands(self, wet, cache, view=None):
        """How far every pixel of the shallows sits from the sand, peeled off
        the shoreline a ring at a time, turned into one sprite per band.

        Bands cut straight out of a mask came out as hard-edged stripes lying
        on the water; measuring the depth first lets each one fade in and out
        of the sea instead. Measured a feather's width further out than the
        outermost band sits, or that band would be cut off mid-fade and leave
        a hard line ruled across the water."""
        bands = arcade.SpriteList(lazy=True)
        if not self.SURF_BANDS:
            return bands
        shallows = self.SURF_REACH + self.SURF_FEATHER
        depth = np.full(wet.shape, shallows * 4, dtype=np.int16)
        ring = wet
        for step in range(shallows):
            inner = shrink_by(ring, 1)
            depth[ring & ~inner] = step
            ring = inner
        keep = None
        if self.SURF_AVOID_LEAVES and view is not None:
            keep = self._away_from_leaves(view, wet)
        for band in range(self.SURF_BANDS):
            sits_at = (band + 0.5) * self.SURF_REACH / self.SURF_BANDS
            bands.append(self._foam_sprite(depth, sits_at, f"{cache}_{band}", keep))
        return bands

    @classmethod
    def _away_from_leaves(cls, view, wet):
        """1 in open water, fading to 0 within LEAF_CLEARANCE px of leaves.

        Leaves are green clearly above both red and blue. The sea is teal
        (blue above green), rock is grey and sand is tan, so none of those
        count. Single green specks are dropped first."""
        pixels = np.asarray(view).astype(np.int16)
        red, green, blue = pixels[..., 0], pixels[..., 1], pixels[..., 2]
        leaves = ((green > red + cls.LEAF_GREEN_OVER)
                  & (green > blue + cls.LEAF_GREEN_OVER) & ~wet)
        leaves = grow_by(shrink_by(leaves, 1), 1)
        near = grow_by(leaves, cls.LEAF_CLEARANCE)
        soft = Image.fromarray((near * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(cls.LEAF_SOFTEN))
        return 1.0 - np.asarray(soft, dtype=np.float32) / 255.0

    @classmethod
    def _foam_sprite(cls, depth, sits_at, name, keep=None):
        """One band of foam as a full-screen sprite: whitest where the water
        is `sits_at` pixels off the sand, fading away over SURF_FEATHER
        pixels either side of that and clear everywhere else.

        The whole band is drawn at once and swelled by the sprite's own
        alpha, so animating the surf costs one number a frame rather than a
        mask recomputed pixel by pixel."""
        off_centre = np.clip(np.abs(depth - sits_at) / cls.SURF_FEATHER, 0.0, 1.0)
        foam = np.zeros(depth.shape + (4,), dtype=np.uint8)
        foam[..., :3] = (243, 253, 255)
        alpha = 127.5 * (1.0 + np.cos(off_centre * math.pi))
        if keep is not None:
            alpha *= keep                  # 0 where foam is not wanted
        foam[..., 3] = alpha.astype(np.uint8)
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
