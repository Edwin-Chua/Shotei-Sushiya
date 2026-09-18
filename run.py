"""
AuraTable - "From the Sea to the Table"
The fishing island, in drawn art over a procedural frame (Python Arcade)

The game is one place and one loop. The island is where the fisherman
walks, casts and picks fish out of the water; hooking one takes him to the
catching scene to settle it, and lands him back on the same beach he left.

Art pipeline - three drawn sources over a procedural frame:

  1. The fisherman. asset/character/male_fisher_man/ holds a drawn 8x8
     sheet of poses. It arrived as a JPEG, so its transparency is gone -
     baked into the pixels as the export tool's grey/white checkerboard -
     and its poses are laid out loosely rather than boxed. key_checkerboard()
     recovers the alpha and _sheet_frame() lifts one pose out, so the game
     gets a character out of a flat photo who turns eight ways in each of
     four stances: stood about empty-handed, stood fishing with the rod
     out, walking, and mid-hop. slice_fisherman_sheet.py writes the same
     cuts out as separate PNGs, for using the sheet anywhere else.

  2. The shoal. asset/fish/fish.jpeg is nine species in a labelled 3x3
     grid, flattened onto a checkerboard by the same export, so the same
     keying recovers it. Cutting it needs more than colour, though: the
     caption under each fish and the rule around it are greys the fish
     themselves use, so load_fish_sheet() tells them apart by shape.

  3. The two paintings. asset/background/island.jpeg is a top-down map
     drawn behind the fishing scene, and IslandBackdrop reads two masks
     out of it - where the sea is, and where there is dry land to stand on
     - so the map is not just wallpaper: it decides where he can walk,
     where a cast may land, and where the fish are.
     asset/background/catching_scene.png is the encounter, which is
     wallpaper, and has two sandbars painted in it to stand things on.

  Everything else - the sun, the clouds, the wave crests, the stand-in
  sprites - is generated AT RUNTIME as a small pixel grid, rendered with
  Pillow, upscaled nearest-neighbour to keep the blocky look, and wrapped
  as an arcade.Texture. Original shapes and palettes, in the warm chunky
  register of the cosy farming games rather than copied from one.

Every drawn asset is optional. Miss the pose sheet and a procedural
stand-in walks the beach; miss the fish sheet and one procedural fish
stands in for the shoal; miss either painting and the scene falls back to
a painted sky and sea. Miss a music file and it plays silently. The game
runs either way, which is what makes the assets swappable.

Setup:
    pip install arcade
    python run.py

Swapping in your own art:
    Drop the file under asset/ and point the constant at it - the loaders
    measure everything else themselves. A pose sheet goes through
    load_fisherman_sheet(), a scene background through IslandBackdrop or
    cover_the_window(), a track through Music. For a one-off prop,
    arcade.load_texture("your_file.png") in place of a build_texture(...)
    call is still fine.

AI Declaration Log note:
    All code and pixel-grid art in this file were produced with AI
    assistance as a starting structure (Yellow-permitted: "generating
    example code snippets" / "generating asset for implementation").
    The drawn files under asset/ are generated assets too, and need
    declaring separately from this file's procedural art. Your group must
    understand, adapt, and substantially extend this before submission -
    swap in your own art direction, balance the mechanics, and add your
    own narrative/audio.
"""

import arcade
import random
import math
import os
import numpy as np
from PIL import Image

from player_controls import PlayerControls, JUMP, ROD

# ---------------------------------------------------------------------------
# Window constants
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 620
SCREEN_TITLE = "AuraTable - From the Sea to the Table"

TEX_SCALE = 6  # how many real pixels each "grid pixel" becomes

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# Folder where procedurally-generated sprites are written at runtime.
# These are code-generated, not hand-drawn or downloaded assets - the
# folder is created fresh each run.
GENERATED_DIR = os.path.join(PROJECT_DIR, "generated_assets")
os.makedirs(GENERATED_DIR, exist_ok=True)

