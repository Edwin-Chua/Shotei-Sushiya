"""The shoal - assets/items/fish/fish.jpeg, and the white tuna drawn on its
own - and its mythical sheen.

Nine species drawn in a labelled 3x3 grid, flattened onto a checkerboard by
the same JPEG export as the character sheets, so key_checkerboard() gets the
transparency back the same way.

The tenth, the white tuna (assets/items/fish/white_tuna.png), is a drawing of
its own on a clear background, many times the sheet's size. It is shrunk to
the length of the sheet's tuna and given the same hard pixel edge, and from
there it goes through everything the sheet's fish do.

The cutting is different though. These cells are captioned and ruled off
from each other, and neither the caption nor the rule is anything colour
can tell from the fish - the mackerel is the same grey as the lettering.
What tells them apart is shape: a fish is one big blob, a letter is a
speck, a rule is a line one pixel thick. So each cell is broken into its
separate blobs and the ones that are not fish-shaped are dropped.

The mythical ones: any species can turn up wearing a rainbow. One is always
somewhere in the sea (FishIslandScene._next_fish), and any other fish put in
is one now and then (MYTHICAL_CHANCE). It is the same drawing with a band of
colour sliding across it - not another fish to draw - so every species has a
mythical form for free, and the sheet never
has to grow to add one. The band is three cosines a third of a cycle apart,
one per colour channel, screened over the fish's own colours and masked to
its own shape. Screened rather than painted over, so the shading underneath
still shows through and it reads as a sheen on a fish rather than a
fish-shaped rainbow.
"""

import math
import os

import arcade
import numpy as np
from PIL import Image

from game.app.constants import FISH_SHEET, PROJECT_DIR, SCALED_DIR, WHITE_TUNA_ART
from game.shared.art import build_texture, components, key_checkerboard

FISH_SHEET_NATIVE = (320, 176)   # the sheet's real resolution, before scaling
FISH_SHEET_GRID = (3, 3)         # columns, rows
FISH_SHEET_INSET = 3             # trims each cell's own ruled border off

# The sheet draws every fish about as long as the character is tall, because
# each one is drawn to fill its cell - a neon tetra and a tuna come out the
# same size. Two thirds of that reads as a fish rather than a whale, and
# still leaves them big enough to pick out of the water and click.
FISH_SCALE = 0.6

# And the size it is drawn at in the catching scene, where there is only the
# one of them and it is the thing being looked at. A whole number, so the
# upscale can be nearest-neighbour and the pixels stay square.
FISH_CATCH_SCALE = 2

# A blob has to be at least this many pixels, and at least this thick both
# ways, to count as a fish rather than a letter of a caption or a dash of a
# ruled line. A blob sitting entirely in the bottom of its cell is a caption
# whatever its size.
FISH_MIN_AREA = 24
FISH_MIN_THICKNESS = 3
FISH_CAPTION_BAND = 0.80
# A fish fills a good part of its bounding box (0.42 and up on this sheet); a
# bent line of the cell's ruled border, such as the corner left in the neon
# tetras' cell, fills about a tenth of it. Anything under this is a rule.
FISH_MIN_FILL = 0.25

# Reading order across the sheet, for naming the cached cut-outs.
FISH_SPECIES = ("stingray", "lionfish", "brown_grouper",
                "blue_tang", "neon_tetra_school", "yellow_tang",
                "tuna", "salmon", "mackerel")

# What to call a species where the sheet's caption is not the word the rest
# of the game uses: its TUNA is the red tuna (the bluefin) of the ingredient
# checklist and the kitchen's cutting counter. The name stays "tuna", which
# the shared inventory's FISH_KINDS counts towards red_tuna.
SPOKEN_NAMES = {"tuna": "red tuna"}

# Fish drawn on their own rather than on the sheet: the name, the drawing
# (facing west, head on the left), and how long to cut it in the sheet's own
# pixels before it is scaled like the rest. The white tuna is cut as long as
# the sheet's tuna, 85 pixels nose to tail.
LONE_FISH = (("white_tuna", WHITE_TUNA_ART, 85),)
LONE_FISH_EDGE = 128         # alpha at or over this is fish, the rest is clear

