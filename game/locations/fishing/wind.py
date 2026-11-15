"""
[Member 2] Scene 2 - wind over Momoshima: a breeze that sways the coconut
palms' crowns and the tufts of beach grass, and every few seconds a gust
that bends them further, tears a few leaves off the palms and sends faint
streaks across the island.

The palms and the grass are painted into the island's picture, so there is
nothing loose to move. They are cut out of it here instead - each crown from
the leaf-green round the palms (the same leaves the backdrop blocks the
boots with, game/locations/fishing/backdrop.py), each tuft from the small
patches of grass-green on the sand - and the picture under them patched
from round about, so that whatever a moving piece uncovers looks like the
sand or the sea next to it.

A piece bends by being drawn in strips STRIP pixels tall, each pushed
downwind by however far the wind bends that height: a tuft of grass not at
all at its root and most at its tips, a crown a little at its lowest fronds
and most at its top. Whole pixels only, so the pixel art stays sharp.
Everything is in two SpriteLists, so the whole effect is a couple of draw
calls.
"""

import math
import random

import arcade
import numpy as np
from PIL import Image

from game.app.constants import SCREEN_HEIGHT
from game.shared.art import build_texture, flood_from, grow_by, make_sprite

STRIP = 3                  # canvas pixels a strip: how finely a piece bends
PATCH_DEPTH = 18           # px of picture filled in under a piece, from its edge in

# Where the wind blows from and how hard: east, the way the sea's swell runs
# (game/locations/fishing/waves.py). Amplitudes are how far the top of a
# piece moves, in canvas pixels: always swaying a little, and pushed further
# downwind in a gust.
SWAY_SPEED = 2.6           # radians a second, the breeze's back and forth
FLUTTER_SPEED = 5.2        # and how fast a gust shakes what it bends
CROWN_SWAY, CROWN_GUST = 3.5, 11.0
GRASS_SWAY, GRASS_GUST = 2.6, 6.5
CROWN_ROOT = 0.25          # how much a crown's lowest fronds move, of its top's
GUST_EVERY = (3.0, 6.0)    # seconds from one gust to the next
GUST_RISE, GUST_HOLD, GUST_FALL = 0.6, 1.3, 1.5

# The crowns: the palms' leaf-green inside each grove's box (y DOWNWARDS),
# the two groves the backdrop blocks the boots with plus the palm in the
# garden. Grass is anything greener than the sand by GRASS_GREEN on the beach
# in a tuft of between GRASS_AREA pixels; the garden's own plants are left
# where they grow.
GARDEN_PALM = (1540, 160, 1680, 318)
GARDEN = (1412, 0, 1676, 452)
GRASS_GREEN = (12, 40)     # green over red, and over blue
GRASS_AREA = (80, 3000)

# Leaves torn off in a gust, and the streaks of wind.
LEAVES_PER_SECOND = 7.0    # at the height of a gust
LEAF_SPEED = (100.0, 190.0)
LEAF_LIFE = (2.2, 3.4)
# A torn leaf: three by two of the painting's own chunky pixels, light and
# dark green the way the crowns are shaded.
LEAF_GRIDS = (("GG.", ".GD"), (".GG", "DG."))
LEAF_PALETTES = ({"G": (104, 166, 64, 255), "D": (46, 98, 44, 255)},
                 {"G": (136, 184, 76, 255), "D": (62, 120, 50, 255)})
LEAF_PIXEL = 3
STREAKS = 4
STREAK_SPEED = 420.0
STREAK_ALPHA = 70


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _small_blobs(mask, reach=96):
    """Each separate blob of `mask` as (top, left, its mask), each found in
    a window `reach` pixels round where it starts rather than across the
    whole canvas: the shared components() floods the whole picture once per
    blob, which over a beach of specks takes seconds. A blob too big for
    its window comes back cut off at the window's edge - it is no tuft of
    grass anyway, and the size test throws it out."""
    height, width = mask.shape
    taken = np.zeros(mask.shape, dtype=bool)
    for row, col in zip(*np.nonzero(mask)):
        if taken[row, col]:
            continue
        top, left = max(row - reach, 0), max(col - reach, 0)
        bottom, right = min(row + reach, height), min(col + reach, width)
        seed = np.zeros((bottom - top, right - left), dtype=bool)
        seed[row - top, col - left] = True
        blob = flood_from(mask[top:bottom, left:right], seed)
        taken[top:bottom, left:right] |= blob
        yield top, left, blob


