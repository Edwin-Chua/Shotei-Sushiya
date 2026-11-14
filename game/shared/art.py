"""Texture generation, transparency recovery and image-mask helpers."""

import os

import arcade
import numpy as np
from PIL import Image

from game.app.constants import GENERATED_DIR, TEX_SCALE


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


def components(mask):
    """Each separate blob of `mask` in turn, as a mask of its own. Used to
    tell one drawing on a sheet from the labels and rules printed round it,
    which colour alone cannot do - see the fishing island's fish sheet."""
    left = mask.copy()
    while left.any():
        rows, cols = np.nonzero(left)
        seed = np.zeros(mask.shape, dtype=bool)
        seed[rows[0], cols[0]] = True
        blob = flood_from(mask, seed)
        left &= ~blob
        yield blob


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
    sheet's dimensions back out of game/shared/player/art.py - which imports from
    here."""
    image = Image.open(path).convert("RGB").resize(native, Image.LANCZOS)
    pixels = np.asarray(image).astype(np.int16)
    neutral = (pixels.max(axis=2) - pixels.min(axis=2)) <= 14
    lighter_than_the_outlines = pixels.mean(axis=2) >= 62
    background = flood_from(neutral & lighter_than_the_outlines,
                            border_seed(neutral.shape))
    alpha = np.where(background, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([np.asarray(image), alpha]))