# Nearest-neighbour upscales of the drawn art land here, so the originals
# under asset/ are never modified.
SCALED_DIR = os.path.join(GENERATED_DIR, "scaled")
os.makedirs(SCALED_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# The drawn art, all of it under asset/. One constant per file: point these
# somewhere else and the game picks the new art up, since the loaders
# measure what they are given rather than assuming anything about it.
# ---------------------------------------------------------------------------
ASSET_DIR = os.path.join(PROJECT_DIR, "asset")

# The two fishermen the player picks between, and the shoal that swims past
# whichever they chose. Both sheets are drawn to the same 8x8 layout, so one
# set of pose tables reads either of them.
FISHERMEN = {
    "male": ("Fisherman",
             os.path.join(ASSET_DIR, "character", "male_fisher_man",
                          "male_fisher_man.jpeg")),
    "female": ("Fisherwoman",
               os.path.join(ASSET_DIR, "character", "female_fisher_man",
                            "female_fisher_man.png")),
}
DEFAULT_FISHERMAN = "male"
FISH_SHEET = os.path.join(ASSET_DIR, "fish", "fish.jpeg")

# The two places: the island he fishes from, and where a fish is met face
# to face once it is on the line.
FISHING_BACKGROUND = os.path.join(ASSET_DIR, "background", "island.jpeg")
CATCHING_BACKGROUND = os.path.join(ASSET_DIR, "background", "catching_scene.png")

# What plays under each of them, on a loop, for as long as the player is
# there. A mythical fish brings its own track, which is most of what makes
# meeting one feel different from meeting the tenth mackerel.
ISLAND_BGM = os.path.join(ASSET_DIR, "bgm", "island_scene.mp3")
CATCHING_BGM = os.path.join(ASSET_DIR, "bgm", "catching_fish_scene.mp3")
MYTHICAL_BGM = os.path.join(ASSET_DIR, "bgm", "mythical_fish_scene.mp3")
ISLAND_BGM_VOLUME = 10       # 0-100, read the way a device volume slider does
CATCHING_BGM_VOLUME = 10
MYTHICAL_BGM_VOLUME = 10

# The tick under every answer the player gives a message box. Louder than
# the music on the same scale, because it is a fraction of a second long
# and has to be heard over a track that is playing continuously.
CLICK_SFX = os.path.join(ASSET_DIR, "sound_effect", "clicked.mp3")
CLICK_SFX_VOLUME = 35


# ---------------------------------------------------------------------------
# Procedural texture builder - THIS is what replaces "using my provided asset"
#
# We render each sprite with Pillow, save it as a small PNG into
# generated_assets/, then load it with arcade.load_texture(). Going
# through a real file (instead of calling arcade.Texture() directly)
# keeps this compatible across different Arcade versions, since the
# Texture() constructor's exact signature has changed between releases.
# ---------------------------------------------------------------------------
def build_texture(name, grid, palette, scale=TEX_SCALE):
    height = len(grid)
    width = len(grid[0])
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            px[x, y] = (0, 0, 0, 0) if ch == "." else palette[ch]
    img = img.resize((width * scale, height * scale), Image.NEAREST)

    file_path = os.path.join(GENERATED_DIR, f"{name}.png")
    img.save(file_path)
    return arcade.load_texture(file_path)


def make_sprite(texture, x, y, scale=1.0):
    sprite = arcade.Sprite(scale=scale)
    sprite.texture = texture
    sprite.center_x = x
    sprite.center_y = y
    return sprite


# ---------------------------------------------------------------------------
# Mask helpers
#
# Both drawn assets are flat JPEGs, and both need something read back out of
# them that a JPEG cannot carry: which pixels of the sprite sheet are meant
# to be transparent, and which pixels of the island are sea. Colour alone is
# not enough for either - the whites of his eyes are the same grey-white as
# the checkerboard behind him, and the tide pool on the beach is the same
# blue as the ocean around it. What separates them is what they join up
# with, so both jobs come down to: mark the candidate pixels, then keep only
# the ones connected to somewhere known.
# ---------------------------------------------------------------------------
def flood_from(mask, seed):
    """Every True cell of `mask` that is 4-connected to a True cell of
    `seed`. Grown a pixel at a time with whole-array numpy shifts, which
    beats a per-pixel queue in Python and cannot blow the recursion limit."""
    reach = mask & seed
    while True:
        grown = reach.copy()
        grown[1:, :] |= reach[:-1, :]
        grown[:-1, :] |= reach[1:, :]
        grown[:, 1:] |= reach[:, :-1]
        grown[:, :-1] |= reach[:, 1:]
        grown &= mask
        if grown.sum() == reach.sum():
            return reach
        reach = grown


def border_seed(shape):
    """A seed made of the whole outside edge of the image."""
    seed = np.zeros(shape, dtype=bool)
    seed[0, :] = seed[-1, :] = True
    seed[:, 0] = seed[:, -1] = True
    return seed


def components(mask):
    """Each separate blob of `mask` in turn, as a mask of its own. Used to
    tell one drawing on a sheet from the labels and rules printed round it,
    which colour alone cannot do."""
    left = mask.copy()
    while left.any():
        rows, cols = np.nonzero(left)
        seed = np.zeros(mask.shape, dtype=bool)
        seed[rows[0], cols[0]] = True
        blob = flood_from(mask, seed)
        left &= ~blob
        yield blob


def shrink_by(mask, margin):
    """Peel `margin` pixels off every edge of a mask. Used to keep a cast
    out of the slivers of water showing between two planks of the pier: they
    are water, but they are not somewhere to drop a hook."""
    for _ in range(margin):
        peeled = mask.copy()
        peeled[1:, :] &= mask[:-1, :]
        peeled[:-1, :] &= mask[1:, :]
        peeled[:, 1:] &= mask[:, :-1]
        peeled[:, :-1] &= mask[:, 1:]
        mask = peeled
    return mask


def _opaque_runs(alpha, row):
    """The runs of consecutive non-transparent pixels along one row, as
    (first_x, last_x) pairs."""
    runs, start = [], None
    for x in range(alpha.width):
        opaque = alpha.getpixel((x, row)) > 0
        if opaque and start is None:
            start = x
        elif not opaque and start is not None:
            runs.append((start, x - 1))
            start = None
    if start is not None:
        runs.append((start, alpha.width - 1))
    return runs


# ---------------------------------------------------------------------------
# The fisherman's pose sheet - new_fisher_man/new_fisher_man.jpeg
#
# The sheet is 8x8 drawn poses, but it reached the project as a JPEG, which
# has no alpha channel: what should be transparent arrives as the export
# tool's grey/white checkerboard baked into the pixels. Recovering it:
#
#   1. Resample 2048x2048 back down to the art's real 400x400 pixel grid.
#      The checker squares measure 51.2 pixels on the big version and the
#      art's own pixels 5.12, so at 400 every drawn pixel is one pixel
#      again - which also averages away the JPEG's ringing on the outlines.
#   2. Mark every neutral-grey pixel lighter than the outlines. That covers
#      both checker tones and the soft drop shadow baked under each pose:
#      the shadow has to go, because the game pins its own shadow to the
#      ground and a baked one would bob up and down with him.
#   3. Keep only the marked pixels joined to the edge of the sheet, so the
#      whites of his eyes and the pale highlights on his shirt survive.
#
# The poses are not tidily boxed either - rods and cast lines regularly
# cross into the neighbouring cell - so _sheet_frame() grows a pose out from
# the middle of its cell rather than cropping the cell out.
# ---------------------------------------------------------------------------
SHEET_NATIVE = 400   # the sheet's real resolution, before it was blown up
SHEET_CELL = 50      # one pose per 50x50 cell...
SHEET_GRID = SHEET_NATIVE // SHEET_CELL      # ...8 rows of 8 of them
SHEET_BLEED = 6      # how far a rod may lean sideways out of its cell
SHEET_UPSCALE = 2    # ~43px of art -> ~86px on screen, sized to the island

# Which cells of the sheet stand in for which way he is facing, in each of
# the things he does. A direction lists the drawings to step through, which
# is usually just the one; the sheet draws him left-facing only, so the
# right-hand half of every set is mirrored - which is how these sheets are
# normally meant to be used, and for the rod it has the happy side effect of
# keeping the rod in whichever hand is nearest the water.
#
#  (row, column, mirrored), counting cells from the top left of the sheet.

# Stood about with nothing in his hands. This is what he does by default:
# the rod only comes out when the player asks for it, so it is this set he
# waits, turns and watches the water in.
#
# The sheet has no side-on standing drawing - every profile in it is a
# stride - so east takes the tightest of them, legs almost together, which
# at a glance is a man stood on a pier rather than one frozen mid-step.
FISHERMAN_IDLE_POSES = {
    "south":        [(2, 4, False)],   # squared up to the camera, arms down
    "south-east":   [(0, 3, False)],   # half turned, boots together
    "east":         [(1, 3, False)],
    "north-east":   [(3, 2, False)],   # three-quarters away, pack to the fore
    "north":        [(3, 5, False)],   # facing off up the beach
    "north-west":   [(3, 2, True)],
    "west":         [(1, 3, True)],
    "south-west":   [(0, 3, True)],
}

# Stood fishing: rod out, watching the hook.
FISHERMAN_ROD_POSES = {
    "south":        [(4, 0, False)],   # facing the camera, rod tucked in
    "south-east":   [(4, 2, False)],   # half turned, wide stance
    "east":         [(5, 2, False)],   # rod swung out low, almost level
    "north-east":   [(5, 0, False)],   # rod raised, ready to cast
    "north":        [(4, 1, False)],   # facing away up the beach
    "north-west":   [(5, 0, True)],
    "west":         [(5, 2, True)],
    "south-west":   [(4, 2, True)],
}

# On the move, rod shouldered - nobody walks a pier holding a cast out in
# front of them. The two side views get a proper pair of strides, legs
# together and legs apart, alternated on the step; the sheet draws him
# square-on from the front and the back with both boots planted, so those
# directions have one drawing and lean on the hop instead.
FISHERMAN_WALK_POSES = {
    "south":        [(0, 2, False)],
    "south-east":   [(0, 3, False)],
    "east":         [(1, 2, False), (1, 6, False)],
    "north-east":   [(3, 2, False)],
    "north":        [(1, 1, False)],
    "north-west":   [(3, 2, True)],
    "west":         [(1, 2, True), (1, 6, True)],
    "south-west":   [(0, 3, True)],
}

# Mid-hop. One drawing, leaning into the leap, so it is simply turned round
# for the half of the compass he could be facing the other way.
FISHERMAN_JUMP_POSES = {
    "south":        [(6, 3, False)],
    "south-east":   [(6, 3, False)],
    "east":         [(6, 3, False)],
    "north-east":   [(6, 3, False)],
    "north":        [(6, 3, False)],
    "north-west":   [(6, 3, True)],
    "west":         [(6, 3, True)],
    "south-west":   [(6, 3, True)],
}

FISHERMAN_STANCES = {
    "idle": FISHERMAN_IDLE_POSES,
    "rod": FISHERMAN_ROD_POSES,
    "walk": FISHERMAN_WALK_POSES,
    "jump": FISHERMAN_JUMP_POSES,
}

# Poses that are not a facing direction at all, only ever shown head-on.
FISHERMAN_EXTRA_POSES = {
    "catch": (5, 4, False),   # his fish, held up by the gills for the camera
}


def key_checkerboard(path, native=(SHEET_NATIVE, SHEET_NATIVE)):
    """Read a sheet whose transparency was flattened onto a checkerboard,
    and give back an RGBA image with that transparency put back, resampled
    to `native`, the (width, height) the art was really drawn at.

    Both drawn sheets in this project arrived this way, on checkerboards of
    different greys, and the same three steps recover both."""
    image = Image.open(path).convert("RGB").resize(native, Image.LANCZOS)
    pixels = np.asarray(image).astype(np.int16)
    neutral = (pixels.max(axis=2) - pixels.min(axis=2)) <= 14
    lighter_than_the_outlines = pixels.mean(axis=2) >= 62
    background = flood_from(neutral & lighter_than_the_outlines,
                            border_seed(neutral.shape))
    alpha = np.where(background, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([np.asarray(image), alpha]))


def _sheet_frame(sheet, row, col, mirror=False, bleed=(SHEET_BLEED, SHEET_CELL)):
    """Lift one pose out of the keyed sheet, cropped to what it actually
    covers. None if the cell is empty.

    Grown outwards from the middle of the cell rather than cut out of it, so
    a rod leaning into the next cell comes along - but stopped at the cell's
    own borders plus `bleed`, (sideways, vertically), or one lifted pose
    drags its neighbour along behind it.

    The two axes get different room because the sheet is crowded along one
    of them only. Poses sit shoulder to shoulder in a row, close enough that
    a couple of rod tips touch the next pose's, so sideways has to stay
    tight. Down the sheet there is space, and a drawing is free to be two
    cells tall - the ladder is, and so is the leap, which loses its legs at
    anything less than a full cell of room."""
    pixels = np.asarray(sheet)
    top, left = row * SHEET_CELL, col * SHEET_CELL
    seed = np.zeros(pixels.shape[:2], dtype=bool)
    seed[top + 18:top + 33, left + 18:left + 33] = True   # his chest and arms
    sideways, vertically = bleed
    reachable = np.zeros(pixels.shape[:2], dtype=bool)
    reachable[max(top - vertically, 0):top + SHEET_CELL + vertically,
              max(left - sideways, 0):left + SHEET_CELL + sideways] = True
    body = flood_from((pixels[..., 3] > 0) & reachable, seed)
    if not body.any():
        return None

    rows, cols = np.nonzero(body)
    frame = pixels.copy()
    frame[..., 3] = np.where(body, frame[..., 3], 0)
    frame = frame[rows.min():rows.max() + 1, cols.min():cols.max() + 1]

    image = Image.fromarray(frame)
    return image.transpose(Image.FLIP_LEFT_RIGHT) if mirror else image


def _register_on_boots(image):
    """Pad the frame until his boots sit dead centre horizontally, and
    report how wide they are.

    Poses are cropped to their own contents, and the rod drags that
    bounding box up to eight pixels sideways depending on where it points.
    Hang every pose off the same point - the boots - and turning on the
    spot stops shuffling him about."""
    alpha = image.getchannel("A")
    bottom = alpha.getbbox()[3]
    runs = [run for row in range(max(0, bottom - 3), bottom)
            for run in _opaque_runs(alpha, row)]
    left = min(run[0] for run in runs)
    right = max(run[1] for run in runs)

    padding = int(round(abs(image.width - 1 - (left + right))))
    canvas = Image.new("RGBA", (image.width + padding, image.height), (0, 0, 0, 0))
    canvas.paste(image, (padding if left + right < image.width - 1 else 0, 0))
    return canvas, right - left + 1


def _rod_tip(image):
    """Offset from the frame's centre to the tip of the rod, y pointing up
    the way Arcade measures. In every rod pose the rod out-tops the straw
    hat, so the tip is the topmost row; on the rows where the hat reaches
    just as high it is the narrower of the runs - a rod is 1-3px across, a
    hat brim is 12+."""
    alpha = image.getchannel("A")
    top = alpha.getbbox()[1]
    left, right = min(_opaque_runs(alpha, top), key=lambda run: run[1] - run[0])
    return ((left + right) / 2 - (image.width - 1) / 2,
            (image.height - 1) / 2 - top)


def _pad_to_height(image, height):
    """Give a frame a fixed height with its boots still on the bottom row."""
    if image.height >= height:
        return image
    canvas = Image.new("RGBA", (image.width, height), (0, 0, 0, 0))
    canvas.paste(image, (0, height - image.height))
    return canvas


def _cache_texture(image, name):
    """Nearest-neighbour upscale, saved as a real PNG - Arcade loads from a
    file everywhere in this project - and handed back as a texture."""
    image = image.resize((image.width * SHEET_UPSCALE, image.height * SHEET_UPSCALE),
                         Image.NEAREST)
    cached = os.path.join(SCALED_DIR, f"{name}_x{SHEET_UPSCALE}.png")
    image.save(cached)
    return arcade.load_texture(cached)


# Screen-space unit vector each rotation is drawn facing (+y is up, the
# way Arcade's coordinates run, so "north" is away from the camera).
DIRECTION_VECTORS = {
    "east":       (1.0, 0.0),
    "north-east": (0.7071, 0.7071),
    "north":      (0.0, 1.0),
    "north-west": (-0.7071, 0.7071),
    "west":       (-1.0, 0.0),
    "south-west": (-0.7071, -0.7071),
    "south":      (0.0, -1.0),
    "south-east": (0.7071, -0.7071),
}


class Pose:
    """One drawing of a character, with the handful of measurements the game
    hangs off it: where the tip of his rod is, where his boots sit relative
    to the sprite's centre, and how wide a shadow they cast. They are kept
    per drawing rather than shared, because frames are cropped to their own
    contents and the rod alone changes a frame's width by a third.

    `frames` is usually one drawing. Where the art gives a matching pair of
    strides it is two, stepped through as he walks."""

    def __init__(self, frames, rod_anchor, boot_offset, foot_drop, shadow_width):
        self.frames = frames
        self.rod_anchor = rod_anchor
        self.boot_offset = boot_offset
        self.foot_drop = foot_drop
        self.shadow_width = shadow_width

    def texture(self, step):
        return self.frames[step % len(self.frames)]


class CharacterArt:
    """Everything drawn of one character: named stances, each an 8-way set
    of Poses - one for standing and fishing, one for walking, one for the
    hop - and the one-offs that are not a facing direction at all."""

    def __init__(self):
        self.stances = {}   # stance name -> {direction: Pose}
        self.extras = {}    # pose name -> Pose

    def add(self, stance, direction, pose):
        self.stances.setdefault(stance, {})[direction] = pose

    def stance(self, name):
        """The named stance, or whichever the character does have if it was
        never drawn one. Art with a single set still walks and hops - it just
        does both standing still, which is how the older export behaves."""
        return self.stances.get(name) or next(iter(self.stances.values()))

    @property
    def directions(self):
        return next(iter(self.stances.values())).keys()

    def __bool__(self):
        return bool(self.stances)


def load_fisherman_sheet(path, prefix):
    """Build one character's stances out of their pose sheet. Comes back
    empty if the sheet is missing, which is the caller's cue to fall back to
    the procedural stand-in.

    `prefix` names the cached cut-outs, so two characters drawn to the same
    layout do not write over each other in generated_assets/."""
    art = CharacterArt()
    if not os.path.isfile(path):
        return art
    sheet = key_checkerboard(path)

    # Cut every drawing he needs before sizing any of them, because they all
    # have to end up the same height as each other.
    cut = {}
    for stance, table in FISHERMAN_STANCES.items():
        for direction, cells in table.items():
            cut[stance, direction] = [_register_on_boots(_sheet_frame(sheet, *cell))
                                      for cell in cells]
    for name, cell in FISHERMAN_EXTRA_POSES.items():
        cut["extra", name] = [_register_on_boots(_sheet_frame(sheet, *cell))]

    # Pad every drawing out to the tallest of them, boots still on the bottom
    # row, so the drop from a frame's centre to the ground is the same in all
    # of them. Left as drawn, the 41-to-48-pixel spread would shift his feet
    # a step up or down the beach every time he turned, drew his rod or
    # landed a hop - enough, standing at the water's edge, to put himself in
    # the sea.
    tallest = max(frame.height for cell in cut.values() for frame, _ in cell)
    foot_drop = tallest * SHEET_UPSCALE / 2

    def build(key, name):
        frames = [_pad_to_height(frame, tallest) for frame, _ in cut[key]]
        boot_span = max(span for _, span in cut[key])
        rod_x, rod_y = _rod_tip(frames[0])
        textures = [_cache_texture(frame, f"{name}_{n}" if len(frames) > 1 else name)
                    for n, frame in enumerate(frames)]
        return Pose(textures,
                    (rod_x * SHEET_UPSCALE, rod_y * SHEET_UPSCALE),
                    0.0,   # registered on the boots, so they are centred already
                    foot_drop, boot_span * SHEET_UPSCALE * 1.6)

    for stance in FISHERMAN_STANCES:
        for direction in FISHERMAN_STANCES[stance]:
            art.add(stance, direction,
                    build((stance, direction), f"{prefix}_{stance}_{direction}"))
    for name in FISHERMAN_EXTRA_POSES:
        art.extras[name] = build(("extra", name), f"{prefix}_{name}")
    return art


def direction_from_vector(dx, dy, available, default="south"):
    """Pick whichever of the 8 rotations best matches a facing vector."""
    length = math.hypot(dx, dy)
    if length == 0 or not available:
        return default
    dx, dy = dx / length, dy / length
    return max(available,
               key=lambda d: dx * DIRECTION_VECTORS[d][0] + dy * DIRECTION_VECTORS[d][1])


class DirectionalCharacter(arcade.Sprite):
    """A character drawn from an 8-way pose set. It turns to whichever
    rotation best matches where it is walking or looking, changes stance for
    what it is doing - stood about empty-handed, standing with the rod out,
    walking, in the air mid-hop - and bobs so no stance feels frozen.

    base_x/base_y are where he actually stands; center_x/center_y are that
    plus the bob, so the bob never accumulates into his real position."""

    WALK_SPEED = 165     # pixels per second
    IDLE_BOB = 2.5       # slow breathing while standing still
    STEP_BOB = 5.0       # bouncier lilt while walking
    HOP_TIME = 0.55      # seconds from leaving the ground to landing
    HOP_HEIGHT = 34      # and how far up he gets

    def __init__(self, art, x, y, facing="south"):
        self.art = art
        self.facing = facing if facing in art.directions else next(iter(art.directions))
        self.held = None          # a stance or pose forced for held_timer seconds
        self.held_timer = self.held_length = 0.0
        self.rod_out = False      # whether the player has asked for the rod
        self.is_walking = False
        self.step = 0             # which drawing of the current pose is showing
        super().__init__(self.current.texture(0), center_x=x, center_y=y)
        self.base_x, self.base_y = x, y
        self.bob_phase = random.uniform(0, math.tau)

    # -- what is on screen right now -----------------------------------------
    @property
    def stance(self):
        """Stood about empty-handed unless he is doing something else. The
        rod is a thing he is handed rather than a thing he is born holding:
        a man permanently posed mid-cast looks like he is fishing even while
        he is stood in the dunes with his back to the sea."""
        if self.held and self.held not in self.art.extras:
            return self.held
        if self.is_walking:
            return "walk"
        return "rod" if self.rod_out else "idle"

    @property
    def current(self):
        """The Pose being drawn, whichever of the three ways it was chosen."""
        if self.held in self.art.extras:
            return self.art.extras[self.held]
        return self.art.stance(self.stance)[self.facing]

    @property
    def holding_rod(self):
        """Whether the drawing on screen actually has the rod in his hands.
        Empty-handed, walking and hopping it is not in the frame at all, so
        there is nothing to hang a fishing line off.

        Asked of the resolved stance rather than the name, so art drawn with
        only one stance - the older 48x48 export, which has him holding the
        rod in every direction - still gets its line."""
        if self.held in self.art.extras:
            return False
        return self.art.stance(self.stance) is self.art.stance("rod")

    def _refresh(self):
        self.texture = self.current.texture(self.step)

    # -- turning, holding a pose, standing -----------------------------------
    def face(self, direction):
        if direction in self.art.directions and direction != self.facing:
            self.facing = direction
            self._refresh()

    def hold(self, name, seconds):
        """Force a stance or a one-off pose for a beat, whatever else he is
        doing: the hop, or the drawing of him holding his catch up by the
        gills. Ignored if he is already holding one."""
        if not self.held:
            self.held, self.held_timer, self.held_length = name, seconds, seconds
            self._refresh()

    def jump(self):
        self.hold("jump", self.HOP_TIME)

    def carry_rod(self, out):
        """Put the rod in his hands, or stow it. Returns what changed to,
        so a caller can say so."""
        if self.rod_out != out:
            self.rod_out = out
            self._refresh()
        return self.rod_out

    def place_feet(self, x, y):
        """Stand him with his boots on (x, y) rather than his middle."""
        self.base_x = x - self.current.boot_offset
        self.base_y = y + self.current.foot_drop

    # -- moving ---------------------------------------------------------------
    def walk(self, dx, dy, dt, can_stand=None):
        """Move along an input vector, turning to face where he is going.
        `can_stand(x, y)` says whether his boots may land on a spot.
        Returns True if he actually moved this frame."""
        self.is_walking = not (dx == 0 and dy == 0)
        if not self.is_walking:
            return False
        # Normalise, or holding W+D would be ~1.4x faster than W alone.
        length = math.hypot(dx, dy)
        dx, dy = dx / length, dy / length
        self.face(direction_from_vector(dx, dy, self.art.directions, self.facing))

        # The whole step first, then one axis at a time: walking into the
        # shoreline at an angle should slide him along it, not stop him dead.
        step = self.WALK_SPEED * dt
        for step_x, step_y in ((dx * step, dy * step), (dx * step, 0), (0, dy * step)):
            if (step_x or step_y) and self._step(step_x, step_y, can_stand):
                return True
        return False

    def _step(self, step_x, step_y, can_stand):
        x, y = self.base_x + step_x, self.base_y + step_y
        if can_stand and not can_stand(x + self.current.boot_offset,
                                       y - self.current.foot_drop):
            return False
        self.base_x, self.base_y = x, y
        return True

    def update_animation(self, dt):
        """Where the art gives two strides they alternate on the step; where
        it gives one, the bob does the work - a quick lilt while walking
        (abs(sin) never dips below the ground line), a slow sway standing."""
        if self.held:
            self.held_timer -= dt
            if self.held_timer <= 0:
                self.held = None

        if self.is_walking:
            self.bob_phase += dt * 11.0
            lift = abs(math.sin(self.bob_phase)) * self.STEP_BOB
        else:
            self.bob_phase += dt * 2.4
            lift = math.sin(self.bob_phase) * self.IDLE_BOB
        # A stride per half-bob, so a swapped leg lands with the lilt.
        self.step = int(self.bob_phase / math.pi)

        if self.held == "jump":
            # A plain parabola from the ground and back to it, which beats
            # the walking lilt for as long as he is off the ground.
            through = 1.0 - max(self.held_timer, 0.0) / self.held_length
            lift = 4.0 * self.HOP_HEIGHT * through * (1.0 - through)

        self._refresh()
        self.center_x = self.base_x
        self.center_y = self.base_y + lift

    # -- where the game hangs things off him ---------------------------------
    @property
    def feet(self):
        """Screen position of the ground under his boots. Read off base_y,
        not center_y, so it stays put while a bob or a hop lifts him."""
        return (self.base_x + self.current.boot_offset,
                self.base_y - self.current.foot_drop)

    def draw_shadow(self):
        """A shadow pinned to the ground while he moves above it. Without
        one the hop reads as floating rather than jumping, and there is no
        cue for how far down the beach he is standing. It tightens and fades
        the higher he gets, which is what sells the height."""
        x, y = self.feet
        height = max(self.center_y - self.base_y, 0.0)
        close = 1.0 - min(height / (self.HOP_HEIGHT * 1.6), 0.55)
        arcade.draw_ellipse_filled(x, y + 3, self.current.shadow_width * close,
                                   12 * close, (30, 45, 55, int(85 * close)))

    @property
    def rod_tip(self):
        """Where the rod he is holding ends for the current pose - the anchor
        point for the fishing line."""
        anchor_x, anchor_y = self.current.rod_anchor
        return (self.center_x + anchor_x, self.center_y + anchor_y)


# ---------------------------------------------------------------------------
# Stardew-inspired color palette (warm, cozy, saturated - original colors,
# not copied from any specific game asset)
# ---------------------------------------------------------------------------
SKY_TOP = (46, 62, 110)        # dusky blue
SKY_BOTTOM = (255, 200, 130)   # warm horizon glow
GRASS_LIGHT = (139, 191, 79)
GRASS_DARK = (109, 163, 60)
WOOD = (120, 79, 48)
WOOD_DARK = (85, 55, 33)


def draw_gradient_sky(bands=8, top_y=SCREEN_HEIGHT, bottom_y=380):
    """Cheap vertical gradient using stacked bands - gives the warm
    dusk-sky look without needing a gradient texture asset."""
    band_height = (top_y - bottom_y) / bands
    for i in range(bands):
        t = i / (bands - 1)
        color = tuple(int(SKY_TOP[c] + (SKY_BOTTOM[c] - SKY_TOP[c]) * t) for c in range(3))
        y0 = bottom_y + i * band_height
        y1 = y0 + band_height + 1
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, y0, y1, color)