class _Piece:
    """One crown or tuft: its strips, where each strip rests, and how much
    each one bends."""

    def __init__(self, sway, gust, phase):
        self.sway, self.gust, self.phase = sway, gust, phase
        self.strips = []         # (sprite, resting centre x, bend 0-1)

    def push(self, wind_time, gust):
        """Where the wind has the top of this piece right now, in pixels."""
        breeze = self.sway * math.sin(SWAY_SPEED * wind_time + self.phase)
        flutter = 0.75 + 0.25 * math.sin(FLUTTER_SPEED * wind_time + self.phase)
        return breeze + self.gust * gust * flutter


class Wind:
    """The island's wind. `painting` is the island's picture with every
    piece patched out of it, for the backdrop to draw instead of its own;
    draw() puts the pieces back, bent by the wind."""

    def __init__(self, island):
        view = np.asarray(island.view_image().convert("RGB")).astype(np.int16)
        red, green, blue = view[..., 0], view[..., 1], view[..., 2]
        trunks = np.zeros(red.shape, dtype=bool)
        for left, top, right, bottom in island.OBSTACLES:
            if any(gl <= left and right <= gr and gt <= top and bottom <= gb
                   for gl, gt, gr, gb in island.PALM_GROVES):
                trunks[top:bottom, left:right] = True

        # The crowns: leaf-green and the dark outline round it, inside the
        # leaves the backdrop found - never the sand or sea showing between
        # the fronds, nor the trunks.
        leafy = ((green > red) & (green > blue)) | (view.max(axis=2) < 80)
        crowns = island.canopies & leafy & ~trunks
        garden_palm = np.zeros(red.shape, dtype=bool)
        left, top, right, bottom = GARDEN_PALM
        garden_palm[top:bottom, left:right] = True
        garden_leaves = ((green > red + island.LEAF_GREEN_OVER)
                         & (green > blue + island.LEAF_GREEN_OVER) & garden_palm)
        crowns |= grow_by(garden_leaves, 1) & leafy & garden_palm

        # The grass: tufts of it on the beach, with their darker outline but
        # none of the sand round them.
        grassy = (green > red + GRASS_GREEN[0]) & (green > blue + GRASS_GREEN[1])
        beach = grow_by(island.land, 4) & ~island.canopies
        left, top, right, bottom = GARDEN
        beach[top:bottom, left:right] = False
        tufts = []
        for top, left, blob in _small_blobs(grow_by(grassy & beach, 1)):
            area = int(blob.sum())
            if GRASS_AREA[0] <= area <= GRASS_AREA[1]:
                bottom, right = top + blob.shape[0], left + blob.shape[1]
                tuft = np.zeros(red.shape, dtype=bool)
                tuft[top:bottom, left:right] = (grow_by(blob, 1)
                                                & (green[top:bottom, left:right]
                                                   > red[top:bottom, left:right]))
                tufts.append(tuft)

        rng = random.Random(7)     # the same island every time it loads
        self.sprites = arcade.SpriteList()
        self.pieces = []
        self._cut_from = []        # (top, bottom, left, right) of each piece, to patch
        patched = view.copy()
        groves = list(island.PALM_GROVES) + [GARDEN_PALM]
        for index, (left, top, right, bottom) in enumerate(groves):
            mask = np.zeros(red.shape, dtype=bool)
            mask[top:bottom, left:right] = crowns[top:bottom, left:right]
            self._add(view, patched, mask, "crown", index, CROWN_SWAY, CROWN_GUST,
                      0.6 * index)
        for index, mask in enumerate(tufts):
            self._add(view, patched, mask, "grass", index, GRASS_SWAY, GRASS_GUST,
                      rng.uniform(0, math.tau))

        # The picture with the pieces patched out of it: the island's own,
        # with each patch laid over it, so the full-size picture is not held
        # twice. The backdrop draws this, then its surf over it.
        self.painting = arcade.SpriteList()
        self.painting.append(make_sprite(island.sprites[0].texture,
                                         island.sprites[0].center_x,
                                         island.sprites[0].center_y))
        self._patch(view, patched)

        self.crowns = crowns
        self.leaf_spots = np.argwhere(crowns)     # rows, cols where leaves can come off
        self.leaves = arcade.SpriteList()
        self.leaf_textures = [build_texture(f"wind_leaf_{index}_{shade}", grid, palette,
                                            scale=LEAF_PIXEL)
                              for index, grid in enumerate(LEAF_GRIDS)
                              for shade, palette in enumerate(LEAF_PALETTES)]
        self.streaks = []        # [x, y, length, age]
        self.time = 0.0
        self.gust_at = 2.0       # the first gust soon after arriving
        self.gust = 0.0
        self._rng = rng

    # -- building ---------------------------------------------------------------
    def _add(self, view, patched, mask, kind, index, sway, gust, phase):
        """Cut one piece out of the picture as strips, and mark it to be
        patched over underneath."""
        rows, cols = np.nonzero(mask)
        if not len(rows):
            return
        top, bottom = rows.min(), rows.max() + 1
        left, right = cols.min(), cols.max() + 1
        piece = _Piece(sway, gust, phase)
        height = max(bottom - top, 1)
        for strip_top in range(top, bottom, STRIP):
            strip_bottom = min(strip_top + STRIP, bottom)
            alpha = mask[strip_top:strip_bottom, left:right]
            if not alpha.any():
                continue
            pixels = view[strip_top:strip_bottom, left:right].astype(np.uint8)
            image = Image.fromarray(np.dstack([pixels, np.where(alpha, 255, 0)
                                               .astype(np.uint8)]))
            texture = arcade.Texture(image, hash=f"wind-{kind}-{index}-{strip_top}")
            centre_x = left + (right - left) / 2
            centre_y = SCREEN_HEIGHT - (strip_top + (strip_bottom - strip_top) / 2)
            sprite = make_sprite(texture, centre_x, centre_y)
            self.sprites.append(sprite)
            # How far up the piece this strip is: 0 at its foot, 1 at its top.
            up = (bottom - (strip_top + strip_bottom) / 2) / height
            bend = (CROWN_ROOT + (1 - CROWN_ROOT) * up if kind == "crown"
                    else up ** 1.5)
            piece.strips.append((sprite, centre_x, bend))
        self.pieces.append(piece)
        self._cut_from.append((max(top - 2, 0), bottom + 2, max(left - 2, 0), right + 2))
        self._fill(patched, mask, self._cut_from[-1])

    @staticmethod
    def _fill(patched, mask, box):
        """Fill the picture under `mask` in from its edge, PATCH_DEPTH pixels
        deep, each pixel taking the colour of its neighbour outside: deeper
        than any piece ever moves, so nothing it uncovers is left showing."""
        top, bottom, left, right = box
        region = patched[top:bottom, left:right]
        known = ~mask[top:bottom, left:right]
        for _ in range(PATCH_DEPTH):
            reached = known.copy()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                from_known = np.roll(known, (dy, dx), axis=(0, 1))
                take = ~reached & from_known
                region[take] = np.roll(region, (dy, dx), axis=(0, 1))[take]
                reached |= take
            known = reached

    def _patch(self, view, patched):
        """A sprite over the picture for every place a piece was cut from,
        clear except where the picture was patched."""
        for index, (top, bottom, left, right) in enumerate(self._cut_from):
            changed = np.any(patched[top:bottom, left:right] != view[top:bottom, left:right],
                             axis=2)
            if not changed.any():
                continue
            alpha = np.where(changed, 255, 0).astype(np.uint8)
            image = Image.fromarray(np.dstack([patched[top:bottom, left:right]
                                               .astype(np.uint8), alpha]))
            texture = arcade.Texture(image, hash=f"wind-patch-{index}")
            self.painting.append(make_sprite(texture, left + (right - left) / 2,
                                             SCREEN_HEIGHT - (top + (bottom - top) / 2)))

    # -- the frame ----------------------------------------------------------------
    def _gust_now(self):
        """How far into a gust the wind is, 0 (none) to 1 (its height)."""
        since = self.time - self.gust_at
        if since < 0:
            return 0.0
        if since < GUST_RISE:
            return _smooth(since / GUST_RISE)
        since -= GUST_RISE
        if since < GUST_HOLD:
            return 1.0
        since -= GUST_HOLD
        return 1.0 - _smooth(since / GUST_FALL)

    def update(self, dt, moving=True):
        """Bend everything for this moment. With `moving` off (the effects
        switched off) every piece stands still where it was painted and no
        leaves or streaks fly."""
        if not moving:
            for piece in self.pieces:
                for sprite, rest_x, _bend in piece.strips:
                    sprite.center_x = rest_x
            self.leaves.clear()
            self.streaks.clear()
            return
        self.time += dt
        if self.time - self.gust_at > GUST_RISE + GUST_HOLD + GUST_FALL:
            self.gust_at = self.time + self._rng.uniform(*GUST_EVERY)
        self.gust = self._gust_now()
        for piece in self.pieces:
            push = piece.push(self.time, self.gust)
            for sprite, rest_x, bend in piece.strips:
                sprite.center_x = rest_x + round(push * bend)
        self._blow_leaves(dt)
        self._blow_streaks(dt)

    def _blow_leaves(self, dt):
        if len(self.leaf_spots) and self._rng.random() < LEAVES_PER_SECOND * self.gust * dt:
            row, col = self.leaf_spots[self._rng.randrange(len(self.leaf_spots))]
            leaf = make_sprite(self._rng.choice(self.leaf_textures), float(col),
                               float(SCREEN_HEIGHT - row))
            leaf.speed = self._rng.uniform(*LEAF_SPEED)
            leaf.life = self._rng.uniform(*LEAF_LIFE)
            leaf.age = 0.0
            leaf.flutter = self._rng.uniform(0, math.tau)
            self.leaves.append(leaf)
        for leaf in list(self.leaves):
            leaf.age += dt
            if leaf.age >= leaf.life:
                self.leaves.remove(leaf)
                continue
            # Downwind, slowly falling, fluttering - and turning as it goes.
            leaf.center_x += leaf.speed * dt
            leaf.center_y += (math.sin(leaf.flutter + leaf.age * 5.0) * 26.0 - 14.0) * dt
            leaf.angle = math.degrees(math.sin(leaf.flutter + leaf.age * 3.1)) * 2.0
            leaf.alpha = int(255 * min(1.0, (leaf.life - leaf.age) / 0.8))

    def _blow_streaks(self, dt):
        if self.gust > 0.4 and len(self.streaks) < STREAKS and self._rng.random() < 3.0 * dt:
            self.streaks.append([self._rng.uniform(-200, 1700), self._rng.uniform(200, 900),
                                 self._rng.uniform(70, 150), 0.0])
        for streak in list(self.streaks):
            streak[0] += STREAK_SPEED * dt
            streak[3] += dt
            if streak[0] > 2100 or streak[3] > 2.5:
                self.streaks.remove(streak)

    def draw(self, moving=True):
        """The pieces where the wind has them, and while it blows, the
        leaves and streaks over them."""
        self.sprites.draw(pixelated=True)
        if not moving:
            return
        for x, y, length, age in self.streaks:
            fade = min(age / 0.4, 1.0, (2.5 - age) / 0.6)
            alpha = int(STREAK_ALPHA * max(fade, 0.0) * self.gust)
            if alpha > 0:
                arcade.draw_line(x, y, x + length, y + 3, (255, 255, 255, alpha), 2)
        self.leaves.draw(pixelated=True)


_WIND = {}


def get_wind(island):
    """The island's wind, built once per run - cutting the pieces out of
    the picture is the slow part, and the island is built again on every
    arrival."""
    if id(island) not in _WIND:
        _WIND[id(island)] = Wind(island)
    return _WIND[id(island)]