MYTHICAL_CHANCE = 1 / 12     # how often one turns up, per fish
SHINE_FRAMES = 8             # drawings the sheen is baked into
SHINE_SPEED = 9.0            # of them a second
SHINE_STRENGTH = 0.55        # 0 leaves the fish alone, 1 is all rainbow
SHINE_SLANT = (1.6, 2.4)     # how the band lies across the fish, x and y


def _shine(image, turn, strength=SHINE_STRENGTH):
    """One frame of the sheen: the rainbow band moved `turn` of the way
    round, laid over `image` and cut to its silhouette."""
    width, height = image.size
    xs, ys = np.meshgrid(np.arange(width), np.arange(height))
    band = ((xs * SHINE_SLANT[0] + ys * SHINE_SLANT[1]) / max(width, height)
            + turn) % 1.0
    rainbow = np.stack([0.5 + 0.5 * np.cos(math.tau * (band + channel / 3.0))
                        for channel in range(3)], -1)
    fish = np.asarray(image.convert("RGBA")).astype(np.float32) / 255.0
    lit = 1 - (1 - fish[..., :3]) * (1 - rainbow * strength)
    return Image.fromarray((np.dstack([lit, fish[..., 3]]) * 255).astype(np.uint8))


class FishArt:
    """One species, drawn facing both ways for the water it swims in, and
    once more at catching size for the scene where it is met face to face.

    The sheet draws them all facing the same way, and a fish swimming
    backwards up the coast looks far worse than a mirrored one.

    It also keeps the cut-out it was made from, so a mythical one of this
    species can be baked if the player ever meets one."""

    def __init__(self, name, east, west, big, cut=None):
        self.name = name
        self.east = east
        self.west = west
        self.big = big     # facing west, since it is always met from the left
        self.cut = cut     # at the sheet's own resolution, for the shine
        self._shining = {}

    def facing(self, heading, shine=None):
        east = math.cos(heading) >= 0
        if shine is None:
            return self.east if east else self.west
        return self.shining("east" if east else "west")[shine]

    def shining(self, kind):
        """This species wearing the rainbow, as a list of SHINE_FRAMES
        textures for 'east', 'west' or 'big'.

        Baked the first time a mythical one of this species is met, rather
        than for all nine at load: most days nobody meets any, and a few
        milliseconds spent once beats three hundred PNGs written every run.

        Comes back as the plain drawing repeated if there is no cut-out to
        work from, which is the procedural stand-in - it has no sheet
        behind it, so it cannot shine."""
        if kind not in self._shining:
            plain = {"east": self.east, "west": self.west, "big": self.big}[kind]
            if self.cut is None:
                self._shining[kind] = [plain] * SHINE_FRAMES
            else:
                source = (self.cut if kind != "east"
                          else self.cut.transpose(Image.FLIP_LEFT_RIGHT))
                size = (plain.width, plain.height)
                # Built in memory, where everything else here goes to disk
                # first: these are one effect rather than art, there are a
                # hundred and forty of them, and written out they cost forty
                # milliseconds a species - long enough to drop a frame at the
                # one moment it must not, which is a mythical fish appearing.
                self._shining[kind] = [
                    arcade.Texture(_fish_sized(_shine(source, n / SHINE_FRAMES), size))
                    for n in range(SHINE_FRAMES)]
        return self._shining[kind]

    @staticmethod
    def shine_frame(elapsed):
        """Which drawing of the sheen belongs to this moment."""
        return int(elapsed * SHINE_SPEED) % SHINE_FRAMES

    @property
    def called(self):
        """The species as a person would say it - the sheet's file-name form
        is not something to put in front of anybody."""
        if self.name in SPOKEN_NAMES:
            return SPOKEN_NAMES[self.name]
        if self.name.endswith("_school"):
            return "shoal of " + self.name[: -len("_school")].replace("_", " ")
        return self.name.replace("_", " ")

    @property
    def spoken(self):
        """The same, with its article, for the middle of a sentence."""
        return ("an " if self.called[0] in "aeiou" else "a ") + self.called