_GROUND = {}


def draw_dithered_ground(top_y=380, color_a=GRASS_LIGHT, color_b=GRASS_DARK, block=20):
    """Checkerboard-ish dithered ground - mimics a chunky pixel-art
    grass/dirt texture without loading a tile image.

    Baked once and blitted, not drawn square by square. Honestly drawn it
    is nearly a thousand separate rectangles a frame, which cost more on
    its own than everything else in the game put together; and since it
    never changes there is nothing to redraw. Built the same way as every
    other sprite here: a pixel grid through Pillow, upscaled with nearest
    neighbour, cached as a real PNG."""
    key = (top_y, color_a, color_b, block)
    if key not in _GROUND:
        cols = SCREEN_WIDTH // block + 1
        rows = int(top_y) // block + 1
        grid = ["".join("B" if (row + col) % 2 == 0 else "A" for col in range(cols))
                # Pillow counts rows down the image and Arcade counts them up
                # the window, so the grid is laid out bottom row first.
                for row in reversed(range(rows))]
        texture = build_texture(f"ground_{int(top_y)}_{block}", grid,
                                {"A": color_a + (255,), "B": color_b + (255,)},
                                scale=block)
        sprites = arcade.SpriteList()
        sprites.append(make_sprite(texture, texture.width / 2, texture.height / 2))
        _GROUND[key] = sprites
    _GROUND[key].draw()


def draw_sun(x=820, y=520, radius=44):
    arcade.draw_circle_filled(x, y, radius, (255, 214, 120))
    arcade.draw_circle_filled(x, y, radius * 0.7, (255, 232, 170))


def draw_cloud(x, y):
    arcade.draw_circle_filled(x, y, 18, (255, 255, 255, 230))
    arcade.draw_circle_filled(x + 20, y + 6, 14, (255, 255, 255, 230))
    arcade.draw_circle_filled(x - 20, y + 4, 12, (255, 255, 255, 230))


def draw_wood_sign(x, y, w=180, h=50):
    arcade.draw_lrbt_rectangle_filled(x - w / 2, x + w / 2, y - h / 2, y + h / 2, WOOD)
    arcade.draw_lrbt_rectangle_outline(x - w / 2, x + w / 2, y - h / 2, y + h / 2, WOOD_DARK, 4)


def draw_scene_title(title):
    """The hanging sign every scene wears, drawn on its own so a scene with
    its own background (the island) still gets the same header."""
    draw_wood_sign(SCREEN_WIDTH / 2, SCREEN_HEIGHT - 35, w=360, h=50)
    arcade.draw_text(title, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 50,
                      (255, 250, 230), font_size=20, anchor_x="center", bold=True)


def draw_readable_text(text, x, y, color, font_size=14, anchor_x="left"):
    """Text with a dark drop shadow behind it, for the labels that sit over
    the island's own artwork instead of over a flat painted backdrop."""
    arcade.draw_text(text, x + 2, y - 2, (18, 26, 32, 190), font_size=font_size,
                      anchor_x=anchor_x, bold=True)
    arcade.draw_text(text, x, y, color, font_size=font_size,
                      anchor_x=anchor_x, bold=True)


def draw_footer(text):
    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, 30, (30, 24, 20, 200))
    arcade.draw_text(text, 20, 8, (255, 250, 230), font_size=12)


class DialogueBox:
    """A message and a short list of answers, in the manner of the handheld
    monster-catching games: the words in a panel across the bottom of the
    screen, the choices in a smaller panel above its right-hand end, picked
    with the mouse or with the keyboard.

    It is deliberately modal. A scene showing one should hand it every click
    and key press and do nothing else with them, which is what stops the
    player wandering off in the middle of being asked a question.

    `on_choose` is called with the chosen label, or with None if the player
    backed out with escape or a right-click. It is called last, after the
    box has finished with itself, so an answer is free to ask the next
    question."""

    LEFT, RIGHT = 34, SCREEN_WIDTH - 34
    BOTTOM, TOP = 44, 152        # clear of the footer strip at the very bottom
    OPTION_WIDTH = 210
    OPTION_HEIGHT = 34
    PAPER = (250, 246, 232)
    SHADE = (214, 202, 176)      # the paper's own shadow, under the top edge
    INK = (52, 40, 32)
    PICKED = (247, 214, 138)

    UP_KEYS = (arcade.key.UP, arcade.key.W)
    DOWN_KEYS = (arcade.key.DOWN, arcade.key.S)
    # Enter and not space: space is the hop out on the island, and a key
    # that hops in one place and answers a question in another is a key the
    # player has to think about.
    TAKE_KEYS = (arcade.key.ENTER, arcade.key.RETURN)
    DROP_KEYS = (arcade.key.ESCAPE,)

    def __init__(self, text, options, on_choose):
        self.text = text
        self.options = list(options)
        self.on_choose = on_choose
        self.picked = 0

    # -- where everything sits ------------------------------------------------
    def _row(self, index):
        """left, bottom, right, top of one answer. Counted down from the top
        of the menu, so the first answer is the top one - reading order."""
        right = self.RIGHT
        top = self.TOP + 12 + self.OPTION_HEIGHT * (len(self.options) - index)
        return (right - self.OPTION_WIDTH, top - self.OPTION_HEIGHT, right, top)

    def _row_at(self, x, y):
        for index in range(len(self.options)):
            left, bottom, right, top = self._row(index)
            if left <= x <= right and bottom <= y <= top:
                return index
        return None

    # -- drawing --------------------------------------------------------------
    @staticmethod
    def _panel(left, bottom, right, top):
        """Paper with a wooden frame round it, matching the signage."""
        arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, WOOD)
        arcade.draw_lrbt_rectangle_outline(left - 6, right + 6, bottom - 6, top + 6,
                                           WOOD_DARK, 3)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, DialogueBox.PAPER)
        arcade.draw_lrbt_rectangle_filled(left, right, top - 4, top, DialogueBox.SHADE)

    def draw(self):
        self._panel(self.LEFT, self.BOTTOM, self.RIGHT, self.TOP)
        arcade.draw_text(self.text, self.LEFT + 26, self.TOP - 44, self.INK,
                          font_size=17, width=self.RIGHT - self.LEFT - 52,
                          multiline=True)

        if not self.options:
            return
        menu = (self._row(len(self.options) - 1)[1], self._row(0)[3])
        self._panel(self.RIGHT - self.OPTION_WIDTH, menu[0], self.RIGHT, menu[1])
        for index, label in enumerate(self.options):
            left, bottom, right, top = self._row(index)
            middle = (bottom + top) / 2
            if index == self.picked:
                arcade.draw_lrbt_rectangle_filled(left + 3, right - 3,
                                                  bottom + 2, top - 2, self.PICKED)
                # A pointer as well as the highlight: on a warm palette the
                # highlight alone is easy to lose against the paper.
                arcade.draw_triangle_filled(left + 14, middle + 7, left + 14, middle - 7,
                                            left + 25, middle, self.INK)
            arcade.draw_text(label, left + 34, middle, self.INK, font_size=16,
                              anchor_y="center")

    # -- answering it ---------------------------------------------------------
    def choose(self, index):
        """Answer with one of the options, or with None to back out.

        The one place every answer passes through, mouse or keyboard, which
        is why the click lives here rather than in each handler - there is
        no way to answer a box and miss it. It is played before the answer
        is handed over, because handing it over often changes the scene."""
        get_click_sound().play()
        label = None if index is None else self.options[index]
        self.on_choose(label)

    def on_mouse_motion(self, x, y):
        row = self._row_at(x, y)
        if row is not None:
            self.picked = row

    def on_mouse_press(self, x, y, button):
        if button == arcade.MOUSE_BUTTON_RIGHT:
            self.choose(None)
            return
        row = self._row_at(x, y)
        # A click anywhere else is ignored rather than taken as the
        # highlighted answer: a stray click should not decide anything.
        if row is not None:
            self.picked = row
            self.choose(row)

    def on_key_press(self, key):
        if not self.options:
            # A box with nothing to answer is dismissed by any of the keys
            # that would have answered it.
            if key in self.TAKE_KEYS or key in self.DROP_KEYS:
                self.choose(None)
        elif key in self.UP_KEYS:
            self.picked = (self.picked - 1) % len(self.options)
        elif key in self.DOWN_KEYS:
            self.picked = (self.picked + 1) % len(self.options)
        elif key in self.TAKE_KEYS:
            self.choose(self.picked)
        elif key in self.DROP_KEYS:
            self.choose(None)


class Menu:
    """A column of buttons in the same wood and paper as the message boxes,
    worked with the mouse or the keyboard.

    It answers by handing back the label chosen rather than by calling
    back, because the screens that use one have nothing to do between
    asking and acting - `chosen = menu.on_mouse_press(x, y)` reads as the
    question it is."""

    HEIGHT = 54
    GAP = 14
    PAPER = DialogueBox.PAPER
    SHADE = DialogueBox.SHADE
    INK = DialogueBox.INK
    PICKED = DialogueBox.PICKED

    UP_KEYS = (arcade.key.UP, arcade.key.W)
    DOWN_KEYS = (arcade.key.DOWN, arcade.key.S)
    TAKE_KEYS = (arcade.key.ENTER, arcade.key.RETURN)

    def __init__(self, labels, centre_x=SCREEN_WIDTH / 2, top=None, width=340):
        self.labels = list(labels)
        self.centre_x = centre_x
        self.width = width
        self.top = SCREEN_HEIGHT / 2 if top is None else top
        self.picked = 0

    @property
    def bottom(self):
        return self.top - len(self.labels) * (self.HEIGHT + self.GAP) + self.GAP

    def _row(self, index):
        top = self.top - index * (self.HEIGHT + self.GAP)
        return (self.centre_x - self.width / 2, top - self.HEIGHT,
                self.centre_x + self.width / 2, top)

    def _row_at(self, x, y):
        for index in range(len(self.labels)):
            left, bottom, right, top = self._row(index)
            if left <= x <= right and bottom <= y <= top:
                return index
        return None

    def draw(self):
        for index, label in enumerate(self.labels):
            left, bottom, right, top = self._row(index)
            picked = index == self.picked
            arcade.draw_lrbt_rectangle_filled(left - 5, right + 5, bottom - 5, top + 5,
                                              WOOD)
            arcade.draw_lrbt_rectangle_outline(left - 5, right + 5, bottom - 5, top + 5,
                                               WOOD_DARK, 3)
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top,
                                              self.PICKED if picked else self.PAPER)
            if not picked:
                arcade.draw_lrbt_rectangle_filled(left, right, top - 4, top, self.SHADE)
            middle = (bottom + top) / 2
            if picked:
                # A pointer as well as the highlight, exactly as the message
                # boxes do it - on warm paper the highlight alone is faint.
                arcade.draw_triangle_filled(left + 18, middle + 8, left + 18, middle - 8,
                                            left + 31, middle, self.INK)
            arcade.draw_text(label, self.centre_x, middle, self.INK, font_size=19,
                              anchor_x="center", anchor_y="center", bold=picked)

    def on_mouse_motion(self, x, y):
        row = self._row_at(x, y)
        if row is not None:
            self.picked = row

    def on_mouse_press(self, x, y):
        """The label clicked, or None if the click missed every button."""
        row = self._row_at(x, y)
        if row is None:
            return None
        self.picked = row
        get_click_sound().play()
        return self.labels[row]

    def on_key_press(self, key):
        """The label taken, or None if the key only moved the highlight."""
        if key in self.UP_KEYS:
            self.picked = (self.picked - 1) % len(self.labels)
        elif key in self.DOWN_KEYS:
            self.picked = (self.picked + 1) % len(self.labels)
        elif key in self.TAKE_KEYS:
            get_click_sound().play()
            return self.labels[self.picked]
        return None


def draw_menu_backdrop(elapsed=0.0, dim=140):
    """The island itself behind a menu, dimmed until text sits comfortably
    on it. Better than a flat colour: the game shows the player where they
    are going before they have pressed anything, and it costs nothing -
    that painting is already loaded and cropped for the scene itself."""
    island = get_island_backdrop()
    if island:
        island.draw(elapsed)
    else:
        draw_gradient_sky()
        draw_sun()
        draw_cloud(220, 540)
        draw_dithered_ground()
    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                      (10, 18, 26, dim))


