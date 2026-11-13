"""Scene 4 image manifest: every picture the kitchen draws, by name.

Placeholder-first (docs/kitchen/README.md, rule 4). Code asks for an image
by its logical name, never by its path. If the file is not there yet, a
labelled stand-in is drawn and one line is printed. The scene therefore runs
before the art exists, and it picks the art up as soon as the file appears.
Later phases add their entries from docs/kitchen/assets_needed.md.

Nothing here opens a file or touches OpenGL until a texture is asked for, so
importing this module is free.
"""

import os

import arcade
from PIL import Image, ImageDraw, ImageFont

from game.app.constants import BACKGROUNDS_DIR, ITEMS_DIR, PROJECT_DIR

KITCHEN_ITEMS_DIR = os.path.join(str(ITEMS_DIR), "kitchen")

# Logical name -> file.
KITCHEN_IMAGES = {
    "kitchen": os.path.join(str(BACKGROUNDS_DIR), "kitchen.jpg"),
}

# A stand-in should look like one: a loud checker, not a quiet grey box that
# could pass for art.
STAND_IN_FILL = (120, 52, 120, 210)
STAND_IN_INK = (255, 236, 196, 255)

_textures = {}
_props = {}
_reported = set()


def path(name):
    """The file a logical name points at.

    An unknown name raises KeyError: a typo should fail loudly, not quietly
    draw a stand-in."""
    return KITCHEN_IMAGES[name]


def exists(name):
    return os.path.isfile(path(name))


def _report_missing(name):
    """One line per missing file per run, not one per frame."""
    if name not in _reported:
        _reported.add(name)
        print(f"{os.path.relpath(path(name), PROJECT_DIR)} not found - "
              f"drawing a stand-in for '{name}'.")


def stand_in_image(name, size=(96, 96)):
    """A placeholder: a checker with the asset's name written on it, so a
    missing file is obvious on screen rather than invisible."""
    width, height = size
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    cell = 12
    for top in range(0, height, cell):
        for left in range(0, width, cell):
            if (top // cell + left // cell) % 2 == 0:
                draw.rectangle((left, top, left + cell - 1, top + cell - 1),
                               fill=STAND_IN_FILL)
    draw.rectangle((0, 0, width - 1, height - 1), outline=STAND_IN_INK, width=2)
    draw.text((6, max(0, height // 2 - 6)), name[:14], fill=STAND_IN_INK,
              font=ImageFont.load_default())
    return image


def texture(name):
    """The named image as a texture, loaded once. A stand-in if it is
    missing."""
    if name not in _textures:
        if exists(name):
            _textures[name] = arcade.load_texture(path(name))
        else:
            _report_missing(name)
            _textures[name] = arcade.Texture(stand_in_image(name),
                                             hash=f"kitchen-stand-in-{name}")
    return _textures[name]


def trimmed_image(name):
    """The named image as RGBA with its transparent margins cut away.

    Several sources are mostly empty canvas; beef.png, for one, is
    1536x1024."""
    image = Image.open(path(name)).convert("RGBA")
    box = image.getchannel("A").getbbox()
    return image.crop(box) if box else image


def prop_texture(name, height):
    """The named prop, trimmed and scaled with nearest-neighbour to `height`
    canvas pixels.

    Cached per (name, height). Returns a stand-in of that height if the file
    is missing."""
    height = max(1, int(height))
    key = (name, height)
    if key not in _props:
        if exists(name):
            image = trimmed_image(name)
            width = max(1, round(image.width * height / image.height))
            image = image.resize((width, height), Image.NEAREST)
        else:
            _report_missing(name)
            image = stand_in_image(name, (height, height))
        _props[key] = arcade.Texture(image, hash=f"kitchen-prop-{name}-{height}")
    return _props[key]
