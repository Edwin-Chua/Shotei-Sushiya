"""
[Member 2] Scene 2 - the catching net.

The proposal's netting minigame: "Catch" in an encounter swings the net down
over the fish, and a swing can miss (game/locations/fishing/catching.py has
the rules). The art is four drawings of one swing - raised, swung down,
scooping, held - painted on a single sheet whose transparency was flattened
onto a grey checkerboard, the same way the captain's was.

Cut out here once per run. Anything wrong with the sheet - missing, not an
image, nothing on it that looks like a net - leaves no frames rather than an
error: the swing still happens and still counts, it just is not drawn.
"""

import os

import arcade
import numpy as np
from PIL import Image

from game.app.constants import GENERATED_DIR, NET_SHEET
from game.shared.art import border_seed, flood_from

SHRINK = 4          # keyed and kept at a quarter of the sheet's size
CHECK_CHROMA = 14   # the checkerboard is grey: max(r,g,b) - min(r,g,b)
CHECK_MARGIN = 10   # ...and within this of the greys measured off the edge
EDGE_ROWS = 40      # how much of the top and bottom edge to measure them on
WARM = 40           # the netting is warm-coloured: red over blue by this much
FRAME_GAP = 8       # columns of nothing between one drawing and the next
SPECK_GAP = 6       # rows of nothing between a drawing and a stray mark by it
MIN_AREA = 900      # smaller than this is a mark on the sheet, not a drawing
HEAD_SHARE = 0.45   # the net's head is the right-hand part of each drawing


class NetFrame:
    """One drawing of the swing: its texture, and the net's head in it - the
    part that comes down over the fish - as an offset from the drawing's
    middle (Arcade coordinates, y up) and a width."""

    def __init__(self, texture, head, head_width):
        self.texture = texture
        self.head = head
        self.head_width = head_width


def _keyed(sheet):
    """The sheet at 1/SHRINK size, and which of its pixels are solid.

    The background is the checkerboard's grey wherever it can be reached
    from the sheet's edge - the greys measured off that edge, since no two
    sheets in this project were flattened onto the same ones. The netting's
    holes show the checkerboard too, but are fenced in by netting, so a
    second pass also clears whatever is not netting-coloured and cannot be
    reached from the edge without crossing netting. The grey metal collar
    between the handle and the hoop is fenced in by its dark outline rather
    than by netting, so that pass leaves it alone."""
    width = sheet.width // SHRINK * SHRINK
    height = sheet.height // SHRINK * SHRINK
    pixels = np.asarray(sheet.crop((0, 0, width, height))).astype(np.int16)
    neutral = (pixels.max(axis=2) - pixels.min(axis=2)) <= CHECK_CHROMA
    value = pixels.mean(axis=2)
    edge = np.concatenate([value[:EDGE_ROWS].ravel(), value[-EDGE_ROWS:].ravel()])
    edge_grey = np.concatenate([neutral[:EDGE_ROWS].ravel(), neutral[-EDGE_ROWS:].ravel()])
    low, high = np.percentile(edge[edge_grey], [1, 99])
    checker = neutral & (value >= low - CHECK_MARGIN) & (value <= high + CHECK_MARGIN)
    warm = (pixels[..., 0] - pixels[..., 2] >= WARM) & (pixels[..., 0] >= pixels[..., 1])

    def pooled(mask, how):
        blocks = mask.reshape(height // SHRINK, SHRINK, width // SHRINK, SHRINK)
        return getattr(blocks, how)(axis=(1, 3))

    # A block is background only if all of it is, and netting if any of it
    # is - so threads a pixel or two wide come through the shrink unbroken.
    checker, warm = pooled(checker, "all"), pooled(warm, "any")
    seed = border_seed(checker.shape)
    holes = ~warm & ~flood_from(~warm, seed)
    solid = ~(flood_from(checker, seed) | holes)
    small = np.asarray(sheet.resize((width // SHRINK, height // SHRINK), Image.NEAREST))
    return small, solid


def _drawings(small, solid):
    """Each drawing on the sheet, left to right, cut to itself. A stray mark
    beside one (the sheet has a little sparkle down in a corner) is left
    off, as is anything too small to be a net."""
    drawings = []
    columns = np.nonzero(solid.any(axis=0))[0]
    for run in np.split(columns, np.nonzero(np.diff(columns) > FRAME_GAP)[0] + 1):
        band = solid[:, run[0]:run[-1] + 1]
        rows = np.nonzero(band.any(axis=1))[0]
        pieces = np.split(rows, np.nonzero(np.diff(rows) > SPECK_GAP)[0] + 1)
        rows = max(pieces, key=lambda piece: int(band[piece[0]:piece[-1] + 1].sum()))
        left, top, right, bottom = run[0], rows[0], run[-1] + 1, rows[-1] + 1
        if (right - left) * (bottom - top) < MIN_AREA:
            continue
        alpha = np.where(solid[top:bottom, left:right], 255, 0).astype(np.uint8)
        drawings.append(Image.fromarray(np.dstack([small[top:bottom, left:right], alpha])))
    return drawings


def _head(drawing):
    """Where the net's head is in a drawing, and how wide it is."""
    solid = np.asarray(drawing)[..., 3] > 0
    height, width = solid.shape
    start = int(width * (1 - HEAD_SHARE))
    rows, cols = np.nonzero(solid[:, start:])
    middle_x, middle_y = cols.mean() + start, rows.mean()
    return (middle_x - width / 2, height / 2 - middle_y), cols.max() - cols.min() + 1


_FRAMES = None


def get_net_frames():
    """The swing, as NetFrames in order. Cut out once per run; an empty list
    if the sheet cannot be used, so the swing goes undrawn rather than
    taking the encounter down with it."""
    global _FRAMES
    if _FRAMES is None:
        _FRAMES = []
        try:
            sheet = Image.open(NET_SHEET).convert("RGB")
            for number, drawing in enumerate(_drawings(*_keyed(sheet))):
                path = os.path.join(GENERATED_DIR, f"net_swing_{number}.png")
                drawing.save(path)
                _FRAMES.append(NetFrame(arcade.load_texture(path), *_head(drawing)))
        except Exception as problem:      # missing, unreadable, or not a net
            print(f"catching net art not usable ({problem}) - the net swings unseen.")
            _FRAMES = []
    return _FRAMES
