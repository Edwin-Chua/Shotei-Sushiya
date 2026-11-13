"""Furniture redrawn over the player when he walks behind it.

The pieces are cut at load time from the cover-cropped picture the backdrop
has already written (generated_assets/kitchen.png), using the outlines in
layout.py. The art and its outline therefore cannot drift apart, and there
is no export step to forget.
"""

import math
import os

import arcade
from PIL import Image, ImageDraw

from game.locations.kitchen import layout
from game.locations.kitchen.geometry import flip, flip_points, line_y_at
from game.shared.art import make_sprite


class DepthPiece:
    """One piece of furniture's own pixels, and the line it sorts against."""

    def __init__(self, name, sprites, front_line):
        self.name = name
        self.sprites = sprites                     # one-sprite SpriteList
        self.front_line = sorted(front_line)       # y UP, sorted by x
        # The front line's lowest point. A piece nearer the viewer has a
        # lower one and is drawn later, so it lands on top.
        self.front_y = min(y for _, y in self.front_line)

    def hides(self, feet_x, feet_y):
        """Whether boots at this Arcade point are behind the piece - above its
        front line at their own x - so the piece is drawn over them."""
        return feet_y > line_y_at(self.front_line, feet_x)

    def draw(self):
        self.sprites.draw()


def cut_pieces(view_path, pieces=None):
    """Cut every piece in `pieces` (default layout.DEPTH_PIECES) out of the
    picture at `view_path`.

    Returns them back to front. Returns an empty list if the picture is
    missing."""
    pieces = layout.DEPTH_PIECES if pieces is None else pieces
    if not os.path.isfile(view_path):
        return []
    view = Image.open(view_path).convert("RGBA")
    built = []
    for name, (outline, front_line) in pieces.items():
        xs = [x for x, _ in outline]
        ys = [y for _, y in outline]
        left = max(0, math.floor(min(xs)))
        top = max(0, math.floor(min(ys)))
        right = min(view.width, math.ceil(max(xs)) + 1)
        bottom = min(view.height, math.ceil(max(ys)) + 1)
        if right <= left or bottom <= top:
            continue
        crop = view.crop((left, top, right, bottom))
        mask = Image.new("L", crop.size, 0)
        ImageDraw.Draw(mask).polygon([(x - left, y - top) for x, y in outline],
                                     fill=255)
        crop.putalpha(mask)
        texture = arcade.Texture(
            crop, hash=f"kitchen-depth-{name}-{left}-{top}-{right}-{bottom}")
        sprites = arcade.SpriteList()
        # Centred on its box, so every texel lands on the canvas pixel it was
        # cut from.
        sprites.append(make_sprite(texture, (left + right) / 2,
                                   flip((top + bottom) / 2)))
        built.append(DepthPiece(name, sprites, flip_points(front_line)))
    built.sort(key=lambda piece: -piece.front_y)
    return built


_PIECES = {}


def get_depth_pieces(backdrop):
    """The kitchen's pieces, cut once per run from the backdrop's picture."""
    if backdrop is None:
        return []
    key = backdrop.view_path
    if key not in _PIECES:
        _PIECES[key] = cut_pieces(key)
    return _PIECES[key]
