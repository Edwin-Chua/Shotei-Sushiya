"""
[Member 3] The Barn Keeper, who stands inside the barn's interior
(game/locations/farm/barn.py's BarnInteriorScene).

Everything that is his: the art, cut out of its sheet; his lines; and the
one-shot trade this quest is - the first time the player holds E near him
he offers to feed and brush the cattle for some fresh beef, and accepting
grants it immediately. There is no cattle minigame and no cattle character
art yet (see farm/scene.py's "NOT here yet" note on minigames for the
stations), so this is deliberately a single exchange rather than a chore to
perform - the storyboard's beat, without the animation to go with it.
Revisiting him afterwards gets a short acknowledgement instead of the offer
again.

Where he stands, his footprint, his interaction radius and his idle
breathing are not his: `BarnInteriorScene` builds him as a
game.shared.world.npc.NPC, the same shared base class Captain Hook
(fishing/scene.py's self.captain) and the Postman (restaurant/scene.py's
self.postman) are already built as - that module's own docstring already
names "the Barn Keeper in Scene 3" as a reason it exists. This module hands
the scene his texture and his name/voice/lines; it does not instantiate an
NPC itself, the same division Captain Hook's own module keeps (captain.py
never builds the NPC that represents him; fishing/scene.py does).
"""

import os

import arcade
import numpy as np
from PIL import Image

from game.app.constants import BARN_KEEPER_SHEET, GENERATED_DIR, ITEMS_DIR
from game.shared.art import border_seed, build_texture, flood_from

SPEAKER = "Barn Keeper"
VOICE = "barn_keeper"      # the pitch in game/shared/dialogue/voice.py -
                            # already reused generically by the rice mill's
                            # flavour line; this is the character it was
                            # named for.

# -- what he says ---------------------------------------------------------
OFFER = ("The cattle could do with a feed and a brushing. Lend a hand, and "
         "I'll see you right with some fresh beef for it.")
ACCEPT_OPTION, DECLINE_OPTION = "Feed and brush", "Not now"
THANKS = "That's a kindness he won't forget. Take this beef with my thanks."
REPEAT = "The cattle are fed and brushed for now. Thank you for your help earlier."

BEEF_LABEL = "Beef"        # the banner adds "Collected!" itself

# -- his art ----------------------------------------------------------------
# The sheet is one painting of him standing, 1024x1536, with a genuinely
# transparent background - see the module docstring in the design doc for
# why it is composited onto white before the brightness threshold runs,
# rather than keyed straight off convert("RGB") the way Captain Hook's
# checkerboard sheet is.
NEAR_WHITE = 235            # min(r,g,b) at/above this counts as background -
                            # verified against the sheet's own true alpha
                            # channel: the two methods agree on 99.7% of
                            # pixels, differing only at anti-aliased edges.
CUT_SHRINK = 2              # keyed at half size: this 1024x1536 sheet is
                            # already smaller than Captain Hook's
                            # 2816x1536, so quartering it (his CUT_SHRINK)
                            # would start to round off the moustache.
HEIGHT = 180                # px on the canvas, boots to hat. 96 (matched to
                            # the actual cropped figure's own 2.29:1
                            # height:width, and to FarmIslandScene's note that
                            # the player stands about 96 tall) scaled by
                            # BarnCharacter.SCALE = 1.5 gives the 144 that
                            # merely matches the enlarged player - asked for
                            # explicitly afterwards to read as a clearly
                            # larger, more prominent character standing by
                            # the centre window (see BARN_KEEPER_AT in
                            # barn.py), not just an ordinary farmer sized the
                            # same as him, so this goes a further 1.25x past
                            # that parity point. Checked by eye against the
                            # room's own furniture (the hay bales, the
                            # barrel, the stall fences): big enough to be the
                            # room's obvious second figure without dwarfing
                            # them. NPC (game/shared/world/npc.py) has no
                            # scale knob of its own - it draws the texture at
                            # its own pixel size - so this is the one place
                            # his on-screen size is set.

# How close the player must stand to be offered the trade - lives here
# rather than on BarnInteriorScene, the same way captain.py keeps its own
# TALK_RADIUS beside JETTY_SPOT rather than on FishIslandScene: it is a
# property of the character's own willingness to be approached, not of the
# room. A little tighter than Captain Hook's 160 - the barn room is small
# and zoomed in (BarnInteriorScene.CAMERA_ZOOM = 1.35), so a looser radius
# would offer him from most of the room.
TALK_RADIUS = 130

_TEXTURE = None