def _fish_cutout(sheet, opaque, col, row):
    """One species lifted out of its cell, with the caption under it and the
    rules around it left behind. None if the cell holds nothing fish-shaped."""
    columns, rows = FISH_SHEET_GRID
    width, height = sheet.size
    left = round(col * width / columns) + FISH_SHEET_INSET
    right = round((col + 1) * width / columns) - FISH_SHEET_INSET
    top = round(row * height / rows) + FISH_SHEET_INSET
    bottom = round((row + 1) * height / rows) - FISH_SHEET_INSET

    cell = opaque[top:bottom, left:right]
    keep = np.zeros_like(cell)
    for blob in components(cell):
        blob_rows, blob_cols = np.nonzero(blob)
        thickness = min(blob_rows.max() - blob_rows.min(),
                        blob_cols.max() - blob_cols.min()) + 1
        caption = blob_rows.min() >= cell.shape[0] * FISH_CAPTION_BAND
        box_area = (blob_rows.max() - blob_rows.min() + 1) * (blob_cols.max() - blob_cols.min() + 1)
        ruled = blob.sum() < FISH_MIN_FILL * box_area
        if blob.sum() < FISH_MIN_AREA or thickness < FISH_MIN_THICKNESS or caption or ruled:
            continue
        keep |= blob
    if not keep.any():
        return None

    # A school is several fish with clear water between them, so crop to what
    # was kept rather than to any one blob.
    kept_rows, kept_cols = np.nonzero(keep)
    box = (kept_cols.min(), kept_rows.min(), kept_cols.max() + 1, kept_rows.max() + 1)
    cut = sheet.crop((left + box[0], top + box[1], left + box[2], top + box[3]))
    cut.putalpha(Image.fromarray(
        np.where(keep, 255, 0).astype(np.uint8)[box[1]:box[3], box[0]:box[2]]))
    return cut


# The catch pose (game/shared/player/art.py, "catch") has a fish hanging from
# the player's hand down the right-hand edge of the drawing, on both sheets.
# When the fish held up is a mythical one, it wears the sheen as well.
HELD_FISH_FROM = 0.7      # the fish hangs in the drawing's right 30%...
HELD_FISH_BLUE = 15       # ...and is blue-silver: blue over red by this much


def held_fish_shine(pose):
    """The fish in a catch-pose drawing (a PIL image) wearing the rainbow,
    alone on a clear background the size of the pose, as SHINE_FRAMES
    textures to be laid over it."""
    pixels = np.asarray(pose.convert("RGBA"))
    height, width = pixels.shape[:2]
    column = np.arange(width)[None, :].repeat(height, axis=0)
    blue_over_red = pixels[..., 2].astype(np.int16) - pixels[..., 0].astype(np.int16)
    fish = ((column >= width * HELD_FISH_FROM) & (pixels[..., 3] > 0)
            & (blue_over_red >= HELD_FISH_BLUE))
    alone = Image.fromarray(np.where(fish[..., None], pixels, 0).astype(np.uint8))
    return [arcade.Texture(_shine(alone, n / SHINE_FRAMES)) for n in range(SHINE_FRAMES)]


def _fish_sized(cut, size):
    """A cut-out resampled to an exact size.

    Shrinking goes through RGBa - premultiplied alpha - or the resampler
    would average the checkerboard grey still sitting underneath the
    transparent pixels back into the fish's outline as a grey fringe.
    Growing is nearest-neighbour instead: this is pixel art, and a smoothed
    upscale smears it."""
    if size[0] >= cut.width:
        return cut.resize(size, Image.NEAREST)
    return cut.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")


def _fish_texture(cut, name, scale=FISH_SCALE):
    """One cut-out sized for where it is going, cached as a real PNG."""
    size = (max(1, round(cut.width * scale)), max(1, round(cut.height * scale)))
    cached = os.path.join(SCALED_DIR, f"fish_{name}.png")
    _fish_sized(cut, size).save(cached)
    return arcade.load_texture(cached)


