"""
[Member 2] Scene 2 - Captain Hook, out on the jetty in front of the boat shed.

Everything that is his: the art, cut out of its sheet (him standing and
walking each way, and at the tiller of his boat); where he stands; what he
says; and the boat ticket he trades. The fishing island
(game/locations/fishing/scene.py) walks the player out to him and runs the
conversation, and game/locations/fishing/ferry.py walks the two of them
aboard his boat and sails it.

The story follows the proposal's storyboard, in two scenes:
  - The Captain's Request: the first time the player talks to him, he asks
    for a Mythical Fish in exchange for "something".
  - Returning to the Captain: landing a Mythical Fish after that says he has
    been waiting; handing it over to him gets the boat ticket.
After that, the ticket is passage: he sails the player to whichever island
they pick on his chart.
"""

import os

import arcade
import numpy as np
from PIL import Image, ImageOps

from game.app.constants import CAPTAIN_SHEET, GENERATED_DIR
from game.shared.art import border_seed, build_texture, flood_from

SPEAKER = "Captain Hook"
VOICE = "captain"          # the deep voice in game/shared/dialogue/voice.py

# Where he stands: on the jetty in front of the boat shed's lean-to, between
# two of the posts along its front edge. Arcade coordinates, y up - the
# planks run from about y 235 to 318 here.
JETTY_SPOT = (1712, 275)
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
# is after once more; and once the ticket is the player's, he will sail them
# to whichever island they point to on his chart (ferry.py).
REMINDER = REQUEST[1]
PASSAGE = ("Ticket in hand, eh? Then climb aboard, kid. Point to an island on "
           "my chart, and I'll sail you there.")

TICKET = "Boat Ticket"     # the banner adds "Collected!" itself

# -- his art -------------------------------------------------------------------
# The sheet (CAPTAIN_SHEET, 2400x1792) is three rows of drawings on a plain
# grey of about 76: ten of him facing the camera - five from the front, then
# five from behind - ten walking west in profile, and four of him at the
# tiller of his sailing boat, heading east. It is a JPEG, so the grey wanders
# a little and smears into the edges of each drawing. Background is anything
# within SHEET_TOLERANCE of the grey that can be reached from the edge of the
# drawing's own box, plus any enclosed pocket of very nearly the exact grey -
# the gap between an arm and his coat, the sky inside the boat's rigging.
SHEET_GREY = (76, 76, 76)
SHEET_TOLERANCE = 22
POCKET_TOLERANCE = 14
SHEET_SHRINK = 2           # keyed at half size: still twice what is drawn, and quick
HEIGHT = 94                # px on the canvas, boots to cap - a head over the player
# The sailing cutscene draws its boat this tall (game/screens/sailing.py), so
# his boat is cut to it and drawn one to one.
BOAT_HEIGHT = 112

# His walk each way he can face, as (row, first drawing, drawings) on the
# sheet: five from the front, five from behind, ten in profile. Walking east
# is his westward walk mirrored.
WALKS = {"south": (0, 0, 5), "north": (0, 5, 5), "west": (1, 0, 10)}
# The drawing of each walk he stands in. From the front and from behind the
# first is him stood still; every profile is mid-stride, so the profile is
# the one he turns to when somebody is beside him rather than how he waits.
STANDING = {"south": 0, "north": 0, "west": 3, "east": 3}
BOAT_ROW = 2

_TEXTURES = None
_WALKS = None
_BOAT_FRAMES = None


def _runs(flags, shortest):
    """(start, end) of each run of True in a row of flags, if long enough."""
    runs, start = [], None
    for index, flag in enumerate(list(flags) + [False]):
        if flag and start is None:
            start = index
        elif not flag and start is not None:
            if index - start >= shortest:
                runs.append((start, index))
            start = None
    return runs


def _sheet():
    """The sheet at half size, as pixels, and every drawing's box on it, row
    by row: found from where the drawings are rather than from fixed
    numbers, so a sheet drawn a little differently still cuts."""
    sheet = Image.open(CAPTAIN_SHEET).convert("RGB").reduce(SHEET_SHRINK)
    pixels = np.asarray(sheet).astype(np.int16)
    drawn = np.abs(pixels - SHEET_GREY).max(axis=2) > SHEET_TOLERANCE
    rows = []
    for top, bottom in _runs(drawn.sum(axis=1) > 2, 20):
        spans = _runs(drawn[top:bottom].sum(axis=0) > 1, 20)
        rows.append([(left, top, right, bottom) for left, right in spans])
    return pixels, rows


