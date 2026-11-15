"""Every picture the kitchen draws, by name.

Code asks for an image by its logical name, never by its path. If the file
is not there yet, a stand-in is drawn and one line is printed. The scene
therefore runs before the art exists, and it picks the art up as soon as the
file appears.

Nothing here opens a file or touches OpenGL until a texture is asked for, so
importing this module is free.
"""

import os

import arcade
from PIL import Image

from game.app.constants import ASSETS_DIR, BACKGROUNDS_DIR, CHARACTERS_DIR, ITEMS_DIR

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

_textures = {}
_props = {}
_backdrops = {}


def path(name):
    """The file a logical name points at."""
    return KITCHEN_IMAGES[name]


def exists(name):
    return os.path.isfile(path(name))


def texture(name):
    """The named image as a texture, loaded once."""
    if name not in _textures:
        _textures[name] = arcade.load_texture(path(name))
    return _textures[name]


def trimmed_image(name):
    """The named image as RGBA with its transparent margins cut away."""
    image = Image.open(path(name)).convert("RGBA")
    box = image.getchannel("A").getbbox()
    return image.crop(box) if box else image


def prop_texture(name, height):
    """The named prop, trimmed and scaled with nearest-neighbour to `height`
    canvas pixels."""
    height = max(1, int(height))
    key = (name, height)
    if key not in _props:
        image = trimmed_image(name)
        width = max(1, round(image.width * height / image.height))
        image = image.resize((width, height), Image.NEAREST)
        _props[key] = arcade.Texture(image, hash=f"kitchen-prop-{name}-{height}")
    return _props[key]


def _cover_crop(image, aspect):
    """The largest centred piece of `image` with this width/height ratio."""
    if image.width / image.height > aspect:
        width = round(image.height * aspect)
        left = (image.width - width) // 2
        return image.crop((left, 0, left + width, image.height))
    height = round(image.width / aspect)
    top = (image.height - height) // 2
    return image.crop((0, top, image.width, top + height))


def panel_backdrop(name, width, height):
    """A station's close-up backdrop for a panel of `width` x `height`."""
    width, height = max(1, int(width)), max(1, int(height))
    key = (name, width, height)
    if key not in _backdrops:
        image = _cover_crop(Image.open(path(name)).convert("RGBA"), width / height)
        _backdrops[key] = arcade.Texture(image, hash=f"kitchen-backdrop-{name}-{width}x{height}")
    return _backdrops[key]
