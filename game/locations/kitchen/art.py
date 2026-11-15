"""Every picture the kitchen draws, by name.

Code asks for an image by its logical name, never by its path. If the file
is not there yet, a stand-in is drawn and one line is printed. The scene
therefore runs before the art exists, and it picks the art up as soon as the
file appears.

Nothing here opens a file or touches OpenGL until a texture is asked for, so
importing this module is free.
"""

import os
import random

import arcade
from PIL import Image, ImageDraw, ImageFont

from game.app.constants import ASSETS_DIR, BACKGROUNDS_DIR, CHARACTERS_DIR, ITEMS_DIR, PROJECT_DIR

KITCHEN_ITEMS_DIR = os.path.join(str(ITEMS_DIR), "kitchen")

# Logical name -> file.
KITCHEN_IMAGES = {
    "kitchen": os.path.join(str(BACKGROUNDS_DIR), "kitchen.jpg"),
    "closeup_rice": os.path.join(str(BACKGROUNDS_DIR), "kitchen_closeup_rice.png"),
    "closeup_counter": os.path.join(str(BACKGROUNDS_DIR), "kitchen_closeup_counter.png"),
    "closeup_stove": os.path.join(str(BACKGROUNDS_DIR), "kitchen_closeup_stove.png"),
    # HUD icons: finished dishes, the rice tub and the pantry ingredients.
    "dish_nigiri": os.path.join(KITCHEN_ITEMS_DIR, "salmon_sushi.png"),
    "dish_gyudon": os.path.join(KITCHEN_ITEMS_DIR, "gyudon.png"),
    "dish_fried_rice": os.path.join(KITCHEN_ITEMS_DIR, "fried_rice.png"),
    "hangiri": os.path.join(KITCHEN_ITEMS_DIR, "hangiri.png"),
    # Kama close-up. The open pot and its lid were drawn in the same frame, so
    # the lid sits on the rim when both are drawn at the same spot.
    "kama_open": os.path.join(KITCHEN_ITEMS_DIR, "kama_open.png"),
    "kama_lid": os.path.join(KITCHEN_ITEMS_DIR, "kama_lid.png"),
    "rice_sack": os.path.join(str(ITEMS_DIR), "plant", "rice.png"),
    "rice_scoop": os.path.join(KITCHEN_ITEMS_DIR, "rice_scoop.png"),
    "water_jug": os.path.join(KITCHEN_ITEMS_DIR, "water_jug.png"),
    "finger_gauge": os.path.join(KITCHEN_ITEMS_DIR, "ui", "finger_gauge.png"),
    # Hangiri close-up. The rice scoop doubles as the paddle (shamoji).
    "ohitsu_open": os.path.join(KITCHEN_ITEMS_DIR, "ohitsu_open.png"),
    "ohitsu_lid": os.path.join(KITCHEN_ITEMS_DIR, "ohitsu_lid.png"),
    "vinegar_bottle": os.path.join(KITCHEN_ITEMS_DIR, "vinegar_bottle.png"),
    "uchiwa": os.path.join(KITCHEN_ITEMS_DIR, "uchiwa.png"),
    # Counter close-up: each fish whole, the block it is cut into, the knife,
    # and the slices each block turns into.
    "salmon_whole": os.path.join(str(ITEMS_DIR), "fish", "salmon.png"),
    "red_tuna_whole": os.path.join(str(ITEMS_DIR), "fish", "red_tuna.png"),
    "white_tuna_whole": os.path.join(str(ITEMS_DIR), "fish", "white_tuna.png"),
    "salmon_block": os.path.join(KITCHEN_ITEMS_DIR, "salmon_block.png"),
    "red_tuna_block": os.path.join(KITCHEN_ITEMS_DIR, "red_tuna_block.png"),
    "white_tuna_block": os.path.join(KITCHEN_ITEMS_DIR, "white_tuna_block.png"),
    "knife": os.path.join(KITCHEN_ITEMS_DIR, "knife.png"),
    "salmon_slices": os.path.join(KITCHEN_ITEMS_DIR, "salmon_slices.png"),
    "red_tuna_slices": os.path.join(KITCHEN_ITEMS_DIR, "red_tuna_slices.png"),
    "white_tuna_slices": os.path.join(KITCHEN_ITEMS_DIR, "white_tuna_slices.png"),
    # The nigiri each fish becomes, and the geta board they are served on.
    "salmon_sushi": os.path.join(KITCHEN_ITEMS_DIR, "salmon_sushi.png"),
    "red_tuna_sushi": os.path.join(KITCHEN_ITEMS_DIR, "red_tuna_sushi.png"),
    "white_tuna_sushi": os.path.join(KITCHEN_ITEMS_DIR, "white_tuna_sushi.png"),
    "sushi_geta": os.path.join(KITCHEN_ITEMS_DIR, "sushi_geta.png"),
    # Stove close-up (gyudon): the pan, one raw slice of beef and the plate
    # of them, the sauce jug, the cracked shell (a 2 x 1 sheet), and the bowl
    # empty and with rice.
    "frying_pan_empty": os.path.join(KITCHEN_ITEMS_DIR, "frying_pan_empty.png"),
    "beef_slice_raw": os.path.join(KITCHEN_ITEMS_DIR, "beef_slice_raw.png"),
    "beef_plate": os.path.join(KITCHEN_ITEMS_DIR, "beef_slice.png"),
    "sauce_jug": os.path.join(KITCHEN_ITEMS_DIR, "sauce_jug.png"),
    "eggshell_halves": os.path.join(KITCHEN_ITEMS_DIR, "eggshell_halves.png"),
    "bowl_empty": os.path.join(KITCHEN_ITEMS_DIR, "bowl_empty.png"),
    "bowl_rice": os.path.join(KITCHEN_ITEMS_DIR, "bowl_rice.png"),
    # Fried-rice stove: the pan (its spatula suits tossing) and the farm's
    # vegetables.
    "pan": os.path.join(KITCHEN_ITEMS_DIR, "pan.png"),
    "plate_empty": os.path.join(KITCHEN_ITEMS_DIR, "plate_empty.png"),
    "carrot": os.path.join(str(ITEMS_DIR), "plant", "carrot.png"),
    "onion": os.path.join(str(ITEMS_DIR), "plant", "onion.png"),
    "corn": os.path.join(str(ITEMS_DIR), "plant", "corn.png"),
    "icon_rice": os.path.join(str(ITEMS_DIR), "plant", "rice.png"),
    "icon_fish": os.path.join(KITCHEN_ITEMS_DIR, "salmon_slices.png"),
    "icon_beef": os.path.join(KITCHEN_ITEMS_DIR, "beef.png"),
    # The kitchen's own egg, not the farm's: assets/items/kitchen/egg.png.
    "icon_egg": os.path.join(KITCHEN_ITEMS_DIR, "egg.png"),
    "icon_veg": os.path.join(str(ITEMS_DIR), "plant", "carrot.png"),
    # The parents at the table (3 x 2 sheets: idle, eat, happy by frames A
    # and B) and their emotes (3 x 2: heart, exclaim, dots, hungry, note,
    # sweat).
    "mum_sheet": os.path.join(str(CHARACTERS_DIR), "parents", "mum_sheet.png"),
    "dad_sheet": os.path.join(str(CHARACTERS_DIR), "parents", "dad_sheet.png"),
    "emotes": os.path.join(str(ASSETS_DIR), "effects", "kitchen", "emotes.png"),
    # Serving and the scorecard: the tray the feast is carried on, the rank
    # stamp, and the four badges (a 2 x 2 sheet in scoring.BADGES order).
    "tray": os.path.join(KITCHEN_ITEMS_DIR, "tray.png"),
    "rank_stamp": os.path.join(KITCHEN_ITEMS_DIR, "ui", "rank_stamp.png"),
    "badges": os.path.join(KITCHEN_ITEMS_DIR, "ui", "badges.png"),
}

