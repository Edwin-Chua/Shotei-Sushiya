"""
The player character: an 8-direction animated sprite cut out of a single
drawn pose sheet.

Moved from the scene2 prototype (run.py) with no change to the animation,
movement or keying maths - only the names, which have been made
character-neutral (CHARACTER_* rather than FISHERMAN_*) because this is
the shared player module for all four scenes and the protagonist is
Shōtei, a chef, not only a fisherman. The one stance name left alone is
"rod": it is a real set of drawings in the sheet, so renaming it would
only desync the code from the art.

What the pipeline does, start to finish:

  1. key_checkerboard() (core/art.py) reads the sheet. Both sheets arrived
     as flat exports with their transparency baked onto a grey/white
     checkerboard, so it is resampled back down to the 400x400 grid the
     art was really drawn at, every neutral-grey pixel lighter than the
     outlines is marked, and only the marked pixels joined to the edge of
     the sheet are cleared - which is what keeps the whites of the eyes
     and the pale highlights on the shirt from being punched out too.
  2. _sheet_frame() lifts one pose per 50x50 cell, grown outwards from the
     middle of the cell rather than cropped out of it, so a rod leaning
     into the next cell comes along with its owner.
  3. _register_on_boots() / _pad_to_height() hang every pose off the same
     point - the boots - and give them all one height, so turning on the
     spot or drawing the rod does not shuffle the character up, down or
     sideways.
  4. _cache_texture() nearest-neighbour upscales each pose and saves it as
     a real PNG in generated_assets/scaled/, which is what Arcade loads.

Public surface:
    get_character_art(which)     - one character's stances, loaded once
    DirectionalCharacter         - the sprite itself
    direction_from_vector(...)   - input vector -> one of the 8 rotations
    DIRECTION_VECTORS            - the 8 rotations as unit vectors
    CHARACTER_STANCES            - stance name -> its 8-way pose table
"""

import math
import os
import random

import arcade
import numpy as np
from PIL import Image

from core.art import build_texture, key_checkerboard, flood_from, _opaque_runs
from core.constants import (
    SCALED_DIR,
    FISHERMEN,
    DEFAULT_FISHERMAN,
    PROJECT_DIR,
)


# ---------------------------------------------------------------------------
# The character's pose sheet - assets/characters/<who>/<who>.jpeg|png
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
CHARACTER_IDLE_POSES = {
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
CHARACTER_ROD_POSES = {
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
CHARACTER_WALK_POSES = {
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
CHARACTER_JUMP_POSES = {
    "south":        [(6, 3, False)],
    "south-east":   [(6, 3, False)],
    "east":         [(6, 3, False)],
    "north-east":   [(6, 3, False)],
    "north":        [(6, 3, False)],
    "north-west":   [(6, 3, True)],
    "west":         [(6, 3, True)],
    "south-west":   [(6, 3, True)],
}

CHARACTER_STANCES = {
    "idle": CHARACTER_IDLE_POSES,
    "rod": CHARACTER_ROD_POSES,
    "walk": CHARACTER_WALK_POSES,
    "jump": CHARACTER_JUMP_POSES,
}

# Poses that are not a facing direction at all, only ever shown head-on.
CHARACTER_EXTRA_POSES = {
    "catch": (5, 4, False),   # his fish, held up by the gills for the camera
}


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


def load_character_sheet(path, prefix):
    """Build one character's stances out of their pose sheet. Comes back
    empty if the sheet is missing, which is the caller's cue to fall back to
    the procedural stand-in.

    `prefix` names the cached cut-outs, so two characters drawn to the same
    layout do not write over each other in generated_assets/."""
    art = CharacterArt()
    if not os.path.isfile(path):
        return art
    sheet = key_checkerboard(path, (SHEET_NATIVE, SHEET_NATIVE))

    # Cut every drawing he needs before sizing any of them, because they all
    # have to end up the same height as each other.
    cut = {}
    for stance, table in CHARACTER_STANCES.items():
        for direction, cells in table.items():
            cut[stance, direction] = [_register_on_boots(_sheet_frame(sheet, *cell))
                                      for cell in cells]
    for name, cell in CHARACTER_EXTRA_POSES.items():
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

    for stance in CHARACTER_STANCES:
        for direction in CHARACTER_STANCES[stance]:
            art.add(stance, direction,
                    build((stance, direction), f"{prefix}_{stance}_{direction}"))
    for name in CHARACTER_EXTRA_POSES:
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
        self._footstep_wait = max(0.0, getattr(self, '_footstep_wait', 0.0) - dt)
        self.is_walking = not (dx == 0 and dy == 0)
        if not self.is_walking:
            self._footstep_wait = 0.0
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
                if self.held != 'jump' and self._footstep_wait <= 0:
                    from core.audio import get_footstep_sound
                    get_footstep_sound().play(stop_after=0.24)
                    self._footstep_wait = math.pi / 11.0
                return True
        self._footstep_wait = 0.0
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


def texture_character_fallback():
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


_CHARACTER_ART = {}


def get_character_art(which=DEFAULT_FISHERMAN):
    """Load one character's 8 rotations once and reuse them - a scene may be
    rebuilt every in-game day, and re-keying a sheet each time would be
    wasted work. Kept per character, since the player may go back to the
    title and pick the other one. The drawn sheet if it is there, the
    stand-in if not."""
    if which not in _CHARACTER_ART:
        _, path = FISHERMEN.get(which, FISHERMEN[DEFAULT_FISHERMAN])
        art = load_character_sheet(path, which)
        if not art:
            print(f"{os.path.relpath(path, PROJECT_DIR)} not found - "
                  "using the procedural stand-in.")
            texture = texture_character_fallback()
            stand_in = Pose([texture], (0.0, texture.height * 0.4), 0.0,
                            texture.height / 2, texture.width * 0.40)
            for direction in DIRECTION_VECTORS:
                art.add("rod", direction, stand_in)
        _CHARACTER_ART[which] = art
    return _CHARACTER_ART[which]
