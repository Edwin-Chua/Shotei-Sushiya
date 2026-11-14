"""
[Member 2] Scene 2 - Captain Hook, out on the jetty in front of the boat shed.

Everything that is his: the art, cut out of its sheet; where he stands; what
he says; and the thought bubble with a shimmering fish in it that hangs over
him until he gets one. The fishing island (game/locations/fishing/scene.py)
walks the player out to him and runs the conversation.

The story follows the proposal's storyboard, in two scenes:
  - The Captain's Request: the first time the player talks to him, he asks
    for a Mythical Fish - the one in his thought bubble - in exchange for
    "something".
  - Returning to the Captain: landing a Mythical Fish after that says he has
    been waiting; handing it over to him gets the boat ticket.
"""

import math
import os

import arcade
import numpy as np
from PIL import Image

from game.app.constants import CAPTAIN_SHEET, GENERATED_DIR
from game.shared.art import border_seed, build_texture, flood_from

SPEAKER = "Captain Hook"
VOICE = "captain"          # the deep voice in game/shared/dialogue/voice.py

# Where he stands: on the jetty in front of the boat shed's lean-to, facing
# west along the planks towards whoever walks out to him. Arcade coordinates,
# y up - the planks run from about y 225 to 312 here.
JETTY_SPOT = (1750, 262)
TALK_RADIUS = 160

# -- what he says: the proposal's storyboard, word for word --------------------
REQUEST = (
    "Ah, a new face on my jetty. Hey kid, looking to travel further, are we? "
    "Then prove your worth as a fisher first.",
    "Legends speak of a fish that shimmers like a broken rainbow beneath the "
    "waves - rare, elusive, almost mythical. Bring me one of those... and "
    "I'll exchange something for you.",
)
# Said over the catch, by nobody in particular, once he has asked for one.
RETURNING = ("The Mythical Fish gleams in your hands, scales flickering every "
             "colour at once. Time to find the Captain Hook – he's been waiting.")
DEAL = "Well now... you actually did it. A deal's a deal."

# Not in the storyboard: asked again with nothing to show him, he says what he
# is after once more; after the trade there is nothing left to ask for.
REMINDER = REQUEST[1]
TRADED = "A deal's a deal, kid. That ticket's yours."

TICKET = "Boat Ticket"     # the banner adds "Collected!" itself

# -- his art -------------------------------------------------------------------
# The sheet is one painting of him standing in profile, 2816x1536, with its
# transparency flattened onto a checkerboard of two greys (about 56 and 107).
# His beard is grey as well, so the shared key_checkerboard() - which takes
# only the lighter squares, and anything light and grey touching them - would
# leave the dark squares and take the beard. Here the background is whatever
# is the checkerboard's own grey AND can be reached from the sheet's edge
# without crossing him.
CHECK_CHROMA = 14          # max(r,g,b) - min(r,g,b): the squares are neutral
CHECK_VALUES = (38, 126)   # ...and between these two greys
CUT_SHRINK = 4             # keyed at a quarter size: 0.2s rather than 12
HEIGHT = 94                # px on the canvas, boots to cap - a head over the player

_TEXTURE = None