# A missing picture is a plain black box with its name on it until the real
# one is delivered: nobody mistakes it for art.
STAND_IN_FILL = (0, 0, 0, 255)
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
    """A placeholder: a black box with the asset's name written on it, so a
    missing file is obvious on screen rather than invisible."""
    width, height = (max(1, round(side)) for side in size)
    image = Image.new("RGBA", (width, height), STAND_IN_FILL)
    draw = ImageDraw.Draw(image)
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


_backdrops = {}


def panel_backdrop(name, width, height):
    """A station's close-up backdrop for a panel of `width` x `height`.

    The real picture is cover-cropped to that shape. While the picture is
    missing, a stand-in wooden worktop is drawn at quarter size in chunky
    pixels. Either way, draw it stretched over the panel with pixelated=True."""
    width, height = max(1, int(width)), max(1, int(height))
    key = (name, width, height)
    if key not in _backdrops:
        if exists(name):
            image = _cover_crop(Image.open(path(name)).convert("RGBA"), width / height)
        else:
            _report_missing(name)
            image = _worktop_image(name, max(1, width // 4), max(1, height // 4))
        _backdrops[key] = arcade.Texture(image, hash=f"kitchen-backdrop-{name}-{width}x{height}")
    return _backdrops[key]


def _cover_crop(image, aspect):
    """The largest centred piece of `image` with this width/height ratio."""
    if image.width / image.height > aspect:
        width = round(image.height * aspect)
        left = (image.width - width) // 2
        return image.crop((left, 0, left + width, image.height))
    height = round(image.width / aspect)
    top = (image.height - height) // 2
    return image.crop((0, top, image.width, top + height))


def _worktop_image(name, width, height):
    """A stand-in close-up: a shoji back wall over a planked worktop.

    It is seeded by name, so each station's stand-in looks the same every
    run."""
    rng = random.Random(name)
    image = Image.new("RGBA", (width, height))
    pixels = image.load()
    wall = int(height * 0.32)
    tones = [(150, 101, 62), (139, 92, 56), (160, 109, 68)]
    for y in range(height):
        for x in range(width):
            if y < wall:
                beam = x % 46 < 3 or y < 2 or y >= wall - 2
                lattice = x % 12 == 0 or y % 9 == 0
                if beam:
                    colour = (84, 54, 36)
                elif lattice:
                    colour = (206, 188, 152)
                else:
                    colour = (236, 222, 188)
            else:
                row = y - wall
                if row % 8 == 0:
                    colour = (96, 62, 38)        # seam between planks
                else:
                    tone = tones[(row // 8) % len(tones)]
                    roll = rng.random()
                    shade = -12 if roll < 0.08 else (9 if roll > 0.95 else 0)
                    colour = tuple(max(0, min(255, c + shade)) for c in tone)
            pixels[x, y] = (*colour, 255)
    return image