def load_fish_sheet():
    """Every species on the sheet, each ready to swim either way. Comes back
    empty if the sheet is missing, which is the caller's cue to fall back to
    the procedural fish."""
    if not os.path.isfile(FISH_SHEET):
        return []
    sheet = key_checkerboard(FISH_SHEET, FISH_SHEET_NATIVE)
    opaque = np.asarray(sheet)[..., 3] > 0
    columns, _ = FISH_SHEET_GRID

    shoal = []
    for index, name in enumerate(FISH_SPECIES):
        cut = _fish_cutout(sheet, opaque, index % columns, index // columns)
        if cut is None:
            continue
        turned = cut.transpose(Image.FLIP_LEFT_RIGHT)
        shoal.append(FishArt(
            name,
            _fish_texture(cut, f"{name}_east"),
            _fish_texture(turned, f"{name}_west"),
            _fish_texture(turned, f"{name}_big", FISH_CATCH_SCALE),
            turned))
    return shoal


def _lone_fish_cutout(path, length):
    """A fish drawn on its own, `length` pixels nose to tail, facing west.

    Shrunk with its alpha premultiplied, the same reason _fish_sized gives,
    and then the soft edge made hard: the sheet's fish have a cut-out edge,
    and a fish with a blurred outline among them would look out of focus."""
    drawing = Image.open(path).convert("RGBA")
    drawing = drawing.crop(drawing.getchannel("A").getbbox())
    size = (length, max(1, round(drawing.height * length / drawing.width)))
    cut = np.asarray(drawing.convert("RGBa").resize(size, Image.LANCZOS)
                     .convert("RGBA")).copy()
    cut[..., 3] = np.where(cut[..., 3] >= LONE_FISH_EDGE, 255, 0)
    return Image.fromarray(cut)


def load_lone_fish():
    """The fish in LONE_FISH, each ready to swim either way like the sheet's.
    One whose drawing is missing or unreadable is left out of the water."""
    shoal = []
    for name, path, length in LONE_FISH:
        try:
            west = _lone_fish_cutout(path, length)
        except (OSError, ValueError, TypeError) as unusable:
            print(f"{os.path.relpath(path, PROJECT_DIR)} not usable ({unusable}) - "
                  f"no {name.replace('_', ' ')} in the sea.")
            continue
        shoal.append(FishArt(
            name,
            _fish_texture(west.transpose(Image.FLIP_LEFT_RIGHT), f"{name}_east"),
            _fish_texture(west, f"{name}_west"),
            _fish_texture(west, f"{name}_big", FISH_CATCH_SCALE),
            west))
    return shoal


def texture_fish(scale=3, mirrored=False):
    """The stand-in fish, used only if the fish sheet is missing. Drawn
    smaller than the default TEX_SCALE: on the island map a fish has to read
    as a fish next to the character, not as a whale.

    Warm gold rather than blue: on the island's cyan sea a blue fish reads
    as a smudge, and a shoal you cannot see is a shoal you cannot click."""
    grid = [
        "................",
        "......DDDD......",
        "....DDBBBBDD....",
        "...DBBBBBBBBD...",
        ".DDBBBBWKBBBBDD.",
        "DBBBBBBBBBBBBBB.",
        ".DDBBBBBBBBBDD..",
        "...DBBBBBBBD....",
        "....DD....DD....",
    ]
    palette = {"B": (250, 186, 84, 255), "D": (176, 96, 42, 255),
               "W": (255, 255, 255, 255), "K": (25, 25, 25, 255)}
    if mirrored:
        grid = [row[::-1] for row in grid]
    return build_texture(f"fish{'_west' if mirrored else ''}_x{scale}", grid,
                         palette, scale=scale)


_FISH_ART = None


def get_fish_art():
    """Load the shoal once and reuse it - the island is rebuilt every in-game
    day, and re-keying the sheet each time would be wasted work. The sheet's
    nine species, then the white tuna."""
    global _FISH_ART
    if _FISH_ART is None:
        shoal = load_fish_sheet()
        if not shoal:
            print(f"{os.path.relpath(FISH_SHEET, PROJECT_DIR)} not found - "
                  "using the procedural fish.")
            shoal = [FishArt("fish", texture_fish(), texture_fish(mirrored=True),
                             texture_fish(scale=3 * FISH_CATCH_SCALE, mirrored=True))]
        _FISH_ART = shoal + load_lone_fish()
    return _FISH_ART