def _cut_out():
    """Him alone, HEIGHT pixels tall, or None if the sheet is missing,
    unreadable, or has no figure on it."""
    try:
        sheet = Image.open(BARN_KEEPER_SHEET).convert("RGBA")
    except (OSError, ValueError):
        # A path that exists but is not a readable image (truncated
        # download, wrong file type) - the same "nothing to cut out" outcome
        # as a missing file, so the caller's fallback-to-stand-in logic does
        # not need a second case to handle this one.
        return None
    white = Image.new("RGBA", sheet.size, (255, 255, 255, 255))
    flat = Image.alpha_composite(white, sheet).convert("RGB")
    small = flat.resize((flat.width // CUT_SHRINK, flat.height // CUT_SHRINK),
                        Image.NEAREST)
    pixels = np.asarray(small).astype(np.int16)
    background = pixels.min(axis=2) >= NEAR_WHITE
    background = flood_from(background, border_seed(background.shape))
    figure = ~background
    rows, cols = np.nonzero(figure)
    if not len(rows):
        return None
    box = (cols.min(), rows.min(), cols.max() + 1, rows.max() + 1)
    alpha = np.where(figure, 255, 0).astype(np.uint8)
    cut = Image.fromarray(np.dstack([np.asarray(small), alpha])).crop(box)
    width = max(1, round(cut.width * HEIGHT / cut.height))
    cut = cut.convert("RGBa").resize((width, HEIGHT), Image.LANCZOS).convert("RGBA")
    pixels = np.asarray(cut).copy()
    pixels[..., 3] = np.where(pixels[..., 3] >= 110, 255, 0)
    return Image.fromarray(pixels)


# A stand-in if the sheet is missing or has nothing on it: straw-yellow hat,
# tan skin, brown moustache/hair, green overalls, a white shirt strip, tan
# boots on dark soles - distinct from Captain Hook's navy coat/grey beard
# palette, reading as a farmer rather than a sailor.
_STAND_IN = (
    ".YYYYY.",
    "YYYYYYY",
    ".SSSHH.",
    ".HHHHH.",
    "GGGGGGG",
    "GGWGGGG",
    "GGGGGGG",
    "GGWGGGG",
    ".GGGGG.",
    ".TT.TT.",
    ".TT.TT.",
    ".BB.BB.",
)
_STAND_IN_PALETTE = {"Y": (224, 186, 70, 255), "S": (236, 186, 150, 255),
                     "H": (94, 60, 40, 255), "G": (86, 132, 74, 255),
                     "W": (244, 244, 240, 255), "T": (176, 138, 88, 255),
                     "B": (70, 48, 30, 255)}


def get_barn_keeper_texture():
    """His sprite, cut out of the sheet once per run and kept."""
    global _TEXTURE
    if _TEXTURE is None:
        figure = _cut_out() if os.path.isfile(BARN_KEEPER_SHEET) else None
        if figure is None:
            print("barn_keeper.png not usable - drawing a stand-in barn keeper.")
            # scale = HEIGHT / 12 (not the grid's usual TEX_SCALE): the
            # stand-in is 12 rows tall, so this draws it HEIGHT px tall -
            # the same height the real cut-out art is scaled to above, so
            # the fallback stays proportionate whatever HEIGHT is set to.
            _TEXTURE = build_texture("barn_keeper_stand_in", _STAND_IN,
                                     _STAND_IN_PALETTE, scale=HEIGHT // 12)
        else:
            path = os.path.join(GENERATED_DIR, "barn_keeper.png")
            figure.save(path)
            _TEXTURE = arcade.load_texture(path)
    return _TEXTURE


# -- the beef icon for the collection banner --------------------------------
# The same picture the kitchen's own icon_beef points at
# (assets/items/kitchen/beef.png), loaded directly here rather than through
# game.locations.kitchen.art: importing a kitchen module from a farm one
# would be the first cross-location import in the project (checked - no
# existing game/locations/<a>/*.py imports from game/locations/<b>/*.py
# anywhere else), and this file already needs its own cached
# missing-asset-safe loader for the sheet above, so adding one more name to
# it is the same pattern Captain Hook's own ticket_texture() and
# farm/art.py's egg_texture() already use for exactly this situation - a
# drawn icon with nothing elsewhere that already serves it generically.
BEEF_ICON = os.path.join(str(ITEMS_DIR), "kitchen", "beef.png")

# A small marbled slab if the real icon is missing.
_BEEF_GRID = (
    ".RRRRRR.",
    "RRRWRRRR",
    "RRRRRWRR",
    "RWRRRRRR",
    "RRRRWRRR",
    "RRWRRRRR",
    "RRRRRRWR",
    ".RRRRRR.",
)
_BEEF_PALETTE = {"R": (166, 48, 44, 255), "W": (240, 220, 196, 255)}

_BEEF_TEXTURE = None


def beef_texture():
    """The beef icon for the collection banner: the drawn asset if it is
    there, a small procedural placeholder if it is not - the same
    missing-asset fallback every other icon in this project uses."""
    global _BEEF_TEXTURE
    if _BEEF_TEXTURE is None:
        if os.path.isfile(BEEF_ICON):
            _BEEF_TEXTURE = arcade.load_texture(BEEF_ICON)
        else:
            print(f"{os.path.relpath(BEEF_ICON)} not found - using a "
                  "procedural placeholder icon.")
            _BEEF_TEXTURE = build_texture("beef_icon", _BEEF_GRID,
                                          _BEEF_PALETTE, scale=12)
    return _BEEF_TEXTURE