# ---------------------------------------------------------------------------
# Pixel-grid art definitions (each is an original, simple chunky design)
# ---------------------------------------------------------------------------
def texture_fish(scale=3, mirrored=False):
    """The stand-in fish, used only if fish/fish.jpeg is missing. Drawn
    smaller than the default TEX_SCALE: on the island map a fish has to read
    as a fish next to an 86px fisherman, not as a whale."""
    g = [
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
    # Warm gold rather than the blue it used to be: on the island's cyan sea
    # a blue fish reads as a smudge, and a shoal you cannot see is a shoal
    # you cannot click.
    p = {"B": (250, 186, 84, 255), "D": (176, 96, 42, 255),
         "W": (255, 255, 255, 255), "K": (25, 25, 25, 255)}
    if mirrored:
        g = [row[::-1] for row in g]
    return build_texture(f"fish{'_west' if mirrored else ''}_x{scale}", g, p,
                         scale=scale)


def texture_wave_crest(length):
    """One short white swell, three pixels tall, drawn by walking a sine
    along its length. The island's own artwork paints squiggles exactly like
    these into its water, so a moving one sits in the sea as if it had
    always been there - and generating it beats hand-typing a grid per size,
    since the only difference between the sizes is how long the wave is."""
    rows = [["."] * length for _ in range(3)]
    for x in range(length):
        rows[1 - round(math.sin(x / length * math.tau * 1.5))][x] = "W"
    return build_texture(f"wave_crest_{length}", ["".join(row) for row in rows],
                         {"W": (245, 253, 255, 255)}, scale=3)


def texture_fisherman_fallback():
    """Stand-in used only when neither the pose sheet nor the older export
    is there, so the game never hard-fails on a missing asset. Straw hat,
    blue shirt, rubber boots - the same silhouette as the drawn art, just
    far simpler."""
    g = [
        "...HHHH...",
        "..HHHHHH..",
        "HHHHHHHHHH",
        "...SSSS...",
        "...KSSK...",
        "...SSSS...",
        "..BBBBBB..",
        ".BBBBBBBB.",
        ".BBBBBBBB.",
        "..BBBBBB..",
        "..DD..DD..",
        "..DD..DD..",
        "..TT..TT..",
        "..TTT.TTT.",
    ]
    p = {"H": (222, 190, 120, 255), "S": (235, 195, 160, 255),
         "K": (35, 30, 28, 255), "B": (86, 132, 178, 255),
         "D": (150, 120, 85, 255), "T": (70, 55, 45, 255)}
    return build_texture("fisherman_fallback", g, p, scale=9)


_FISHERMAN_ART = {}


def get_fisherman_art(which=DEFAULT_FISHERMAN):
    """Load one character's 8 rotations once and reuse them - FishingScene
    is rebuilt every in-game day, and re-keying a sheet each time would be
    wasted work. Kept per character, since the player may go back to the
    title and pick the other one. The drawn sheet if it is there, the
    stand-in if not."""
    if which not in _FISHERMAN_ART:
        _, path = FISHERMEN.get(which, FISHERMEN[DEFAULT_FISHERMAN])
        art = load_fisherman_sheet(path, which)
        if not art:
            print(f"{os.path.relpath(path, PROJECT_DIR)} not found - "
                  "using the procedural stand-in.")
            texture = texture_fisherman_fallback()
            stand_in = Pose([texture], (0.0, texture.height * 0.4), 0.0,
                            texture.height / 2, texture.width * 0.40)
            for direction in DIRECTION_VECTORS:
                art.add("rod", direction, stand_in)
        _FISHERMAN_ART[which] = art
    return _FISHERMAN_ART[which]


# ---------------------------------------------------------------------------
# The shoal - fish/fish.jpeg
#
# Nine species drawn in a labelled 3x3 grid, flattened onto a checkerboard by
# the same JPEG export as the fisherman's sheet, so key_checkerboard() gets
# the transparency back the same way.
#
# The cutting is different though. These cells are captioned and ruled off
# from each other, and neither the caption nor the rule is anything colour
# can tell from the fish - the mackerel is the same grey as the lettering.
# What tells them apart is shape: a fish is one big blob, a letter is a
# speck, a rule is a line one pixel thick. So each cell is broken into its
# separate blobs and the ones that are not fish-shaped are dropped.
# ---------------------------------------------------------------------------
FISH_SHEET_NATIVE = (320, 176)   # the sheet's real resolution, before scaling
FISH_SHEET_GRID = (3, 3)         # columns, rows
FISH_SHEET_INSET = 3             # trims each cell's own ruled border off

# The sheet draws every fish about as long as the fisherman is tall, because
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

# Reading order across the sheet, for naming the cached cut-outs.
FISH_SPECIES = ("stingray", "lionfish", "brown_grouper",
                "blue_tang", "neon_tetra_school", "yellow_tang",
                "tuna", "salmon", "mackerel")

# ---------------------------------------------------------------------------
# The mythical ones
#
# Any species can turn up wearing a rainbow, rarely. It is the same drawing
# with a band of colour sliding across it - not a tenth fish to draw - so
# every species has a mythical form for free, and the sheet never has to
# grow to add one.
#
# The band is three cosines a third of a cycle apart, one per colour
# channel, screened over the fish's own colours and masked to its own
# shape. Screened rather than painted over, so the shading underneath still
# shows through and it reads as a sheen on a fish rather than a fish-shaped
# rainbow.
# ---------------------------------------------------------------------------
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
                # first. A file is the easiest thing to look at when a
                # sprite comes out wrong, but these are one effect rather
                # than art, there are a hundred and forty of them, and
                # written out they cost forty milliseconds a species -
                # long enough to drop a frame at the one moment it must
                # not, which is a mythical fish appearing.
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
        if blob.sum() < FISH_MIN_AREA or thickness < FISH_MIN_THICKNESS or caption:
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
    if scale >= 1:
        sized = cut.resize(size, Image.NEAREST)
    else:
        sized = cut.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    cached = os.path.join(SCALED_DIR, f"fish_{name}.png")
    sized.save(cached)
    return arcade.load_texture(cached)


def load_fish_sheet():
    """Every species on the sheet, each ready to swim either way. Comes back
    empty if the sheet is missing, which is the caller's cue to fall back to
    the procedural fish."""
    if not os.path.isfile(FISH_SHEET):
        return []
    sheet = key_checkerboard(FISH_SHEET, FISH_SHEET_NATIVE)
    opaque = np.asarray(sheet)[..., 3] > 0
    columns, rows = FISH_SHEET_GRID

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


_FISH_ART = None


def get_fish_art():
    """Load the shoal once and reuse it - FishingScene is rebuilt every
    in-game day, and re-keying the sheet each time would be wasted work."""
    global _FISH_ART
    if _FISH_ART is None:
        shoal = load_fish_sheet()
        if not shoal:
            print(f"{os.path.relpath(FISH_SHEET, PROJECT_DIR)} not found - "
                  "using the procedural fish.")
            shoal = [FishArt("fish", texture_fish(), texture_fish(mirrored=True),
                             texture_fish(scale=3 * FISH_CATCH_SCALE, mirrored=True))]
        _FISH_ART = shoal
    return _FISH_ART


# ---------------------------------------------------------------------------
# Sea waves, half one
#
# Swells that surface somewhere out at sea, run with the current for a few
# seconds and sink again. Everything lives in one SpriteList, so the whole
# effect costs a single draw call however many crests are running.
#
# The other half of the sea's movement - foam rolling up onto the sand - is
# IslandBackdrop's job further down, because it needs to know where the
# shoreline is and this does not.
# ---------------------------------------------------------------------------
class WaveCrests:
    COUNT = 30
    LIFETIME = (2.0, 4.5)        # seconds from surfacing to gone
    DRIFT = (14.0, 30.0)         # pixels per second
    CURRENT = math.radians(6)    # which way the swell runs, off due east
    SPREAD = math.radians(26)    # how far one crest may wander off it
    PEAK_ALPHA = 165

    def __init__(self, sea_point):
        self.sea_point = sea_point   # called for somewhere to surface
        self.textures = [texture_wave_crest(length) for length in (10, 14, 18)]
        self.sprites = arcade.SpriteList()
        for _ in range(self.COUNT):
            crest = make_sprite(self.textures[0], 0, 0)
            self.sprites.append(crest)
            # Start each one part-way through its life, or all thirty would
            # swell and fade together like a heartbeat.
            self._surface(crest, phase=random.random())

    def _surface(self, crest, phase=0.0):
        crest.texture = random.choice(self.textures)
        crest.center_x, crest.center_y = self.sea_point()
        heading = self.CURRENT + random.uniform(-self.SPREAD, self.SPREAD)
        speed = random.uniform(*self.DRIFT)
        crest.drift_x = math.cos(heading) * speed
        crest.drift_y = math.sin(heading) * speed
        crest.life = random.uniform(*self.LIFETIME)
        crest.age = phase * crest.life

    def update(self, dt):
        for crest in self.sprites:
            crest.age += dt
            if crest.age >= crest.life:
                self._surface(crest)
                continue
            crest.center_x += crest.drift_x * dt
            crest.center_y += crest.drift_y * dt
            # One smooth rise and fall across its whole life, so crests swell
            # up out of the water and sink back rather than blinking on.
            crest.alpha = max(0, int(self.PEAK_ALPHA *
                                     math.sin(math.pi * crest.age / crest.life)))

    def draw(self):
        self.sprites.draw()


# ---------------------------------------------------------------------------
# The fishing scene's island - background/island.jpeg
#
# A top-down map, drawn behind the whole scene. It is not just wallpaper:
# the scene asks it where the sea is (so a cast lands in water and the fish
# stay in it) and where there is dry land (so he walks the beach and the
# pier instead of strolling out to sea). Both answers are read straight out
# of the picture, so the shoreline the player sees IS the shoreline the game
# enforces, right down to the little lagoon on the west shore.
# ---------------------------------------------------------------------------
class IslandBackdrop:

    # Dry land the picture shows as standing on, but which he has no
    # business walking over: the house and its fenced garden, the boat shed
    # and its dock, the moored boat, the tide pool and the rocks ringing it,
    # and the rocks standing offshore. Left, top, right, bottom in screen
    # pixels with y measured DOWNWARDS, which is how they were read off the
    # picture - and they describe this picture only.
    OBSTACLES = (
        (565, 0, 922, 266),     # thatched house and its fenced garden
        (735, 288, 960, 466),   # boat shed, its crane and the dock beneath
        (672, 452, 960, 620),   # the moored fishing boat
        (200, 424, 684, 620),   # the tide pool and the rocks around it
        (608, 372, 748, 472),   # the rock spur running out towards the shed
        (268, 0, 432, 118),     # rocks standing out of the water, north-west
        (893, 0, 960, 124),     # rocks standing out of the water, north-east
    )

    # Out on the pier between its two rails, which is where the walkable
    # area is grown from as well - anything the obstacles cut off from here
    # (a stray rock, the far side of the house) drops out of the map on its
    # own, without needing a rectangle of its own.
    START = (150, 315)

    # Sea waves, half two: foam rolling up onto the sand. Three soft bands
    # of foam sitting at three depths in the shallows, brought up and down
    # a third of a cycle apart so the bright one travels shorewards. They
    # follow every inlet and every offshore rock exactly, because they are
    # cut from the same shoreline the rest of the scene is measured against.
    SURF_REACH = 15    # how far out from the sand the shallows run, in px
    SURF_BANDS = 3
    SURF_FEATHER = 6   # how far either side of its depth a band fades out
    SURF_SPEED = 1.5   # radians per second - roughly a wave every four
    SURF_LAG = math.tau / 3   # each band a third of a cycle behind the last
    SURF_ALPHA = 92    # how white the foam goes at the top of its swell

    def __init__(self):
        image = Image.open(FISHING_BACKGROUND).convert("RGB")
        # Cover the window rather than fit it: the map is wider than 960x620,
        # and the strips this trims off the sides are open sea.
        zoom = max(SCREEN_WIDTH / image.width, SCREEN_HEIGHT / image.height)
        image = image.resize((round(image.width * zoom), round(image.height * zoom)),
                             Image.LANCZOS)
        left = (image.width - SCREEN_WIDTH) // 2
        top = (image.height - SCREEN_HEIGHT) // 2
        view = image.crop((left, top, left + SCREEN_WIDTH, top + SCREEN_HEIGHT))

        path = os.path.join(GENERATED_DIR, "fishing_island.png")
        view.save(path)
        self.sprites = arcade.SpriteList()
        self.sprites.append(make_sprite(arcade.load_texture(path),
                                        SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))

        pixels = np.asarray(view).astype(np.int16)
        red, _, blue = pixels[..., 0], pixels[..., 1], pixels[..., 2]
        # Everything wet: the blue of the sea, plus the white surf breaking
        # along the shore, which is blue nowhere but is certainly not beach.
        # Then keep only what joins up with the edge of the map, which is
        # what stops the tide pool up on the beach - the same blue, but
        # landlocked - from counting as sea.
        wet = flood_from((blue > red + 45) & (blue > 110)
                         | (pixels.min(axis=2) > 200),
                         border_seed(red.shape))
        # Castable water is the sea pulled back from everything it touches,
        # so a cast lands in open water rather than in the surf at his feet
        # or in the crack between two planks of the pier.
        self.sea = shrink_by(wet, 5)
        self._sea_rows, self._sea_cols = np.nonzero(self.sea)

        # How far every pixel of the shallows sits from the sand, peeled off
        # the shoreline a ring at a time. Bands cut straight out of a mask
        # came out as hard-edged stripes lying on the water; measuring the
        # depth first lets each one fade in and out of the sea instead.
        # Measured a feather's width further out than the outermost band
        # sits, or that band would be cut off mid-fade and leave a hard line
        # ruled across the water.
        shallows = self.SURF_REACH + self.SURF_FEATHER
        depth = np.full(wet.shape, shallows * 4, dtype=np.int16)
        ring = wet
        for step in range(shallows):
            inner = shrink_by(ring, 1)
            depth[ring & ~inner] = step
            ring = inner
        self.surf = arcade.SpriteList()
        for band in range(self.SURF_BANDS):
            sits_at = (band + 0.5) * self.SURF_REACH / self.SURF_BANDS
            self.surf.append(self._foam_sprite(depth, sits_at, band))

        standing = ~wet
        for x0, y0, x1, y1 in self.OBSTACLES:
            standing[y0:y1, x0:x1] = False
        start = np.zeros(standing.shape, dtype=bool)
        start[self._row(self.START[1]), self._col(self.START[0])] = True
        self.land = flood_from(standing, start)

    @classmethod
    def _foam_sprite(cls, depth, sits_at, index):
        """One band of foam as a full-screen sprite: whitest where the water
        is `sits_at` pixels off the sand, fading away over SURF_FEATHER
        pixels either side of that and clear everywhere else.

        The whole band is drawn at once and swelled by the sprite's own
        alpha, so animating the surf costs one number a frame rather than a
        mask recomputed pixel by pixel."""
        off_centre = np.clip(np.abs(depth - sits_at) / cls.SURF_FEATHER, 0.0, 1.0)
        foam = np.zeros(depth.shape + (4,), dtype=np.uint8)
        foam[..., :3] = (243, 253, 255)
        foam[..., 3] = (127.5 * (1.0 + np.cos(off_centre * math.pi))).astype(np.uint8)
        path = os.path.join(GENERATED_DIR, f"fishing_surf_{index}.png")
        Image.fromarray(foam).save(path)
        return make_sprite(arcade.load_texture(path),
                           SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

    @staticmethod
    def _row(y):
        """Arcade counts y up from the bottom, images count rows down."""
        return min(max(int(SCREEN_HEIGHT - 1 - y), 0), SCREEN_HEIGHT - 1)

    @staticmethod
    def _col(x):
        return min(max(int(x), 0), SCREEN_WIDTH - 1)

    def _on(self, mask, x, y):
        if not (0 <= x < SCREEN_WIDTH and 0 <= y < SCREEN_HEIGHT):
            return False
        return bool(mask[self._row(y), self._col(x)])

    def is_sea(self, x, y):
        return self._on(self.sea, x, y)

    def is_land(self, x, y):
        return self._on(self.land, x, y)

    def nearest_sea(self, x, y):
        """The closest patch of open water to a point, searched outwards in
        rings. Used to keep the hook honest when he walks the line inland or
        aims at the beach."""
        for radius in range(12, 420, 8):
            for step in range(24):
                angle = math.tau * step / 24
                sea_x = x + math.cos(angle) * radius
                sea_y = y + math.sin(angle) * radius
                if self.is_sea(sea_x, sea_y):
                    return sea_x, sea_y
        return x, y

    def random_sea_point(self):
        index = random.randrange(len(self._sea_rows))
        return (float(self._sea_cols[index]),
                float(SCREEN_HEIGHT - 1 - self._sea_rows[index]))

    def draw(self, elapsed=0.0):
        self.sprites.draw()
        for index, band in enumerate(self.surf):
            # The band furthest out crests first and each one inside it
            # follows a third of a cycle later, which is what turns three
            # bands breathing on the spot into a swell running up the sand.
            swell = math.sin(elapsed * self.SURF_SPEED + index * self.SURF_LAG)
            band.alpha = int(self.SURF_ALPHA * (0.5 + 0.5 * swell))
        self.surf.draw()


_ISLAND_BACKDROP = None


def get_island_backdrop():
    """Read the island once per run. Returns None if the file is missing,
    which sends FishingScene back to the painted backdrop."""
    global _ISLAND_BACKDROP
    if _ISLAND_BACKDROP is None:
        if not os.path.isfile(FISHING_BACKGROUND):
            print(f"{os.path.relpath(FISHING_BACKGROUND, PROJECT_DIR)} not found - "
                  "using the painted backdrop.")
            return None
        _ISLAND_BACKDROP = IslandBackdrop()
    return _ISLAND_BACKDROP


def cover_the_window(path, cached_as):
    """A painting scaled up until it covers the window and cropped to it,
    saved as a real PNG and handed back as a texture.

    Cover rather than fit: a picture drawn to a different shape than the
    window either loses a strip off its sides or gains a band of nothing
    along the top, and losing the strip is much the lesser of the two."""
    image = Image.open(path).convert("RGB")
    zoom = max(SCREEN_WIDTH / image.width, SCREEN_HEIGHT / image.height)
    image = image.resize((round(image.width * zoom), round(image.height * zoom)),
                         Image.LANCZOS)
    left = (image.width - SCREEN_WIDTH) // 2
    top = (image.height - SCREEN_HEIGHT) // 2
    view = image.crop((left, top, left + SCREEN_WIDTH, top + SCREEN_HEIGHT))
    where = os.path.join(GENERATED_DIR, cached_as)
    view.save(where)
    return arcade.load_texture(where)


_CATCHING_BACKDROP = None


def get_catching_backdrop():
    """The catching scene's painting, cropped to the window once per run.
    None if the file is missing, which leaves that scene on painted sky."""
    global _CATCHING_BACKDROP
    if _CATCHING_BACKDROP is None:
        if not os.path.isfile(CATCHING_BACKGROUND):
            print(f"{os.path.relpath(CATCHING_BACKGROUND, PROJECT_DIR)} not found - "
                  "using the painted backdrop.")
            return None
        # In a list of its own because that is what arcade draws: a sprite
        # on its own has no draw() of its own to call.
        _CATCHING_BACKDROP = arcade.SpriteList()
        _CATCHING_BACKDROP.append(make_sprite(
            cover_the_window(CATCHING_BACKGROUND, "catching_scene.png"),
            SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))
    return _CATCHING_BACKDROP


class Fade:
    """The screen going to black and coming back.

    Used to hand the player from one scene to the next: the one being left
    darkens and only then gives the window away, and the one arriving
    starts black and lightens. Cutting between two full-screen paintings
    with no black in between is a jolt."""

    def __init__(self, seconds=0.45):
        self.seconds = seconds
        self.dark = 0.0     # 0 clear, 1 fully black
        self.pace = 0.0     # +1 darkening, -1 lightening, 0 sat still
        self.then = None

    @property
    def busy(self):
        return self.pace != 0.0

    def to_black(self, then=None):
        """Take the screen down, and do `then` once it is dark. Ignored if
        one is already under way, so a second click cannot start a second."""
        if self.pace > 0:
            return
        self.pace = 1.0
        self.then = then

    def from_black(self):
        """Start dark and come up. For a scene that has just been shown."""
        self.dark = 1.0
        self.pace = -1.0
        self.then = None

    def update(self, dt):
        if not self.pace:
            return
        self.dark = min(max(self.dark + self.pace * dt / self.seconds, 0.0), 1.0)
        if self.pace > 0 and self.dark >= 1.0:
            self.pace = 0.0
            # Cleared before it is run, because what it does is usually to
            # show the next view, and that view fades in on its own.
            then, self.then = self.then, None
            if then:
                then()
        elif self.pace < 0 and self.dark <= 0.0:
            self.pace = 0.0

    def draw(self):
        """Over everything else, including whatever is being said."""
        if self.dark > 0:
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                              (0, 0, 0, int(255 * self.dark)))


class Iris:
    """The screen closing to a black circle around a point, and then to
    nothing at all.

    A flat fade says time passed. A circle closing on somebody says look at
    him: it hands the next scene its subject before that scene has drawn a
    single pixel, which is why the handheld games have opened an encounter
    this way for thirty years.

    Drawn as one enormous ring rather than as a hole cut in a black sheet,
    which is not something a drawing library will do for you. Arcade lays a
    ring's band inwards from its radius, so a ring whose radius reaches
    past the furthest corner of the window and whose band stops at the hole
    covers every pixel outside the hole and nothing inside it."""

    # The ring is really a many-sided polygon, so its outer edge cuts very
    # slightly inside a true circle. A few per cent of slack puts that
    # error safely off-screen instead of at the corners.
    SLACK = 1.06

    def __init__(self, seconds=0.6):
        self.seconds = seconds
        self.through = 0.0      # 0 wide open, 1 shut
        self.closing = False
        self.at = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self.then = None

    @property
    def busy(self):
        return self.closing

    def close(self, at, then=None):
        """Shut the screen around `at`, and do `then` once it is dark.

        The point is taken once, here, rather than followed every frame:
        whoever it closes on is usually still breathing, and a circle that
        tracks a bob wobbles instead of closing."""
        if self.closing:
            return
        self.at = at
        self.through = 0.0
        self.closing = True
        self.then = then

    def open(self):
        """Wide open, with nothing drawn over anything.

        A shut iris stays shut - it is a black screen, and it has no idea
        the scene under it has been away and come back. Whoever shows a
        scene again has to say so."""
        self.through = 0.0
        self.closing = False
        self.then = None

    def update(self, dt):
        if not self.closing:
            return
        self.through = min(self.through + dt / self.seconds, 1.0)
        if self.through >= 1.0:
            self.closing = False
            # Cleared before it is run, because what it does is show the
            # next view, and that view opens itself.
            then, self.then = self.then, None
            if then:
                then()

    def draw(self):
        if self.through <= 0.0:
            return
        x, y = self.at
        reach = self.SLACK * max(
            math.hypot(x - corner_x, y - corner_y)
            for corner_x in (0, SCREEN_WIDTH) for corner_y in (0, SCREEN_HEIGHT)) + 8
        hole = reach * (1.0 - self.through)
        if hole < 1.0:
            # Shut. A ring with no hole left is not a ring - once the band
            # is as wide as the radius the shader stops reaching the
            # corners - so the last of it is simply a black screen.
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                              (0, 0, 0))
            return
        arcade.draw_circle_outline(x, y, reach, (0, 0, 0), reach - hole)