def _cut(pixels, box, height):
    """One drawing alone, `height` pixels tall."""
    left, top, right, bottom = box
    pad = 3
    crop = pixels[max(top - pad, 0):bottom + pad, max(left - pad, 0):right + pad]
    away = np.abs(crop - SHEET_GREY).max(axis=2)
    background = flood_from(away <= SHEET_TOLERANCE, border_seed(away.shape))
    background |= away <= POCKET_TOLERANCE
    alpha = np.where(background, 0, 255).astype(np.uint8)
    cut = Image.fromarray(np.dstack([crop.astype(np.uint8), alpha]))
    cut = cut.crop(cut.getchannel("A").getbbox())
    # Shrunk with its alpha premultiplied, so no grey creeps in round the
    # edges, and then the edge made hard again: he is pixel art.
    width = max(1, round(cut.width * height / cut.height))
    cut = cut.convert("RGBa").resize((width, height), Image.LANCZOS).convert("RGBA")
    out = np.asarray(cut).copy()
    out[..., 3] = np.where(out[..., 3] >= 110, 255, 0)
    return Image.fromarray(out)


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


FACINGS = ("south", "north", "west", "east")


def _cut_on_foot():
    """Every drawing of him on foot, cut out of the sheet once per run and
    kept: his walk each way (WALKS), and from those, how he stands
    (STANDING). A stand-in captain for all of it if the sheet is missing or
    will not cut."""
    global _TEXTURES, _WALKS
    try:
        pixels, rows = _sheet()
        walks = {facing: [_cut(pixels, rows[row][drawing], HEIGHT)
                          for drawing in range(first, first + count)]
                 for facing, (row, first, count) in WALKS.items()}
        walks["east"] = [ImageOps.mirror(image) for image in walks["west"]]
        walks["south"][STANDING["south"]].save(os.path.join(GENERATED_DIR,
                                                            "captain_hook.png"))
        _WALKS = {facing: [arcade.Texture(image, hash=f"captain-hook-{facing}-{step}")
                           for step, image in enumerate(images)]
                  for facing, images in walks.items()}
    except Exception as unusable:   # missing, unreadable, or not his three rows
        print(f"{os.path.basename(CAPTAIN_SHEET)} not usable ({unusable}) - "
              "drawing a stand-in captain.")
        stand_in = build_texture("captain_stand_in", _STAND_IN,
                                 _STAND_IN_PALETTE, scale=8)
        _WALKS = {facing: [stand_in] for facing in FACINGS}
    _TEXTURES = {facing: frames[min(STANDING[facing], len(frames) - 1)]
                 for facing, frames in _WALKS.items()}


def get_captain_textures():
    """Him standing, facing each of FACINGS."""
    if _TEXTURES is None:
        _cut_on_foot()
    return _TEXTURES


def get_captain_walk():
    """His walk, facing each of FACINGS: a list of drawings, one per stride."""
    if _WALKS is None:
        _cut_on_foot()
    return _WALKS


def get_captain_texture():
    """Him facing out from the jetty, stood still - how he waits until
    somebody comes up to him."""
    return get_captain_textures()["south"]


def get_captain_boat(facing_right=True):
    """His sailing boat, one drawing per frame, BOAT_HEIGHT tall and facing
    the way asked - or [] if the sheet will not give it, in which case the
    sailing cutscene keeps its own boat."""
    global _BOAT_FRAMES
    if _BOAT_FRAMES is None:
        try:
            pixels, rows = _sheet()
            _BOAT_FRAMES = [_cut(pixels, box, BOAT_HEIGHT) for box in rows[BOAT_ROW]]
        except Exception as unusable:
            print(f"his boat on {os.path.basename(CAPTAIN_SHEET)} is not usable "
                  f"({unusable}) - the usual boat sails instead.")
            _BOAT_FRAMES = []
    return [arcade.Texture(frame if facing_right else ImageOps.mirror(frame),
                           hash=f"captain-boat-{index}-{facing_right}")
            for index, frame in enumerate(_BOAT_FRAMES)]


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