def _cut_out():
    """Him alone, HEIGHT pixels tall, or None if the sheet has no figure."""
    sheet = Image.open(CAPTAIN_SHEET).convert("RGB")
    # Nearest-neighbour, so the checkerboard's greys stay exactly themselves.
    small = sheet.resize((sheet.width // CUT_SHRINK, sheet.height // CUT_SHRINK),
                         Image.NEAREST)
    pixels = np.asarray(small).astype(np.int16)
    neutral = (pixels.max(axis=2) - pixels.min(axis=2)) <= CHECK_CHROMA
    value = pixels.mean(axis=2)
    checker = neutral & (value >= CHECK_VALUES[0]) & (value <= CHECK_VALUES[1])
    figure = ~flood_from(checker, border_seed(checker.shape))
    rows, cols = np.nonzero(figure)
    if not len(rows):
        return None
    # The one shape nearest the middle is him; anything else left on the
    # sheet - the little sparkle down in one corner - is not.
    middle = np.argmin((rows - figure.shape[0] / 2) ** 2
                       + (cols - figure.shape[1] / 2) ** 2)
    seed = np.zeros(figure.shape, dtype=bool)
    seed[rows[middle], cols[middle]] = True
    figure = flood_from(figure, seed)
    rows, cols = np.nonzero(figure)
    box = (cols.min(), rows.min(), cols.max() + 1, rows.max() + 1)
    alpha = np.where(figure, 255, 0).astype(np.uint8)
    cut = Image.fromarray(np.dstack([np.asarray(small), alpha])).crop(box)
    # Shrunk with its alpha premultiplied, so no grey creeps in round his
    # edges, and then the edge made hard again: he is pixel art.
    width = max(1, round(cut.width * HEIGHT / cut.height))
    cut = cut.convert("RGBa").resize((width, HEIGHT), Image.LANCZOS).convert("RGBA")
    pixels = np.asarray(cut).copy()
    pixels[..., 3] = np.where(pixels[..., 3] >= 110, 255, 0)
    return Image.fromarray(pixels)


# A stand-in if the sheet is missing or has nothing on it: cap, beard, coat
# and boots, so the jetty still has its captain and the trade still works.
_STAND_IN = (
    ".NNNNN.",
    "NNNNNNN",
    ".SSSGG.",
    ".GGGGG.",
    "NNNNNNN",
    "NNYNNNN",
    "NNNNNNN",
    "NNYNNNN",
    ".NNNNN.",
    ".KK.KK.",
    ".KK.KK.",
    ".BB.BB.",
)
_STAND_IN_PALETTE = {"N": (34, 48, 92, 255), "Y": (232, 184, 72, 255),
                     "S": (236, 186, 150, 255), "G": (196, 196, 196, 255),
                     "K": (28, 32, 52, 255), "B": (16, 16, 20, 255)}


def get_captain_texture():
    """His sprite, cut out of the sheet once per run and kept."""
    global _TEXTURE
    if _TEXTURE is None:
        figure = _cut_out() if os.path.isfile(CAPTAIN_SHEET) else None
        if figure is None:
            print("captain_hook.png not usable - drawing a stand-in captain.")
            _TEXTURE = build_texture("captain_stand_in", _STAND_IN,
                                     _STAND_IN_PALETTE, scale=8)
        else:
            path = os.path.join(GENERATED_DIR, "captain_hook.png")
            figure.save(path)
            _TEXTURE = arcade.load_texture(path)
    return _TEXTURE


# -- the thought he is having ---------------------------------------------------
# The storyboard's picture of what he wants: a cloud over his head with the
# fish in it. Kept up until he has one, so a player who has not spoken to him
# yet can see from the beach that the captain on the jetty is after something.
BUBBLE = (255, 255, 250, 240)
BUBBLE_EDGE = (74, 50, 36, 255)
BUBBLE_SIZE = (132, 88)    # width, height of the cloud
BUBBLE_LIFT = 110          # from the top of his cap to the cloud's middle,
                           # clear of the "Hold E" prompt floating over him
BUBBLE_BOB = 2.5           # how far it drifts up and down
BUBBLE_SPEED = 1.8


def _cloud(cx, cy, width, height, colour, grow):
    """A cloud of puffs round an oval, each puff `grow` px bigger than its
    drawing: drawn once in the outline colour and grown, then again in
    white, it comes out outlined only round the outside."""
    arcade.draw_ellipse_filled(cx, cy, width * 0.78 + grow * 2, height * 0.7 + grow * 2,
                               colour)
    for i in range(9):
        angle = math.tau * i / 9 + 0.3
        arcade.draw_circle_filled(cx + math.cos(angle) * width * 0.34,
                                  cy + math.sin(angle) * height * 0.28,
                                  height * 0.3 + grow, colour)


def draw_thought(head_x, head_y, fish, elapsed):
    """The cloud over his head, rising from (head_x, head_y), with the fish
    texture `fish` swimming in it."""
    bob = math.sin(elapsed * BUBBLE_SPEED) * BUBBLE_BOB
    cx, cy = head_x, head_y + BUBBLE_LIFT + bob
    width, height = BUBBLE_SIZE
    # The trail of little puffs from his head up to the cloud's underside.
    underside = cy - height * 0.55
    for share, radius in ((0.25, 5), (0.65, 8)):
        x, y = head_x - 4, head_y + 10 + (underside - head_y - 10) * share
        arcade.draw_circle_filled(x, y, radius + 3, BUBBLE_EDGE)
        arcade.draw_circle_filled(x, y, radius, BUBBLE)
    _cloud(cx, cy, width, height, BUBBLE_EDGE, 3)
    _cloud(cx, cy, width, height, BUBBLE, 0)
    # The fish, as big as fits inside with room round it, facing the way he does.
    room_w, room_h = width * 0.62, height * 0.5
    zoom = min(room_w / fish.width, room_h / fish.height)
    arcade.draw_texture_rect(fish, arcade.XYWH(cx, cy, fish.width * zoom,
                                               fish.height * zoom))


# -- the boat ticket --------------------------------------------------------------
# What he exchanges the fish for. The art folder has no ticket, so it is drawn
# here: a paper ticket with an anchor on its red stub, a line of print, and a
# little sailing boat on the waves.
_TICKET_STUB = ("RRRRRR", "RRWWRR", "RRWWRR", "RWWWWR", "RRWWRR", "RRWWRR",
                "RRWWRR", "WRWWRW", "RWWWWR", "RRRRRR", "RRRRRR")
_TICKET_BODY = ("PPPPPPPPPPPPP", "PLLLLLLLLLLPP", "PPPPPPPPPPPPP",
                "PPPPPNPPPPPPP", "PPPPPNCPPPPPP", "PPPPPNCCPPPPP",
                "PPPPPNCCCPPPP", "PPNNNNNNNNNPP", "PPPNNNNNNNPPP",
                "PBBPBBBPBBBPP", "PPPPPPPPPPPPP")
_TICKET_EDGE = "." + "O" * 22 + "."
_TICKET_GRID = ((_TICKET_EDGE,)
                + tuple(".O" + stub + ("D" if row % 2 == 0 else "P") + body + "O."
                        for row, (stub, body) in enumerate(zip(_TICKET_STUB, _TICKET_BODY)))
                + (_TICKET_EDGE,))
_TICKET_PALETTE = {"O": (92, 58, 38, 255), "R": (196, 58, 52, 255),
                   "W": (255, 246, 226, 255), "D": (120, 84, 60, 255),
                   "P": (250, 236, 200, 255), "L": (190, 150, 100, 255),
                   "N": (40, 56, 100, 255), "C": (236, 120, 90, 255),
                   "B": (90, 170, 220, 255)}

_TICKET_TEXTURE = None


def ticket_texture():
    global _TICKET_TEXTURE
    if _TICKET_TEXTURE is None:
        _TICKET_TEXTURE = build_texture("boat_ticket", _TICKET_GRID, _TICKET_PALETTE,
                                        scale=6)
    return _TICKET_TEXTURE