# ---------------------------------------------------------------------------
# Music
#
# One looping track under the island. It is deliberately not tied to
# anything the player does: it starts when the scene opens, runs while he
# stands about doing nothing, and rolls straight back to the top when it
# ends, so a long spell of fishing never falls silent.
# ---------------------------------------------------------------------------
class Music:
    """A background track that plays until it is told to stop.

    A missing file, a machine with no sound card, no codec for the format:
    all of them end the same way here, with the game running silently
    rather than not running at all. Music is not worth a crash."""

    RESTART_AFTER = 0.5   # seconds of unexplained silence before restarting

    def __init__(self, path, volume):
        self.path = path
        self._volume = 0
        self.sound = None
        self.player = None
        self.quiet_for = 0.0
        self.silent = False    # tried and cannot: do not keep trying
        self.volume = volume   # 0-100, the scale a volume slider is read in

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, level):
        """Set on the 0-100 scale, and taken by whatever is playing right
        now - a volume control you cannot hear working is not one."""
        self._volume = min(max(int(level), 0), 100)
        if self.player is not None:
            try:
                self.player.volume = self.level
            except Exception:
                pass

    @property
    def level(self):
        """The volume as the fraction of full scale the audio library wants.

        Kept as 0-100 out where it is set, because that is the scale every
        volume control a player has ever touched is marked in, and 45 says
        'a bit under half' at a glance in a way 0.45 does not."""
        return self._volume / 100.0

    def _load(self):
        """The track itself, read the first time it is wanted and then kept.

        Streamed rather than decoded into memory - it is two minutes of
        audio and only one copy of it ever plays - and held across scenes,
        because FishingScene is rebuilt every in-game day and re-reading a
        five-megabyte file each morning would stall the frame it lands on."""
        if self.sound is not None or self.silent:
            return self.sound
        if not os.path.isfile(self.path):
            print(f"{os.path.relpath(self.path, PROJECT_DIR)} not found - "
                  "playing silently.")
            self.silent = True
            return None
        try:
            self.sound = arcade.Sound(self.path, streaming=True)
        except Exception as no_sound:      # no device, no codec, bad file
            print(f"cannot play {os.path.basename(self.path)} "
                  f"({no_sound}) - playing silently.")
            self.silent = True
        return self.sound

    @property
    def playing(self):
        return self.player is not None and self.player.playing

    def restart(self):
        """Play from the top, whether or not it is already going.

        For a track that belongs to a moment rather than to a place: every
        encounter should open on the same bar of music, however the last one
        ended.

        The file is reopened rather than the stream replayed, because a
        streaming source carries its own read position through being
        stopped and started again - play it a second time and it picks up
        where it was, not at the beginning. That is easy to miss, because a
        new player's clock reads from zero either way and makes a resume
        look like a rewind. A file freshly opened has nowhere to resume
        from, which is the only way to be sure of the first bar."""
        self.stop()
        self.sound = None
        self.start()

    def start(self):
        """Play from the top, or carry on if it is already going."""
        if self.playing:
            return
        sound = self._load()
        if sound is None:
            return
        try:
            self.player = sound.play(volume=self.level, loop=True)
        except Exception as no_sound:
            print(f"cannot play {os.path.basename(self.path)} "
                  f"({no_sound}) - playing silently.")
            self.silent = True
        self.quiet_for = 0.0

    def keep_going(self, dt):
        """Called every frame while the track is meant to be running.

        Looping is the audio library's own job and it does it seamlessly,
        so this is only here for the case it cannot handle: a stream that
        stops for good part-way through, when a device is switched or taken
        away. Silence is given half a second to explain itself first, so
        the gap at the loop point is never mistaken for a dead player and
        answered by jumping back to the top."""
        if self.player is None or self.player.playing:
            self.quiet_for = 0.0
            return
        self.quiet_for += dt
        if self.quiet_for >= self.RESTART_AFTER:
            self.player = None
            self.start()

    def stop(self):
        """Wind it up and let go of the player. Pausing alone would leave it
        holding the source, and the next start() could not rewind it."""
        if self.player is not None:
            try:
                self.sound.stop(self.player)
            except Exception:
                pass
            self.player = None
        self.quiet_for = 0.0


_MUSIC = {}


def get_music(path, volume):
    """One player per track, kept for the run, so a track survives the scene
    it belongs to being rebuilt - which happens every in-game day, and on
    every trip out to meet a fish and back."""
    if path not in _MUSIC:
        _MUSIC[path] = Music(path, volume)
    return _MUSIC[path]


def get_island_music():
    return get_music(ISLAND_BGM, ISLAND_BGM_VOLUME)


def get_catching_music():
    return get_music(CATCHING_BGM, CATCHING_BGM_VOLUME)


def get_mythical_music():
    return get_music(MYTHICAL_BGM, MYTHICAL_BGM_VOLUME)


def encounter_music(mythical):
    """Which track belongs to the fish about to be met."""
    return get_mythical_music() if mythical else get_catching_music()


class SoundEffect:
    """A short sound, played on the spot and forgotten.

    Held in memory rather than streamed the way the music is: it is a
    fraction of a second long, it is wanted the instant the player acts
    rather than a moment later, and it has to be able to start again before
    the last one has finished - two answers in quick succession should tick
    twice, not cut each other off.

    Missing file, no sound card, no codec: as with the music, the game runs
    quietly rather than not at all."""

    def __init__(self, path, volume):
        self.path = path
        self._volume = 0
        self.sound = None
        self.silent = False
        self.volume = volume    # 0-100, the same scale the music is set in

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, level):
        """Nothing to apply to a player here - a short sound reads the
        level when it starts, and it starts and finishes in a moment."""
        self._volume = min(max(int(level), 0), 100)

    @property
    def level(self):
        return self._volume / 100.0

    def load(self):
        """Read it now rather than on the first click, so the click that
        wants it is not the one that waits for the disk."""
        if self.sound is not None or self.silent:
            return self.sound
        if not os.path.isfile(self.path):
            print(f"{os.path.relpath(self.path, PROJECT_DIR)} not found - "
                  "no click.")
            self.silent = True
            return None
        try:
            self.sound = arcade.Sound(self.path, streaming=False)
        except Exception as no_sound:
            print(f"cannot play {os.path.relpath(self.path, PROJECT_DIR)} "
                  f"({no_sound}) - no click.")
            self.silent = True
        return self.sound

    def play(self):
        """Fire and forget - nothing is kept, because there is nothing to
        stop, pause or come back to."""
        sound = self.load()
        if sound is None:
            return
        try:
            sound.play(volume=self.level)
        except Exception:
            # A click that will not play is not worth interrupting the
            # game for, and it is one of many - so it is not worth a line
            # of output every time either.
            self.silent = True


