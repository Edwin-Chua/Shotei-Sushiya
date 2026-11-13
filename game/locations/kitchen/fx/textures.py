"""Particle textures, cut from assets/effects/kitchen/particles.png.

If the sheet is missing, the same drawings are made in memory from
particle_art.py. Each art pixel becomes a `pixel` x `pixel` block, so
particles match the chunky pixels of the painted kitchen.
"""

import os

import arcade
from PIL import Image

from game.app.constants import ASSETS_DIR
from game.locations.kitchen import particle_art

SHEET = os.path.join(str(ASSETS_DIR), "effects", "kitchen", "particles.png")
CELL = particle_art.CELL

_sheet = None
_textures = {}


def _cell_image(name):
    global _sheet
    if _sheet is None:
        _sheet = Image.open(SHEET).convert("RGBA") if os.path.isfile(SHEET) else False
    if _sheet:
        left, top = particle_art.cell_origin(name)
        return _sheet.crop((left, top, left + CELL, top + CELL))
    image = Image.new("RGBA", (CELL, CELL))
    image.putdata([pixel for row in particle_art.CELLS[name] for pixel in row])
    return image


def particle_texture(name, pixel=3):
    """One particle drawing, scaled up `pixel` times with hard edges."""
    key = (name, pixel)
    if key not in _textures:
        image = _cell_image(name).resize((CELL * pixel, CELL * pixel), Image.NEAREST)
        _textures[key] = arcade.Texture(image, hash=f"kitchen-particle-{name}-{pixel}")
    return _textures[key]