_CLICK = None


def get_click_sound():
    """The tick under every answer the player gives, loaded once."""
    global _CLICK
    if _CLICK is None:
        _CLICK = SoundEffect(CLICK_SFX, CLICK_SFX_VOLUME)
    return _CLICK


# ---------------------------------------------------------------------------
# Particle system (reused across scenes for splash / splatter / steam / etc.)
# ---------------------------------------------------------------------------
class Particle:
    def __init__(self, x, y, color, dx, dy, lifetime, radius=4, gravity=0.0):
        self.x, self.y = x, y
        self.color = color
        self.dx, self.dy = dx, dy
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.radius = radius
        self.gravity = gravity

    def update(self, dt):
        self.dy -= self.gravity * dt
        self.x += self.dx * dt
        self.y += self.dy * dt
        self.lifetime -= dt

    @property
    def is_alive(self):
        return self.lifetime > 0

    def draw(self):
        alpha = max(0, int(255 * (self.lifetime / self.max_lifetime)))
        arcade.draw_circle_filled(self.x, self.y, self.radius, (*self.color[:3], alpha))


class ParticleEmitter:
    def __init__(self):
        self.particles = []

    def burst(self, x, y, color, count=16, speed=(50, 150), gravity=0.0):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            spd = random.uniform(*speed)
            self.particles.append(Particle(x, y, color, math.cos(angle) * spd,
                                            math.sin(angle) * spd,
                                            random.uniform(0.3, 0.8),
                                            radius=random.uniform(3, 6), gravity=gravity))

    def rising(self, x, y, color, spread=10, speed=(40, 80), radius=5):
        dx = random.uniform(-spread, spread)
        dy = random.uniform(*speed)
        self.particles.append(Particle(x, y, color, dx, dy, random.uniform(0.8, 1.3), radius=radius))

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.is_alive]

    def draw(self):
        for p in self.particles:
            p.draw()


# ---------------------------------------------------------------------------
# What carries over from one day to the next
# ---------------------------------------------------------------------------
class GameState:
    """The little that outlives a scene: which day it is, and how the day's
    fishing is going. Kept apart from the scenes so a day can end and the
    island be built again without losing the count."""

    def __init__(self, character=DEFAULT_FISHERMAN):
        self.character = character   # which of FISHERMEN the player picked
        self.day = 1
        self.fish_caught = 0

    def reset_for_new_day(self):
        self.day += 1
        self.fish_caught = 0


# ---------------------------------------------------------------------------
# The front of the game - title, settings, guide, and picking who to be
#
# All four sit on the island itself, dimmed: the player can see where they
# are going before they have pressed anything, and the painting is already
# loaded for the scene that follows. The island's music runs under all of
# them and carries straight on into play, which is also what makes the
# volume control in the settings audible while it is being moved.
# ---------------------------------------------------------------------------
class FrontScene(arcade.View):
    """What the four front screens have in common: the dimmed island, the
    music running under it, a menu worked by mouse or keyboard, and a title
    across the top. Subclasses say what is on the menu and what to do with
    the answer."""

    TITLE = ""
    FOOTER = "W/S or the mouse to choose - ENTER to take it"

    def __init__(self, state: GameState):
        super().__init__()
        self.state = state
        self.music = get_island_music()
        self.elapsed = 0.0
        self.menu = None       # subclasses build one

    def on_show_view(self):
        arcade.set_background_color(arcade.color.SKY_BLUE)
        self.music.start()
        get_click_sound().load()

    def on_update(self, dt):
        self.elapsed += dt
        self.music.keep_going(dt)

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        if self.TITLE:
            draw_scene_title(self.TITLE)

    def on_draw(self):
        self.clear()
        self.draw_behind()
        if self.menu:
            self.menu.draw()
        draw_footer(self.FOOTER)

    def taken(self, chosen):
        """What the subclass does with the label the player picked."""

    def on_mouse_motion(self, x, y, dx, dy):
        if self.menu:
            self.menu.on_mouse_motion(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.menu:
            chosen = self.menu.on_mouse_press(x, y)
            if chosen:
                self.taken(chosen)

    def on_key_press(self, key, modifiers):
        if self.menu:
            chosen = self.menu.on_key_press(key)
            if chosen:
                self.taken(chosen)


class TitleScene(FrontScene):
    """The way in."""

    START, SETTINGS, GUIDE = "Start Game", "Settings", "Guide"

    def __init__(self, state: GameState = None):
        super().__init__(state or GameState())
        self.menu = Menu((self.START, self.SETTINGS, self.GUIDE), top=340)

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        draw_readable_text("AuraTable", SCREEN_WIDTH / 2, 470,
                            (255, 235, 180), font_size=52, anchor_x="center")
        draw_readable_text("From the Sea to the Table", SCREEN_WIDTH / 2, 428,
                            (255, 250, 230), font_size=18, anchor_x="center")

    def taken(self, chosen):
        if chosen == self.START:
            self.window.show_view(ChooseFisherScene(self.state))
        elif chosen == self.SETTINGS:
            self.window.show_view(SettingsScene(self.state))
        elif chosen == self.GUIDE:
            self.window.show_view(GuideScene(self.state))


class GuideScene(FrontScene):
    """What every key and button does, in the order a player meets them."""

    TITLE = "How to play"
    FOOTER = "ENTER or click Back to return to the title - ESCAPE does too"
    BACK = "Back"

    CONTROLS = (
        ("W A S D", "Walk the beach and the pier. He keeps facing"),
        ("", "whichever way you last walked him."),
        ("SPACE", "Hop."),
        ("Q", "Take the fishing rod out, or put it away."),
        ("Mouse", "Aim. Click the open sea while stood at the"),
        ("", "shore to fish it, then take the rod."),
        ("Click a fish", "Hook one you can see - the rod has to be out."),
        ("ENTER", "Answer a message box. Start a new day once"),
        ("", "the day's catch is in."),
        ("ESCAPE", "Back out of a question."),
    )

    PANEL = (60, 150, SCREEN_WIDTH - 60, 500)   # left, bottom, right, top

    def __init__(self, state: GameState):
        super().__init__(state)
        self.menu = Menu((self.BACK,), top=128, width=200)

    def draw_behind(self):
        super().draw_behind()
        left, bottom, right, top = self.PANEL
        arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, WOOD)
        arcade.draw_lrbt_rectangle_outline(left - 6, right + 6, bottom - 6, top + 6,
                                           WOOD_DARK, 3)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, DialogueBox.PAPER)
        line_y = top - 34
        for key, meaning in self.CONTROLS:
            arcade.draw_text(key, left + 28, line_y, DialogueBox.INK,
                              font_size=15, bold=True)
            arcade.draw_text(meaning, left + 190, line_y, DialogueBox.INK, font_size=15)
            line_y -= 32

    def taken(self, chosen):
        self.window.show_view(TitleScene(self.state))

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.taken(self.BACK)
        else:
            super().on_key_press(key, modifiers)


class SettingsScene(FrontScene):
    """How loud the game is, changed while it is playing so the player can
    hear what they are setting."""

    TITLE = "Settings"
    FOOTER = ("W/S to pick a row, A/D to set it - or drag the bar - "
              "ENTER or ESCAPE to go back")
    BACK = "Back"

    STEP = 5                     # how far one key press moves a level
    BAR = (330, 700)             # left and right of the level bars
    ROW_TOP = 420
    ROW_GAP = 76
    PANEL = (60, 250, SCREEN_WIDTH - 60, 470)

    def __init__(self, state: GameState):
        super().__init__(state)
        self.menu = Menu((self.BACK,), top=205, width=200)
        self.row = 0             # which level the keyboard is on
        self.dragging = False

    # -- the two levels, read and written straight through to the sound ----
    @property
    def levels(self):
        """Name, what it reads, and what setting it does - in the order they
        are drawn. Read from the players themselves rather than kept here,
        so the bars cannot drift from what is actually playing."""
        return (("Music", get_island_music().volume, self._set_music),
                ("Sound", get_click_sound().volume, self._set_sound))

    @staticmethod
    def _set_music(level):
        # Every track together: one slider marked Music that moved only some
        # of the music would be a puzzle, not a control.
        for track in (get_island_music(), get_catching_music(),
                      get_mythical_music()):
            track.volume = level

    @staticmethod
    def _set_sound(level):
        get_click_sound().volume = level
        # Played at the new level, because a sound slider that makes no
        # sound gives the player nothing to judge.
        get_click_sound().play()

    def _row_rect(self, index):
        top = self.ROW_TOP - index * self.ROW_GAP
        return (self.BAR[0], top - 26, self.BAR[1], top)

    def _set_from_x(self, index, x):
        left, _, right, _ = self._row_rect(index)
        share = (x - left) / (right - left)
        level = round(min(max(share, 0.0), 1.0) * 100 / self.STEP) * self.STEP
        name, was, apply = self.levels[index]
        if level != was:
            apply(level)

    # -- drawing -----------------------------------------------------------
    def draw_behind(self):
        super().draw_behind()
        left, bottom, right, top = self.PANEL
        arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, WOOD)
        arcade.draw_lrbt_rectangle_outline(left - 6, right + 6, bottom - 6, top + 6,
                                           WOOD_DARK, 3)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, DialogueBox.PAPER)

        for index, (name, level, _) in enumerate(self.levels):
            bar_left, bar_bottom, bar_right, bar_top = self._row_rect(index)
            on_this = index == self.row
            arcade.draw_text(name, left + 40, (bar_bottom + bar_top) / 2,
                              DialogueBox.INK, font_size=19, anchor_y="center",
                              bold=on_this)
            if on_this:
                arcade.draw_triangle_filled(left + 18, bar_top - 5, left + 18,
                                            bar_bottom + 5,
                                            left + 30, (bar_bottom + bar_top) / 2,
                                            DialogueBox.INK)
            # The track, then how much of it is filled, then the number.
            arcade.draw_lrbt_rectangle_filled(bar_left, bar_right, bar_bottom, bar_top,
                                              (222, 212, 190))
            if level:
                arcade.draw_lrbt_rectangle_filled(
                    bar_left, bar_left + (bar_right - bar_left) * level / 100,
                    bar_bottom, bar_top, DialogueBox.PICKED)
            arcade.draw_lrbt_rectangle_outline(bar_left, bar_right, bar_bottom, bar_top,
                                               WOOD_DARK, 2)
            arcade.draw_text(f"{level:>3}", bar_right + 22,
                              (bar_bottom + bar_top) / 2, DialogueBox.INK,
                              font_size=18, anchor_y="center")

    # -- working it --------------------------------------------------------
    def taken(self, chosen):
        self.window.show_view(TitleScene(self.state))

    def on_mouse_press(self, x, y, button, modifiers):
        for index in range(len(self.levels)):
            left, bottom, right, top = self._row_rect(index)
            if left - 8 <= x <= right + 8 and bottom - 10 <= y <= top + 10:
                self.row = index
                self.dragging = True
                self._set_from_x(index, x)
                return
        super().on_mouse_press(x, y, button, modifiers)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.dragging:
            self._set_from_x(self.row, x)
        else:
            super().on_mouse_motion(x, y, dx, dy)

    def on_mouse_release(self, x, y, button, modifiers):
        self.dragging = False

    def on_key_press(self, key, modifiers):
        rows = len(self.levels)
        if key in (arcade.key.ESCAPE,):
            self.taken(self.BACK)
        elif key in (arcade.key.W, arcade.key.UP):
            self.row = (self.row - 1) % rows
        elif key in (arcade.key.S, arcade.key.DOWN):
            self.row = (self.row + 1) % rows
        elif key in (arcade.key.A, arcade.key.LEFT, arcade.key.D, arcade.key.RIGHT):
            name, level, apply = self.levels[self.row]
            step = self.STEP if key in (arcade.key.D, arcade.key.RIGHT) else -self.STEP
            apply(min(max(level + step, 0), 100))
        else:
            super().on_key_press(key, modifiers)


class ChooseFisherScene(FrontScene):
    """Which of the two to play. Both are drawn on the same sheet layout,
    so this is only a matter of which one the island is handed."""

    TITLE = "Who is fishing?"
    FOOTER = "A/D or the mouse to choose - ENTER to take the rod"

    CARD = (300, 300)            # width, height of one card
    CARD_Y = 300                 # middle of the row of cards
    PORTRAIT_SCALE = 2           # on top of the sheet's own x2, so x4 native

    def __init__(self, state: GameState):
        super().__init__(state)
        self.who = list(FISHERMEN)
        self.picked = self.who.index(state.character) if state.character in self.who else 0
        self.portraits = arcade.SpriteList()
        for index, which in enumerate(self.who):
            art = get_fisherman_art(which)
            pose = art.stance("idle").get("south") or next(iter(art.stance("idle").values()))
            left, _, _, _ = self._card(index)
            self.portraits.append(make_sprite(pose.texture(0),
                                              left + self.CARD[0] / 2,
                                              self.CARD_Y - 10,
                                              scale=self.PORTRAIT_SCALE))

    def _card(self, index):
        gap = 60
        total = len(self.who) * self.CARD[0] + (len(self.who) - 1) * gap
        left = (SCREEN_WIDTH - total) / 2 + index * (self.CARD[0] + gap)
        return (left, self.CARD_Y - self.CARD[1] / 2,
                left + self.CARD[0], self.CARD_Y + self.CARD[1] / 2)

    def _card_at(self, x, y):
        for index in range(len(self.who)):
            left, bottom, right, top = self._card(index)
            if left <= x <= right and bottom <= y <= top:
                return index
        return None

    def draw_behind(self):
        super().draw_behind()
        for index, which in enumerate(self.who):
            left, bottom, right, top = self._card(index)
            chosen = index == self.picked
            arcade.draw_lrbt_rectangle_filled(left - 5, right + 5, bottom - 5, top + 5,
                                              WOOD if chosen else WOOD_DARK)
            arcade.draw_lrbt_rectangle_outline(left - 5, right + 5, bottom - 5, top + 5,
                                               WOOD_DARK, 3)
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top,
                                              (250, 246, 232) if chosen
                                              else (214, 202, 176))
            arcade.draw_text(FISHERMEN[which][0], (left + right) / 2, bottom + 26,
                              DialogueBox.INK, font_size=20, anchor_x="center",
                              bold=chosen)

    def on_draw(self):
        self.clear()
        self.draw_behind()
        self.portraits.draw()
        draw_footer(self.FOOTER)

    def _take(self):
        self.state.character = self.who[self.picked]
        get_click_sound().play()
        self.window.show_view(FishingScene(self.state))

    def on_mouse_motion(self, x, y, dx, dy):
        card = self._card_at(x, y)
        if card is not None:
            self.picked = card

    def on_mouse_press(self, x, y, button, modifiers):
        card = self._card_at(x, y)
        if card is not None:
            self.picked = card
            self._take()

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.A, arcade.key.LEFT):
            self.picked = (self.picked - 1) % len(self.who)
        elif key in (arcade.key.D, arcade.key.RIGHT):
            self.picked = (self.picked + 1) % len(self.who)
        elif key in (arcade.key.ENTER, arcade.key.RETURN, arcade.key.SPACE):
            self._take()
        elif key == arcade.key.ESCAPE:
            self.window.show_view(TitleScene(self.state))


# ---------------------------------------------------------------------------
# The island
#
# Played on the island map, with the shoreline in the picture doing the work
# that hard-coded water and bank lines used to: the beach and the pier are
# where he can walk, the open sea is where the fish are and where a cast is
# allowed to land.
# ---------------------------------------------------------------------------
class FishingScene(arcade.View):
    TARGET_CATCH = 1
    SHOAL_SIZE = 8               # enough water for most of the nine species
    CATCH_POSE_SECONDS = 1.5     # how long he holds his catch up for
    CATCH_RADIUS = 30            # how close a click has to be to hook a fish

    # Fishing blind, off the shore, for whatever happens to be down there.
    SHORE_REACH = 110            # how near the water he has to stand to fish
    BITE_DELAY = (1.6, 3.6)      # seconds of watching the float before one bites
    WATER_TEXT = "The water is a nice, clear blue."
    ROD_ANSWER = "Fishing Rod"
    NO_ANSWER = "Cancel"
    NOTICE_SECONDS = 2.6         # how long a nudge stays up for

    # Something is on the line. A mark over his head, a beat to read it in,
    # and then the screen shuts around him - closing on the man rather than
    # dimming the whole picture, so the next scene arrives already knowing
    # who it is about.
    MARK_SECONDS = 0.65
    IRIS_SECONDS = 0.6
    # Coming back the other way is a plain fade: nothing needs pointing at
    # on the way home.
    FADE_SECONDS = 0.45

    # Fallback layout, used only if background/island.jpeg is missing and the
    # scene falls back to the painted backdrop.
    PAINTED_WATER_TOP = 300
    PAINTED_BANK_TOP = 372
    PAINTED_START = (150, 340)

    # Space is the hop now, so turning in for the night is on enter - the
    # same key that answers a message box, and never wanted at the same
    # moment as a jump.
    NEXT_DAY_KEY = arcade.key.ENTER

    def __init__(self, state: GameState):
        super().__init__()
        self.state = state
        self.emitter = ParticleEmitter()
        self.island = get_island_backdrop()
        self.music = get_island_music()
        get_click_sound().load()   # read now, so the first answer is prompt

        # The fisherman himself. He starts empty-handed - the rod is
        # something the player asks for, at the water or with the rod key.
        self.fisherman = DirectionalCharacter(get_fisherman_art(state.character),
                                              0, 0, facing="west")
        self.fisherman.place_feet(*(self.island.START if self.island
                                    else self.PAINTED_START))
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.fisherman)

        self.shoal = get_fish_art()
        self.fish_list = arcade.SpriteList()
        for _ in range(self.SHOAL_SIZE):
            self._spawn_fish()

        # Waves. The crests only need somewhere wet to surface, so they run
        # over the painted backdrop too; the foam rolling up the shore is the
        # island's own, since only it knows where the shore is.
        self.elapsed = 0.0
        self.waves = WaveCrests(self._random_sea_point)

        self.controls = PlayerControls()
        # He starts facing west, out along the pier, and after that only the
        # walk keys ever turn him.
        self.hook_x, self.hook_y = self._sea_near(*self.fisherman.feet)

        self.dialogue = None      # the question on screen, if there is one
        self.bite_in = 0.0        # seconds left of watching the float, 0 = not
        self.notice = ""          # a nudge, shown for a couple of seconds
        self.notice_timer = 0.0

        self.met = None           # the fish being taken off to meet, if any
        self.met_mythical = False # and whether that one is wearing a rainbow
        self.mark_for = 0.0       # seconds left of the "!" over his head
        self.fade = Fade(self.FADE_SECONDS)     # arriving, out of black
        self.iris = Iris(self.IRIS_SECONDS)     # leaving, shut around him

    # -- the island, with painted-backdrop answers if there is no island ----
    def _is_sea(self, x, y):
        if self.island:
            return self.island.is_sea(x, y)
        return 0 < x < SCREEN_WIDTH and 40 < y < self.PAINTED_WATER_TOP

    def _can_stand(self, x, y):
        if self.island:
            return self.island.is_land(x, y)
        return (60 < x < SCREEN_WIDTH - 60
                and self.PAINTED_WATER_TOP - 8 < y < self.PAINTED_BANK_TOP)

    def _sea_near(self, x, y):
        if self.island:
            return self.island.nearest_sea(x, y)
        return x, self.PAINTED_WATER_TOP - 60

    def _random_sea_point(self):
        if self.island:
            return self.island.random_sea_point()
        return (random.uniform(20, SCREEN_WIDTH - 20),
                random.uniform(60, self.PAINTED_WATER_TOP - 20))

    def _at_the_shore(self):
        """Whether he is stood near enough to the water to fish from where
        he is - anywhere along the beach or out on the pier.

        Measured in rings out from his boots, stopping at the reach, rather
        than off _sea_near: that one searches half the map for an answer,
        which is worth it for a hook that has to land somewhere but not for
        a question asked on every click."""
        x, y = self.fisherman.feet
        for radius in range(10, self.SHORE_REACH + 1, 10):
            for step in range(16):
                angle = math.tau * step / 16
                if self._is_sea(x + math.cos(angle) * radius,
                                y + math.sin(angle) * radius):
                    return True
        return False

    @staticmethod
    def _fish_heading():
        """Mostly along the coast rather than straight up or down it. The
        fish are drawn side-on, so turning one round is a matter of mirroring
        it, which only covers swimming left and right - a fish heading due
        north has to be near enough side-on to still read."""
        return random.choice((0.0, math.pi)) + random.uniform(-0.9, 0.9)

    def _spawn_fish(self, mythical=None):
        """One fish into the water, mythical every so often.

        Whether it shines is settled here, when it is put in the sea,
        rather than when it is hooked: a rainbow in the water is something
        the player can spot from the beach and go after, and that is worth
        far more than a surprise sprung on them after the decision.

        `mythical` left alone rolls for it; set, it says so outright, which
        is how landing one puts another in the water."""
        art = random.choice(self.shoal)
        heading = self._fish_heading()
        if mythical is None:
            mythical = random.random() < MYTHICAL_CHANCE
        fish = make_sprite(art.facing(heading, 0 if mythical else None),
                            *self._random_sea_point())
        fish.art = art
        fish.mythical = mythical
        fish.heading = heading
        fish.speed = random.uniform(30, 75)
        self.fish_list.append(fish)

    def on_show_view(self):
        """Shown at the start of the day, and again on the way back from
        meeting a fish. Either way the island arrives out of black - and
        with the iris reopened, since the same scene object comes back
        wearing whatever it was left in, and it was left shut."""
        arcade.set_background_color(arcade.color.SKY_BLUE)
        self.music.start()
        self.iris.open()
        self.fade.from_black()

    def on_hide_view(self):
        """The track belongs to the island, so it stops on the way out
        rather than following him into the boss fight or the catching
        scene, each of which has its own."""
        self.music.stop()

    def _aim(self, x, y):
        """Drop the hook at (x, y) as long as that is open water - a cast
        onto the beach or over the roof is simply not taken, so the hook
        stays wherever it last legally landed. Which way he turns is decided
        in on_update, so walking always wins over aiming rather than the two
        fighting over his rotation.

        A cast that is out waiting on a bite is left where it was put: the
        float should sit still on the water, not chase the pointer about."""
        if self.bite_in <= 0 and self._is_sea(x, y):
            self.hook_x, self.hook_y = x, y

    # -- talking to the player ------------------------------------------------
    def _ask(self, text, options, reply):
        """Put a question up and wait on it. The box comes down before the
        answer is acted on, so a reply is free to ask the next question.

        Anything held down is dropped at the same time: keys pressed at a
        message box are the box's, and a W still held from before would
        otherwise march him off the moment it closed."""
        self.controls.clear()

        def answered(choice):
            self.dialogue = None
            reply(choice)

        self.dialogue = DialogueBox(text, options, answered)

    def _say(self, text):
        """A nudge in the corner rather than a box in the face. For the
        things a player does that are nearly right - clicking water from up
        in the dunes, or at a fish with nothing in his hands - where a modal
        question would be a punishment for a near miss."""
        self.notice = text
        self.notice_timer = self.NOTICE_SECONDS

    # -- fishing blind, for whatever is down there ---------------------------
    def _ask_about_the_water(self, x, y):
        def answered(choice):
            if choice == self.ROD_ANSWER:
                self._cast_at(x, y)
        self._ask(self.WATER_TEXT, (self.ROD_ANSWER, self.NO_ANSWER), answered)

    def _cast_at(self, x, y):
        """Rod out, line in the water, and now he waits - which is the whole
        of the fishing. The wait is what makes the bite worth having.

        He does not turn to face the cast: which way he stands is the walk
        keys' business and nothing else's, so he keeps the heading the
        player last walked him into."""
        self.fisherman.carry_rod(True)
        self.hook_x, self.hook_y = x, y
        self.bite_in = random.uniform(*self.BITE_DELAY)

    def _reel_in(self):
        """The float goes under. Whatever took it is a fish he has not seen
        yet, so it is drawn out of the shoal at random - that is the whole
        point of fishing blind.

        The rod goes away with the cast: one cast, one fish, and if he wants
        another he asks the water again."""
        self.bite_in = 0.0
        self.fisherman.carry_rod(False)
        self.emitter.burst(self.hook_x, self.hook_y, (255, 255, 255),
                            count=18, speed=(70, 160))
        # Rolled here rather than read off a fish, because this one was
        # never in the water to look at - the whole appeal of a blind cast
        # is that it might be anything.
        self._meet(random.choice(self.shoal), random.random() < MYTHICAL_CHANCE)

    def _fish_at(self, x, y):
        for fish in self.fish_list:
            if math.hypot(x - fish.center_x, y - fish.center_y) <= self.CATCH_RADIUS:
                return fish
        return None

    def _hook(self, fish):
        """One he could see and picked out himself. The rod stays in his
        hands - he took it out on purpose and may want the next one too."""
        self.emitter.burst(fish.center_x, fish.center_y, (255, 255, 255),
                            count=14, speed=(60, 140))
        self.fish_list.remove(fish)
        self._spawn_fish()
        # Whatever it was in the water is what he meets - a rainbow he
        # swam over to and clicked on had better not turn into a mackerel.
        self._meet(fish.art, fish.mythical)

    # -- going off to meet one -----------------------------------------------
    def _meet(self, art, mythical=False):
        """Something is on the line, hooked blind or picked out of the
        water: mark it over his head, hold it there long enough to read,
        then take the screen down and hand the window to the fish.

        Nothing is caught yet. Whether it ends up in the basket is settled
        over there, and only counted on the way back."""
        if self.met:
            return
        self.met = art
        self.met_mythical = mythical
        self.mark_for = self.MARK_SECONDS
        self.dialogue = None
        self.notice_timer = 0.0
        self.controls.clear()

    def came_back(self, caught):
        """Back from meeting one, with or without it. Called by the catching
        scene as it hands the window over, so the island picks up exactly
        where it was left rather than being built again from scratch."""
        was_mythical = self.met_mythical
        self.met = None
        self.met_mythical = False
        if caught:
            self.state.fish_caught += 1
            self.fisherman.hold("catch", self.CATCH_POSE_SECONDS)
            if was_mythical:
                self._restock_mythical()
        self.window.show_view(self)

    def _restock_mythical(self):
        """Landing a mythical one puts another somewhere in the sea.

        They are what the player is out here for, and a hunt that ends the
        moment it succeeds is a hunt nobody goes on twice. An ordinary fish
        makes way for it, so the water holds the same number it always did
        rather than filling up with rainbows one catch at a time."""
        ordinary = [fish for fish in self.fish_list if not fish.mythical]
        if len(self.fish_list) >= self.SHOAL_SIZE and ordinary:
            self.fish_list.remove(random.choice(ordinary))
        self._spawn_fish(mythical=True)

    def _draw_mark(self):
        """The "!" over his head - the beat between hooking something and
        being face to face with it. A little box on a tail, the way every
        game of this shape has drawn a character noticing something."""
        x = self.fisherman.center_x
        y = self.fisherman.top + 22
        arcade.draw_triangle_filled(x - 7, y - 12, x + 5, y - 12, x - 2, y - 22,
                                    (250, 250, 245))
        arcade.draw_lrbt_rectangle_filled(x - 11, x + 11, y - 13, y + 13,
                                          (250, 250, 245))
        arcade.draw_lrbt_rectangle_outline(x - 11, x + 11, y - 13, y + 13,
                                           (58, 44, 36), 2)
        draw_readable_text("!", x, y - 9, (210, 60, 50), font_size=18,
                            anchor_x="center")

    def _draw_fishing_line(self):
        start_x, start_y = self.fisherman.rod_tip
        # With a cast out, the float rides the swell and rings spread from
        # it. The wait for a bite is a couple of seconds of nothing
        # happening, and a float sat dead still on the water looks like the
        # game has stopped rather than like fishing.
        waiting = self.bite_in > 0
        hook_y = self.hook_y + (math.sin(self.elapsed * 3.4) * 2.5 if waiting else 0.0)

        # A slight droop reads as a line under its own weight; a straight
        # segment looks like a laser.
        points = []
        for i in range(9):
            t = i / 8
            sag = math.sin(t * math.pi) * 14
            points.append((start_x + (self.hook_x - start_x) * t,
                           start_y + (hook_y - start_y) * t - sag))
        arcade.draw_line_strip(points, (245, 245, 235, 220), 2)
        if waiting:
            spread = (self.elapsed * 0.9) % 1.0
            arcade.draw_circle_outline(self.hook_x, hook_y, 4 + spread * 15,
                                       (236, 246, 250, int(140 * (1 - spread))), 2)
        arcade.draw_circle_filled(self.hook_x, hook_y, 5, (230, 90, 70))
        arcade.draw_circle_filled(self.hook_x, hook_y + 1, 2.5, (250, 250, 245))

    def on_draw(self):
        self.clear()
        if self.island:
            self.island.draw(self.elapsed)
        else:
            draw_gradient_sky()
            draw_sun()
            draw_cloud(220, 540)
            draw_dithered_ground()
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0,
                                              self.PAINTED_WATER_TOP,
                                              (60, 120, 170, 180))
        # Crests on the surface, then the shoal underneath it - a fish half
        # hidden behind a swell is pretty, but it is also a fish you cannot
        # see to click on.
        self.waves.draw()
        self.fish_list.draw()
        self.fisherman.draw_shadow()
        # Line before the fisherman: when he casts back past himself the
        # middle of the line is hidden behind him instead of cutting across
        # his chest. Nothing to draw unless the rod is actually in his hands
        # - empty-handed, walking, hopping and showing off his catch it is
        # not in the frame, and the line and float go with it.
        if self.fisherman.holding_rod:
            self._draw_fishing_line()
        self.player_list.draw()
        if self.met:
            self._draw_mark()
        self.emitter.draw()

        # Signage last: the sea reaches the top of the window here, so a fish
        # swimming past would otherwise surface over the hanging sign.
        draw_scene_title(f"Day {self.state.day} - Fishing")
        draw_readable_text(f"Caught: {self.state.fish_caught}/{self.TARGET_CATCH}",
                            20, SCREEN_HEIGHT - 90, (255, 250, 230))
        if self.state.fish_caught >= self.TARGET_CATCH:
            # Clear of the hanging sign above it, which starts at 560.
            draw_readable_text("That is the day's catch! Press ENTER for a new day",
                                SCREEN_WIDTH / 2, 505, arcade.color.YELLOW,
                                font_size=16, anchor_x="center")
        if self.notice_timer > 0:
            # Fading out over its last second, so it leaves rather than
            # blinking off mid-sentence.
            fade = int(255 * min(self.notice_timer, 1.0))
            draw_readable_text(self.notice, SCREEN_WIDTH / 2, 46,
                                (255, 246, 214, fade), font_size=15,
                                anchor_x="center")
        draw_footer("WASD to walk the beach and the pier - SPACE to hop - "
                    "Q for the rod - click the sea from the shore to fish")

        # The question the player is being asked sits over everything, since
        # nothing else on screen is meant to be read while it is up - and the
        # transitions sit over that, because they are taking the whole
        # picture away, signage and all.
        if self.dialogue:
            self.dialogue.draw()
        self.fade.draw()
        self.iris.draw()

    def _swim(self, dt):
        """Fish wander the open sea and nose away from the shore. The island
        is a ring of water, so a fish that swam in a straight line would beach
        itself within seconds.

        A mythical one is also handed the next frame of its sheen, so the
        rainbow runs along it while it swims - which is the whole of how
        the player spots one from the beach."""
        shine = FishArt.shine_frame(self.elapsed)
        for fish in self.fish_list:
            x = fish.center_x + math.cos(fish.heading) * fish.speed * dt
            y = fish.center_y + math.sin(fish.heading) * fish.speed * dt
            turned = not self._is_sea(x, y)
            if turned:
                fish.heading = self._fish_heading()
            else:
                fish.center_x, fish.center_y = x, y
            if fish.mythical:
                fish.texture = fish.art.facing(fish.heading, shine)
            elif turned:
                fish.texture = fish.art.facing(fish.heading)

    def on_update(self, dt):
        self.elapsed += dt
        self.waves.update(dt)
        self._swim(dt)
        self.notice_timer = max(self.notice_timer - dt, 0.0)
        # Runs whether or not anything is happening: the music is under the
        # scene, not under the player.
        self.music.keep_going(dt)

        # The mark over his head, and then the screen shutting around him.
        # He stands still through both: he has hooked something, and this is
        # the beat before he finds out what.
        if self.met and self.mark_for > 0:
            self.mark_for -= dt
            if self.mark_for <= 0:
                # The music changes over with the picture, not after it: the
                # encounter's track starts on the first frame of the iris,
                # so by the time the screen is black it is already going and
                # the catching scene opens into it rather than starting it.
                self.music.stop()
                encounter_music(self.met_mythical).restart()
                self.iris.close(
                    (self.fisherman.center_x, self.fisherman.center_y),
                    lambda: self.window.show_view(
                        CatchingScene(self.state, self.met, self,
                                      self.met_mythical)))
        self.fade.update(dt)
        self.iris.update(dt)

        # The sea, the shoal and the man all carry on behind a message box -
        # only the player's hands are taken away. A world that freezes solid
        # every time somebody speaks looks broken.
        walk_x, walk_y = (0, 0) if self.dialogue or self.met else self.controls.direction
        was_x, was_y = self.fisherman.base_x, self.fisherman.base_y
        if self.fisherman.walk(walk_x, walk_y, dt, self._can_stand):
            if self.bite_in > 0:
                # Walking off mid-cast gives up on it. Dragging a float that
                # something is about to take would land him fish he never
                # waited for.
                self.bite_in = 0.0
                self._say("You walk away from your cast and the line goes slack.")
            # Drag the hook along by however far he actually moved (which is
            # not the input vector - the shoreline may have stopped him), so
            # the line trails him instead of stretching across the map. If
            # that would beach the hook, reel it in to the nearest water.
            self.hook_x += self.fisherman.base_x - was_x
            self.hook_y += self.fisherman.base_y - was_y
            if not self._is_sea(self.hook_x, self.hook_y):
                self.hook_x, self.hook_y = self._sea_near(self.hook_x, self.hook_y)
        # Stopping leaves him facing wherever he was last walking. Nothing
        # else turns him - a character who swings round to follow the
        # pointer never looks like he is being driven by the keys.

        if self.bite_in > 0:
            self.bite_in -= dt
            if self.bite_in <= 0:
                self._reel_in()

        self.fisherman.update_animation(dt)
        self.emitter.update(dt)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.met:
            return
        if self.dialogue:
            self.dialogue.on_mouse_motion(x, y)
        else:
            self._aim(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        # Hands off from the moment something takes the line until the
        # window has been handed over - the encounter is not interruptible,
        # and a click during the fade would be a click on a scene that is
        # already gone.
        if self.met:
            return
        if self.dialogue:
            self.dialogue.on_mouse_press(x, y, button)
            return

        # A fish he can see and reach, taken by hand off the end of the rod.
        # It has to actually be in his hands: that is what the rod key is
        # for, and hooking one out of thin air is what made him look like he
        # was fishing everywhere he stood.
        fish = self._fish_at(x, y)
        if fish is not None:
            if self.fisherman.rod_out:
                self._aim(x, y)
                self._hook(fish)
            else:
                self._say("Switch out the fishing rod first - Press Q.")
            return

        if self._is_sea(x, y):
            if self._at_the_shore():
                self._ask_about_the_water(x, y)
            else:
                self._say("Too far from the water - walk down to the shore.")
            return
        self._aim(x, y)

    def _toggle_rod(self):
        if self.fisherman.carry_rod(not self.fisherman.rod_out):
            # Out of his hands the hook is not tracked, so it may be sat on
            # the sand where he last walked it. Flick it back into the water.
            if not self._is_sea(self.hook_x, self.hook_y):
                self.hook_x, self.hook_y = self._sea_near(*self.fisherman.feet)
            self._say("Rod out - click a fish to hook it.")
        else:
            self.bite_in = 0.0        # putting it away gives up on any cast
            self._say("Rod away.")

    def on_key_press(self, key, modifiers):
        if self.met:
            return
        if self.dialogue:
            self.dialogue.on_key_press(key)
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.fisherman.jump()
        elif action == ROD:
            self._toggle_rod()
        elif key == self.NEXT_DAY_KEY and self.state.fish_caught >= self.TARGET_CATCH:
            # The day's catch is in. Sleep on it and fish again tomorrow: a
            # fresh island, a fresh shoal, and the day counter moved on.
            self.state.reset_for_new_day()
            self.window.show_view(FishingScene(self.state))

    def on_key_release(self, key, modifiers):
        self.controls.on_key_release(key)


# ---------------------------------------------------------------------------
# Catching, one fish at a time
#
# Hooking something on the island does not land it. It takes the player here
# instead, to a picture with two sandbars in it: the fish on the far one,
# the fisherman on the near one with his back to the camera, and the whole
# thing settled in conversation - which is how the handheld monster-catching
# games have staged an encounter for thirty years, and it reads instantly.
#
# The scene owns nothing except the outcome. It is handed the fish and the
# island it came from, and on the way out it tells the island whether the
# fish is in the basket; the island is still sitting there in memory with
# the fisherman exactly where he was left.
# ---------------------------------------------------------------------------
class CatchingScene(arcade.View):
    """One fish, met face to face, until it is caught or given up on."""

    # Where the two of them stand, read off the two sandbars painted into
    # the background. The fish is on the far one, up and to the right; the
    # fisherman on the near one, down and to the left, clear of the message
    # box along the bottom.
    FISH_SPOT = (795, 320)
    MAN_SPOT = (215, 172)

    FADE_SECONDS = 0.45
    BOB_HEIGHT = 5.0      # how far the fish rides up and down on the spot
    BOB_SPEED = 2.2
    AWAY_SECONDS = 1.6    # how long "You got away safely!" stands on its own

    CATCH_ANSWER = "Catch"
    RUN_ANSWER = "Run"
    YES, NO, OK = "Yes", "No", "OK"

    # Fallback layout, used only if background/catching_scene.png is missing.
    PAINTED_WATER_TOP = 300

    def __init__(self, state: GameState, fish: FishArt, island, mythical=False):
        super().__init__()
        self.state = state
        self.fish = fish
        self.mythical = mythical
        self.island = island        # the scene to hand the window back to
        self.backdrop = get_catching_backdrop()
        self.music = encounter_music(mythical)
        self.emitter = ParticleEmitter()
        self.fade = Fade(self.FADE_SECONDS)
        self.elapsed = 0.0
        self.dialogue = None
        self.settled = False        # true once the outcome has been decided
        self.leaving_in = 0.0       # seconds until it sees itself out, 0 = not

        self.shine = fish.shining("big") if mythical else None
        self.fish_sprite = make_sprite(self.shine[0] if self.shine else fish.big,
                                        *self.FISH_SPOT)
        self.fish_list = arcade.SpriteList()
        self.fish_list.append(self.fish_sprite)

        # Facing away from the camera, rod up, the way the player's own
        # character is drawn in every game that stages a fight this way.
        self.fisherman = DirectionalCharacter(get_fisherman_art(state.character),
                                              0, 0, facing="north")
        self.fisherman.rod_out = True
        self.fisherman.place_feet(*self.MAN_SPOT)
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.fisherman)

    # -- talking --------------------------------------------------------------
    def _ask(self, text, options, reply):
        """Same as on the island: the box comes down before the answer is
        acted on, so a reply is free to ask the next question."""
        def answered(choice):
            self.dialogue = None
            reply(choice)

        self.dialogue = DialogueBox(text, options, answered)

    @property
    def called(self):
        """What to call the thing on the sandbar. A mythical one is named
        for what makes it worth the trouble, since that is the only word
        the player needs to know they have found something."""
        return f"mythical {self.fish.called}" if self.mythical else self.fish.called

    def _opening(self, _choice=None):
        opening = ("A mythical {0} appeared!" if self.mythical
                   else "A wild {0} appeared!")
        self._ask(opening.format(self.called if not self.mythical
                                 else self.fish.called),
                  (self.CATCH_ANSWER, self.RUN_ANSWER), self._answered)

    def _answered(self, choice):
        if choice == self.CATCH_ANSWER:
            self._caught()
        elif choice == self.RUN_ANSWER:
            self._really_run()
        else:
            # Backed out of the menu with escape, which is not an answer to
            # anything - ask again rather than leaving the scene silent.
            self._opening()

    def _really_run(self):
        """Running is checked, because it is the one answer that throws the
        fish away, and nobody means to press it twice."""
        def answered(choice):
            if choice == self.YES:
                self._ran()
            else:
                self._opening()
        self._ask(f"Are you sure you want to give up catching "
                  f"the {self.called}?", (self.YES, self.NO), answered)

    def _caught(self):
        self.settled = True
        self.emitter.burst(self.fish_sprite.center_x, self.fish_sprite.center_y,
                            (255, 245, 200), count=22, speed=(70, 170))
        self.fish_list.clear()
        self._ask(f"{self.called.capitalize()} was caught!", (self.OK,),
                  lambda choice: self._leave(caught=True))

    def _ran(self):
        """Given up on. The message says so and the scene then sees itself
        out: the player has already said what they wanted twice, and a third
        button that only agrees with them is a button that does nothing.

        No options on the box, so it reads as a parting line rather than a
        question. A key or a click only hurries it along - the message stays
        up through the fade either way, instead of blinking off first."""
        self.settled = True
        self.fish_list.clear()
        self.leaving_in = self.AWAY_SECONDS
        self._ask("You got away safely!", (), lambda choice: None)

    def _leave(self, caught):
        """Down to black, and then the island takes the window back."""
        self.leaving_in = 0.0
        self.fade.to_black(lambda: self.island.came_back(caught))

    # -- the arcade view ------------------------------------------------------
    def on_show_view(self):
        """Every encounter opens the same way: from black, with the fish
        being announced.

        The track is picked up rather than started, because the island put
        it on as the screen was closing - a second or so ago now. Started
        here it would only carry on from where that left it; restarted here
        it would jump back to the top of a bar the player has already heard
        the beginning of. Reached any other way - a scene built without an
        island in front of it - there is nothing playing and this begins
        it, from the top."""
        arcade.set_background_color(arcade.color.SKY_BLUE)
        self.music.start()
        self.fade.from_black()
        self._opening()

    def on_hide_view(self):
        """The track belongs to the encounter: it runs from meeting the fish
        to landing it or letting it go, and no further."""
        self.music.stop()

    def on_draw(self):
        self.clear()
        if self.backdrop:
            self.backdrop.draw()
        else:
            draw_gradient_sky()
            draw_sun()
            draw_cloud(220, 540)
            draw_dithered_ground()
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0,
                                              self.PAINTED_WATER_TOP,
                                              (60, 120, 170, 180))
        self.fish_list.draw()
        self.fisherman.draw_shadow()
        self.player_list.draw()
        self.emitter.draw()

        draw_scene_title(f"Day {self.state.day} - Catching")
        if self.dialogue:
            self.dialogue.draw()
        self.fade.draw()

    def on_update(self, dt):
        self.elapsed += dt
        self.music.keep_going(dt)
        if self.leaving_in > 0:
            self.leaving_in -= dt
            if self.leaving_in <= 0:
                self._leave(caught=False)
        self.fade.update(dt)
        self.fisherman.update_animation(dt)
        self.emitter.update(dt)
        # The fish rides up and down where it sits. Two sprites stood
        # perfectly still facing each other is a screenshot, not a scene.
        self.fish_sprite.center_y = (self.FISH_SPOT[1]
                                     + math.sin(self.elapsed * self.BOB_SPEED)
                                     * self.BOB_HEIGHT)
        if self.shine and self.fish_list:
            self.fish_sprite.texture = self.shine[FishArt.shine_frame(self.elapsed)]

    def on_mouse_motion(self, x, y, dx, dy):
        if self.dialogue:
            self.dialogue.on_mouse_motion(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        # Nothing here but the conversation, and nothing at all once the
        # answer is in and the screen is on its way down.
        if self.leaving_in > 0:
            self._leave(caught=False)
        elif self.dialogue and not self.fade.busy:
            self.dialogue.on_mouse_press(x, y, button)

    def on_key_press(self, key, modifiers):
        if self.leaving_in > 0:
            self._leave(caught=False)
        elif self.dialogue and not self.fade.busy:
            self.dialogue.on_key_press(key)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
    window.show_view(TitleScene())
    arcade.run()


if __name__ == "__main__":
    main()