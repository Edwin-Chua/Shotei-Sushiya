"""The stove: gyudon, a bowl of rice topped with seared beef and an egg.

Three steps around one frying pan:
    SearStep    drag three slices of beef into the pan and flip each one as
                it browns, before it chars; then pour in the sauce
    EggStep     crack an egg into the pan as the needle crosses the middle
    SlideStep   drag the pan over the bowl of rice and tip it just far
                enough to slide everything in

The rules and their scoring live in gyudon_rules.py. This file draws the
pan and what is in it, turns input into those rules, and adds the effects.
The fried egg is drawn in code, so that its white can set from clear to
opaque.
"""

import math
import random
import time
from dataclasses import replace

import arcade
from PIL import Image, ImageDraw

from game.locations.kitchen import art, sounds
from game.locations.kitchen import events as ev
from game.locations.kitchen.fire import jet_cells
from game.locations.kitchen.fx import presets
from game.locations.kitchen.fx.fire import PixelFire
from game.locations.kitchen.panel import AQUA, BAND, CREAM, GOLD, INK, draw_label, ease_out_back
from game.locations.kitchen.scoring import GRADES
from game.locations.kitchen.stations import gyudon_rules as rules
from game.locations.kitchen.stations.base import StationPanel, Step
from game.locations.kitchen.stations.kama import Trickle

# Particles made for the gyudon.
SAUCE_DROP = replace(presets.JUICE, life=(0.42, 0.5), speed=(40, 80), angle=-90, spread=4,
                     gravity=1400, tint=(92, 50, 24), opacity=0.95, count=1, jitter=4)
SAUCE_SPLASH = replace(presets.JUICE, tint=(110, 62, 30), count=16)
STEAM_BLAST = replace(presets.STEAM_JET, spread=35, count=60, jitter=30)
STEAM_CLOUD = replace(presets.STEAM, speed=(40, 110), spread=50, jitter=70, count=30)
EGG_SPLASH = replace(presets.JUICE, tint=(250, 248, 240), count=10)
SHELL_BITS = replace(presets.DICE, tint=(236, 222, 196), count=10)
SIMMER = replace(presets.FOAM, speed=(4, 14), gravity=0, tint=(214, 168, 120), count=1)
EGG_BUBBLES = replace(presets.FOAM, speed=(2, 8), gravity=0, count=1, jitter=2)

# Where things sit in the panel, as fractions of its area. The burner is
# painted into the backdrop; the beef waits on the worktop to its left (the
# bowl takes its place later) and the sauce on the worktop to its right.
BURNER = (0.510, 0.367)     # the middle of the painted grate
BEEF_PLATE = (0.170, 0.370)
BOWL = (0.205, 0.300)
SAUCE_REST = (0.820, 0.400)
PAN_LIFT = 24               # px the middle of the pan's inside sits above the grate's

# The pan picture, drawn PAN_WIDTH px wide, handle and all. Measured on it as
# fractions of the trimmed picture from its middle (y up): the middle of its
# inside, half the inside's width, the end of the handle and the lowest row.
# Tipped, the food slides out over the lip away from the handle.
PAN_WIDTH = 480
PAN_INSIDE = (-0.07, -0.10)
PAN_INSIDE_HALF_WIDTH = 0.27
PAN_HANDLE = (0.38, 0.19)
PAN_BOTTOM = -0.41
FIRE_DROP = 10              # px the flames start below the pan

# Prop sizes, canvas px.
SLICE_WIDTH = 96
PLATE_HEIGHT = 140
JUG_HEIGHT = 120
EGG_HEIGHT = 96
SHELL_HEIGHT = 56
BOWL_WIDTH = 172            # every bowl picture, so the bowl stays the same size as it fills
BOWL_BASE = 75              # px below the bowl's spot that it stands on
# The tip of the jug's spout, as fractions of its picture from the middle
# (y up). The spout points left.
JUG_SPOUT = (-0.46, 0.30)

# Where the three slices lie, and the egg, px from the middle of the pan's
# inside.
SPOTS = ((-72, 26), (72, 26), (0, -34))
EGG_SPOT = (0, 4)

SAUCE_GLAZE = (0.86, 0.74, 0.62)    # a slice's colour is multiplied by this once sauced
TOP_SHARE = 0.5                     # the side facing up browns this much as fast
CLEAR_WHITE = (150, 185, 255)       # raw egg white: clear and bluish
WARNING = (255, 140, 110)

# The size of the black box shown while a picture is still missing.
STAND_IN_SIZES = {"frying_pan_empty": (480, 360), "beef_slice_raw": (104, 64),
                  "beef_plate": (226, 170), "sauce_jug": (110, 120),
                  "eggshell_halves": (56, 56), "bowl_empty": (172, 150),
                  "bowl_rice": (172, 150)}

# The egg drawn in code, in chunky pixels.
EGG_PIXEL = 4
EGG_EDGE = (238, 222, 186, 255)     # a faintly golden fried edge
YOLK = (250, 178, 36, 255)
YOLK_RIM = (214, 126, 22, 255)
YOLK_SHINE = (255, 234, 156, 255)
YOLK_RUN = (247, 196, 92, 200)

_textures = {}


def _clamp(t):
    return min(max(t, 0.0), 1.0)


def _ease_out(t):
    return 1.0 - (1.0 - _clamp(t)) ** 3


def _ease_in(t):
    return _clamp(t) ** 2


def _smooth(t):
    t = _clamp(t)
    return t * t * (3 - 2 * t)


def _mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def rotate(dx, dy, angle):
    """(dx, dy) turned `angle` degrees clockwise, the way arcade turns a
    picture."""
    turn = math.radians(angle)
    return (dx * math.cos(turn) + dy * math.sin(turn),
            -dx * math.sin(turn) + dy * math.cos(turn))


def bezier(start, control, end, t):
    """The point t of the way along a quadratic Bezier curve."""
    u = 1.0 - t
    return (u * u * start[0] + 2 * u * t * control[0] + t * t * end[0],
            u * u * start[1] + 2 * u * t * control[1] + t * t * end[1])


def pop_scale(t):
    """0.6, up past full size to 1.12, then back to 1: the dish popping in."""
    if t < 0.6:
        return 0.6 + 0.52 * _ease_out(t / 0.6)
    return 1.12 - 0.12 * _smooth((t - 0.6) / 0.4)


# ==========================================================================
# Pictures
# ==========================================================================
def picture(name, height=None, width=None):
    """A prop scaled to `height` px tall (or `width` px wide), or a black box
    while the picture is missing."""
    key = (name, height, width)
    if key not in _textures:
        if art.exists(name):
            image = art.trimmed_image(name)
            if width is not None:
                size = (width, max(1, round(image.height * width / image.width)))
            else:
                size = (max(1, round(image.width * height / image.height)), height)
            image = image.resize(size, Image.NEAREST)
        else:
            art._report_missing(name)
            side = height or width
            image = art.stand_in_image(name, STAND_IN_SIZES.get(name, (side, side)))
        _textures[key] = arcade.Texture(image, hash=f"kitchen-gyudon-{name}-{height}-{width}")
    return _textures[key]


def pan_texture():
    return picture("frying_pan_empty", width=PAN_WIDTH)


def slice_texture():
    return picture("beef_slice_raw", width=SLICE_WIDTH)


def shell_textures():
    """The two halves of the cracked shell, cut from the 2 x 1 sheet."""
    if "shells" not in _textures:
        name = "eggshell_halves"
        if art.exists(name):
            sheet = Image.open(art.path(name)).convert("RGBA")
            half = sheet.width // 2
            halves = []
            for cell in (sheet.crop((0, 0, half, sheet.height)),
                         sheet.crop((half, 0, half * 2, sheet.height))):
                box = cell.getchannel("A").getbbox()
                cell = cell.crop(box) if box else cell
                width = max(1, round(cell.width * SHELL_HEIGHT / cell.height))
                halves.append(cell.resize((width, SHELL_HEIGHT), Image.NEAREST))
        else:
            art._report_missing(name)
            halves = [art.stand_in_image(name, STAND_IN_SIZES[name])] * 2
        _textures["shells"] = [arcade.Texture(image, hash=f"kitchen-gyudon-shell-{index}")
                               for index, image in enumerate(halves)]
    return _textures["shells"]


def egg_white_texture(seed):
    """The egg white: an uneven blob in chunky pixels with a faintly golden
    fried edge. It is drawn white; the set tints it from clear."""
    key = ("egg_white", seed)
    if key not in _textures:
        width, height = 38, 24
        rng = random.Random(seed)
        waves = [(rng.uniform(0.02, 0.05), lobes, rng.uniform(0, math.tau)) for lobes in (2, 3, 5)]
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        pixels = image.load()
        for y in range(height):
            for x in range(width):
                dx = (x + 0.5) / (width / 2) - 1
                dy = (y + 0.5) / (height / 2) - 1
                angle = math.atan2(dy, dx)
                edge = 0.84 + sum(size * math.sin(lobes * angle + phase)
                                  for size, lobes, phase in waves)
                reach = math.hypot(dx, dy)
                if reach <= edge:
                    pixels[x, y] = EGG_EDGE if reach > edge - 0.14 else (255, 255, 255, 255)
        image = image.resize((width * EGG_PIXEL, height * EGG_PIXEL), Image.NEAREST)
        _textures[key] = arcade.Texture(image, hash=f"kitchen-egg-white-{seed}")
    return _textures[key]


def yolk_texture(broken):
    """A round yolk with a shine, or a broken one smeared across the white."""
    key = ("yolk", broken)
    if key not in _textures:
        if broken:
            image = Image.new("RGBA", (17, 9), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.ellipse((5, 1, 16, 7), fill=YOLK_RUN)
            draw.ellipse((0, 2, 9, 8), fill=YOLK)
        else:
            image = Image.new("RGBA", (11, 8), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.ellipse((0, 0, 10, 7), fill=YOLK, outline=YOLK_RIM)
            draw.rectangle((3, 2, 4, 2), fill=YOLK_SHINE)
        image = image.resize((image.width * EGG_PIXEL, image.height * EGG_PIXEL), Image.NEAREST)
        _textures[key] = arcade.Texture(image, hash=f"kitchen-yolk-{broken}")
    return _textures[key]


def draw_doneness_ring(x, y, doneness, clock, radius=22):
    """A small ring that fills clockwise as a slice browns, with the gold
    zone to flip it in marked on its track."""
    low, high, _stars = rules.FLIP_WINDOWS[0]
    size = radius * 2
    arcade.draw_circle_filled(x, y, radius + 7, BAND)
    arcade.draw_arc_outline(x, y, size, size, (*CREAM, 70), 0, 360, 6)
    arcade.draw_arc_outline(x, y, size, size, GOLD, 90 - 360 * high, 90 - 360 * low, 7)
    in_zone = low <= doneness <= high
    colour = GOLD if in_zone else (WARNING if doneness > high else CREAM)
    if doneness > 0:
        arcade.draw_arc_outline(x, y, size - 12, size - 12, colour, 90 - 360 * doneness, 90, 5)
    if in_zone:
        pulse = 0.5 + 0.5 * math.sin(clock * 14)
        arcade.draw_circle_outline(x, y, radius + 10 + 3 * pulse, (*GOLD, int(120 + 120 * pulse)), 3)


def draw_bubble(context, speaker, line):
    """A speech bubble in the top corner of the panel. It stands in for the
    parents' own bubbles until they are in the kitchen."""
    _left, _bottom, right, top = context.area
    box_right, box_top = right - 40, top - 90
    box_left, box_bottom = box_right - 560, box_top - 80
    arcade.draw_triangle_filled(box_left + 60, box_bottom, box_left + 100, box_bottom,
                                box_left + 40, box_bottom - 30, CREAM)
    arcade.draw_lrbt_rectangle_filled(box_left, box_right, box_bottom, box_top, CREAM)
    arcade.draw_lrbt_rectangle_outline(box_left, box_right, box_bottom, box_top, INK, 3)
    draw_label(f'{speaker}: "{line}"', (box_left + box_right) / 2, (box_bottom + box_top) / 2,
               INK, 20)


# ==========================================================================
# The pan and what is in it
# ==========================================================================
class FriedEgg:
    """The egg once it is in the pan. Its white sets from clear and bluish
    to opaque white over SET_SECONDS."""

    SET_SECONDS = 2.0

    def __init__(self, broken, seed=0, age=0.0):
        self.broken = broken
        self.seed = seed
        self.age = age

    @property
    def set_amount(self):
        return _clamp(self.age / self.SET_SECONDS)

    def draw(self, x, y, scale=1.0, angle=0.0):
        t = self.set_amount
        white = egg_white_texture(self.seed)
        arcade.draw_texture_rect(white, arcade.XYWH(x, y, white.width * scale, white.height * scale),
                                 color=arcade.types.Color(*_mix(CLEAR_WHITE, (255, 255, 255), t), 255),
                                 alpha=round(120 + 135 * t), angle=angle, pixelated=True)
        yolk = yolk_texture(self.broken)
        dx, dy = rotate(-6 * scale, 4 * scale, angle)
        arcade.draw_texture_rect(yolk, arcade.XYWH(x + dx, y + dy, yolk.width * scale,
                                                   yolk.height * scale),
                                 angle=angle, pixelated=True)


class PanSlice:
    """A slice of beef in the pan: its rules, where it lies, and its flip."""

    FLIP_SECONDS = 0.25     # turning over: squashed flat at the middle
    DROP_SECONDS = 0.15     # falling onto the pan from DROP px above
    DROP = 14

    def __init__(self, spot):
        self.beef = rules.BeefSlice()
        self.spot = spot
        self.turning = None     # seconds into the flip, while it turns over
        self.seared = None      # the colour of the cooked side, once flipped
        self.landed = 0.0       # seconds since it landed
        self.smoke = Trickle()

    def start_flip(self):
        self.turning = 0.0
        self.seared = rules.browning(self.beef.doneness)

    def update(self, dt):
        self.landed += dt
        if self.turning is not None:
            self.turning += dt
            if self.turning >= self.FLIP_SECONDS:
                self.turning = None

    @property
    def tint(self):
        """The cooked side once it has turned over; before that the side
        facing up, which browns more slowly."""
        if self.seared is not None and (self.turning is None
                                        or self.turning >= self.FLIP_SECONDS / 2):
            return self.seared
        return rules.browning(TOP_SHARE * self.beef.doneness)

    def draw(self, x, y, scale=1.0, angle=0.0, sauce=0.0):
        texture = slice_texture()
        squash = 1.0
        if self.turning is not None:
            squash = max(0.05, abs(math.cos(math.pi * self.turning / self.FLIP_SECONDS)))
        lift = self.DROP * max(0.0, 1.0 - self.landed / self.DROP_SECONDS)
        tint = tuple(round(colour * (1 + (glaze - 1) * sauce))
                     for colour, glaze in zip(self.tint, SAUCE_GLAZE))
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y + lift * scale, texture.width * scale,
                                                      texture.height * scale * squash),
                                 color=arcade.types.Color(*tint, 255), angle=angle, pixelated=True)


class Pan:
    """The frying pan, the flame under it and the food in it, shared by the
    three steps."""

    def __init__(self, context):
        burner_x, burner_y = context.at(*BURNER)
        self.home = (burner_x, burner_y + PAN_LIFT)     # the middle of its inside, on the burner
        self.x, self.y = self.home
        self.angle = 0.0            # degrees clockwise; tipping it is negative
        self.lean = 0.0             # px the food has slid towards the lip
        texture = pan_texture()
        middle_y = self.home[1] - PAN_INSIDE[1] * texture.height
        self.fire_at = (burner_x, middle_y + PAN_BOTTOM * texture.height - FIRE_DROP)
        self.fire = PixelFire(height=12, burns=jet_cells(80, 15, 65))
        self.flame = 0.0            # 0-1, how high the gas is
        self.slices = []
        self.egg = None
        self.sauce = 0.0            # 0-1, how much of the sauce is in
        self.food_in = True         # False once it has slid into the bowl
        self.sizzle = sounds.Loop("sizzle_loop")
        self.simmer = Trickle()

    def update(self, dt):
        self.fire.update(dt, self.flame)
        for piece in self.slices:
            piece.update(dt)
        if self.egg is not None:
            self.egg.age += dt

    # -- points on the pan, wherever it is and however it is tipped ----------
    def _point(self, fraction_x, fraction_y):
        texture = pan_texture()
        dx, dy = rotate((fraction_x - PAN_INSIDE[0]) * texture.width,
                        (fraction_y - PAN_INSIDE[1]) * texture.height, self.angle)
        return self.x + dx, self.y + dy

    def handle(self):
        return self._point(*PAN_HANDLE)

    def food_centre(self):
        dx, dy = rotate(-self.lean, 0.0, self.angle)
        return self.x + dx, self.y + dy

    @property
    def on_burner(self):
        return math.dist((self.x, self.y), self.home) < 4

    def heat_region(self):
        """Heat shimmer over the burner, as strong as the flame."""
        x, y = self.home
        return (x - 210, y - 50, 420, 300, 1.2 * self.flame)

    def emit_simmer(self, dt, fx):
        """Sauce bubbling in the pan, once it is in."""
        if fx is None or self.sauce <= 0 or not self.food_in:
            return
        for _ in range(self.simmer.take(6 * self.sauce, dt)):
            fx.screen.burst(SIMMER, self.x + random.uniform(-110, 110),
                            self.y + random.uniform(-50, 40))

    # -- drawing ---------------------------------------------------------------
    def draw(self, effects=True):
        if effects and not self.on_burner:
            self.fire.draw(*self.fire_at)       # lifted off: the flame is behind it
        texture = pan_texture()
        # The picture's middle goes wherever puts the middle of its inside on (x, y).
        middle_x, middle_y = self._point(0.0, 0.0)
        arcade.draw_texture_rect(texture, arcade.XYWH(middle_x, middle_y, texture.width,
                                                      texture.height),
                                 angle=self.angle, pixelated=True)
        if effects and self.on_burner:
            # In front of the pan's base: the flames lick up round it.
            self.fire.draw(*self.fire_at)
        if self.food_in:
            self.draw_food(*self.food_centre(), angle=self.angle)

    def draw_food(self, x, y, scale=1.0, angle=0.0):
        """The slices and the egg as one group, its middle on (x, y)."""
        for piece in self.slices:
            dx, dy = rotate(piece.spot[0] * scale, piece.spot[1] * scale, angle)
            piece.draw(x + dx, y + dy, scale, angle, self.sauce)
        if self.egg is not None:
            dx, dy = rotate(EGG_SPOT[0] * scale, EGG_SPOT[1] * scale, angle)
            self.egg.draw(x + dx, y + dy, scale, angle)


# ==========================================================================
# Steps
# ==========================================================================
class GyudonStep(Step):
    def __init__(self, pan):
        super().__init__()
        self.pan = pan

    @property
    def fx(self):
        """The effects layer while effects are on, else None."""
        fx = self.context.fx if self.context is not None else None
        return fx if fx is not None and fx.enabled else None

    def finish(self, stars, perfect=None, **details):
        super().finish(stars, perfect, **details)
        self.context.heat = []

    def silence(self):
        self.pan.sizzle.stop()

    def _fraction(self, x, y):
        """A canvas point as fractions of the panel area, for the ghost hand."""
        left, bottom, right, top = self.context.area
        return ((x - left) / (right - left), (y - bottom) / (top - bottom))


class SearStep(GyudonStep):
    id = "gyudon_sear"
    title = "Sear the beef"
    GRAB = 110              # px from the plate's middle that picks up a slice
    REACH = 190             # px from the pan's middle a slice may be let go
    HIT = (60, 40)          # half a slice's size, for clicking it
    RING_RISE = 50          # px above its slice a doneness ring floats
    JUG_IN_SECONDS = 0.4    # the jug sliding in once every slice is cooked
    JUG_SLIDE = 260         # px it slides in from
    POUR_SECONDS = 1.2      # over to the pan, tip, pour, tip back
    POUR_START, POUR_STOP = 0.45, 0.95
    POUR_AT = (150, 200)    # px from the pan's middle the jug pours from
    POUR_TIP = -55          # degrees: the spout down
    SIMMER_SECONDS = 1.0    # after the pour, before the stars
    SURGE_SECONDS = 1.5     # the sizzle's surge dying back down
    CHAR_SMOKE_SECONDS = 2.5
    BUBBLE_SECONDS = 2.4

    def on_start(self):
        pan = self.pan
        pan.slices, pan.egg, pan.sauce = [], None, 0.0
        pan.flame = 0.7
        self.carrying = None        # where the slice being dragged is
        self.jug = None             # seconds since the jug appeared
        self.pouring = None         # seconds into the pour
        self.simmering = None       # seconds since the pour ended
        self.surge = 0.0
        self.bubble = None          # [speaker, line, seconds left]
        self.char_smoke = {}        # charred slice -> seconds of black smoke left
        self.spits = Trickle()
        self.stream = Trickle()

    # -- what the panel shows ------------------------------------------------
    @property
    def instruction(self):
        if self.pouring is not None or self.simmering is not None:
            return ""
        if self.jug is not None:
            return "Click the sauce jug to pour it in"
        if len(self.pan.slices) < len(SPOTS):
            return "Drag the beef into the pan - flip each slice when its ring is in the gold"
        return "Click each slice to flip it when its ring is in the gold"

    @property
    def demo(self):
        x, y = self.pan.home
        return ("drag", [BEEF_PLATE, self._fraction(x + SPOTS[0][0], y + SPOTS[0][1])])

    # -- where things are ------------------------------------------------------
    def _slice_at(self, piece):
        return self.pan.x + piece.spot[0], self.pan.y + piece.spot[1]

    def jug_place(self):
        """Where the jug is: (x, y, degrees tipped, alpha)."""
        rest_x, rest_y = self.context.at(*SAUCE_REST)
        pour_x, pour_y = self.pan.home[0] + self.POUR_AT[0], self.pan.home[1] + self.POUR_AT[1]
        if self.simmering is not None:
            # Poured: back off to the right, fading.
            t = _smooth(self.simmering / 0.35)
            return (pour_x + (rest_x + self.JUG_SLIDE - pour_x) * t, pour_y + (rest_y - pour_y) * t,
                    0.0, int(255 * (1 - t)))
        if self.pouring is None:
            t = _ease_out(self.jug / self.JUG_IN_SECONDS)
            return rest_x + self.JUG_SLIDE * (1 - t), rest_y, 0.0, int(255 * t)
        t = self.pouring
        move = _smooth(t / 0.3)
        if t < 0.3:
            angle = 0.0
        elif t < self.POUR_STOP:
            angle = self.POUR_TIP * _smooth((t - 0.3) / 0.15)
        else:
            angle = self.POUR_TIP * (1 - _smooth((t - self.POUR_STOP) / 0.25))
        return rest_x + (pour_x - rest_x) * move, rest_y + (pour_y - rest_y) * move, angle, 255

    def spout(self):
        x, y, angle, _alpha = self.jug_place()
        jug = picture("sauce_jug", height=JUG_HEIGHT)
        dx, dy = rotate(JUG_SPOUT[0] * jug.width, JUG_SPOUT[1] * jug.height, angle)
        return x + dx, y + dy

    # -- input ---------------------------------------------------------------
    def on_mouse_press(self, x, y, button, modifiers):
        if self.jug is not None:
            if self.pouring is None and self.simmering is None and self.jug >= self.JUG_IN_SECONDS / 2:
                jug_x, jug_y, _angle, _alpha = self.jug_place()
                if math.hypot(x - jug_x, y - jug_y) <= 90:
                    self.pouring = 0.0
            return
        for piece in self.pan.slices:
            if not piece.beef.flipped:
                slice_x, slice_y = self._slice_at(piece)
                if abs(x - slice_x) <= self.HIT[0] and abs(y - slice_y) <= self.HIT[1]:
                    self._flip(piece)
                    return
        if len(self.pan.slices) < len(SPOTS):
            plate_x, plate_y = self.context.at(*BEEF_PLATE)
            if math.hypot(x - plate_x, y - plate_y) <= self.GRAB:
                self.carrying = (x, y)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.carrying is not None:
            self.carrying = (x, y)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.carrying is None:
            return
        self.carrying = None
        pan = self.pan
        if math.hypot(x - pan.x, y - pan.y) > self.REACH:
            return          # let go off the pan: the slice goes back on the plate
        taken = {piece.spot for piece in pan.slices}
        free = [spot for spot in SPOTS if spot not in taken]
        if free:
            self._land(min(free, key=lambda spot: math.hypot(x - pan.x - spot[0],
                                                             y - pan.y - spot[1])))

    def _land(self, spot):
        piece = PanSlice(spot)
        self.pan.slices.append(piece)
        sounds.play("sizzle_burst", random.uniform(0.95, 1.05))
        if self.fx is not None:
            x, y = self._slice_at(piece)
            self.fx.screen.burst(presets.OIL_SPLATTER, x, y, count=8)
            self.fx.screen.burst(presets.SMOKE, x, y + 10, count=3)
            self.fx.shake_screen(2)

    def _flip(self, piece):
        stars = piece.beef.flip()
        if stars is None:
            return
        piece.start_flip()
        sounds.play("oil_pop", random.uniform(0.95, 1.05))
        x, y = self._slice_at(piece)
        if self.fx is not None:
            self.fx.screen.burst(presets.OIL_SPLATTER, x, y, count=6)
            self.fx.pop(f"{GRADES[stars]}!", x, y + 80, GOLD if stars == 3 else CREAM)
        if stars == 3:
            self.context.events.emit(ev.PERFECT, station=self.context.station_id,
                                     step=self.id, kind="flip")

    def _char(self, piece):
        """Left too long: it flips itself, black and smoking."""
        piece.start_flip()
        self.char_smoke[piece] = self.CHAR_SMOKE_SECONDS
        self.bubble = ["Dad", "*cough* ...smoky!", self.BUBBLE_SECONDS]
        sounds.play("cough")
        self.context.events.emit(ev.BEEF_CHARRED, station=self.context.station_id)
        if self.fx is not None:
            x, y = self._slice_at(piece)
            self.fx.screen.burst(presets.BLACK_SMOKE, x, y + 10, count=10)
            self.fx.pop("Charred!", x, y + 80, WARNING)
            self.fx.shake_screen(3)

    def force_perfect(self):
        """The presenter's skip: three slices flipped in the gold, sauced."""
        pan = self.pan
        pan.slices = []
        for spot in SPOTS:
            piece = PanSlice(spot)
            piece.landed = 1.0
            piece.beef.doneness = 0.79
            piece.beef.flip()
            piece.beef.since_flip = rules.SECOND_SIDE_SECONDS
            piece.seared = rules.browning(piece.beef.doneness)
            pan.slices.append(piece)
        pan.sauce = 1.0
        self.carrying = self.jug = self.pouring = self.simmering = None
        self._finish(presenter=True)

    def _finish(self, **extra):
        beef = [piece.beef for piece in self.pan.slices]
        self.finish(rules.sear_stars(beef), flips=[b.stars for b in beef],
                    charred=sum(1 for b in beef if b.charred), **extra)

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        pan, fx = self.pan, self.fx
        for piece in pan.slices:
            if piece.beef.update(dt):
                self._char(piece)
        browning = [piece for piece in pan.slices if not piece.beef.flipped]
        cooking = [piece for piece in pan.slices if not piece.beef.done]

        # The sizzle grows with every slice still cooking.
        self.surge = max(0.0, self.surge - dt / self.SURGE_SECONDS)
        pan.sizzle.set(max(len(cooking) / len(SPOTS), 0.25 if pan.slices else 0.0, self.surge))
        self.context.heat = [pan.heat_region()]
        for piece in list(self.char_smoke):
            self.char_smoke[piece] -= dt
            if self.char_smoke[piece] <= 0:
                del self.char_smoke[piece]
        if fx is not None:
            self._smoke(dt, fx, browning)
        pan.emit_simmer(dt, fx)
        if self.bubble is not None:
            self.bubble[2] -= dt
            if self.bubble[2] <= 0:
                self.bubble = None

        if self.jug is None:
            if len(pan.slices) == len(SPOTS) and all(piece.beef.done for piece in pan.slices):
                self.jug = 0.0
        elif self.pouring is None and self.simmering is None:
            self.jug += dt
        if self.pouring is not None:
            self._pour(dt)
        elif self.simmering is not None:
            self.simmering += dt
            if self.simmering >= self.SIMMER_SECONDS:
                self._finish()

    def _smoke(self, dt, fx, browning):
        """Thin smoke off each slice still browning, thicker as it browns;
        black smoke off a charred one; now and then a spit of oil."""
        for piece in browning:
            x, y = self._slice_at(piece)
            for _ in range(piece.smoke.take(0.6 + 2.4 * piece.beef.doneness, dt)):
                fx.screen.burst(presets.SMOKE, x + random.uniform(-30, 30), y + 12, count=1)
        for piece in self.char_smoke:
            x, y = self._slice_at(piece)
            for _ in range(piece.smoke.take(5.0, dt)):
                fx.screen.burst(presets.BLACK_SMOKE, x + random.uniform(-25, 25), y + 12, count=1)
        if browning:
            for _ in range(self.spits.take(0.8 * len(browning), dt)):
                x, y = self._slice_at(random.choice(browning))
                fx.screen.burst(presets.OIL_SPLATTER, x, y, count=2)

    def _pour(self, dt):
        before = self.pouring
        self.pouring += dt
        if before < self.POUR_START <= self.pouring:
            self._sauce_hits()
        if self.POUR_START <= self.pouring < self.POUR_STOP:
            self.pan.sauce = _clamp((self.pouring - self.POUR_START)
                                    / (self.POUR_STOP - self.POUR_START))
            if self.fx is not None:
                x, y = self.spout()
                for _ in range(self.stream.take(50, dt)):
                    self.fx.screen.burst(SAUCE_DROP, x, y)
        if self.pouring >= self.POUR_SECONDS:
            self.pan.sauce = 1.0
            self.pouring, self.simmering = None, 0.0

    def _sauce_hits(self):
        """The sauce meets the hot pan: the biggest burst of steam yet, a
        flash of light, and the sizzle surges."""
        self.surge = 1.0
        sounds.play("steam_hiss")
        sounds.play("sizzle_burst", 0.9)
        self.context.events.emit(ev.SAUCE_POURED, station=self.context.station_id)
        if self.fx is not None:
            x, y = self.pan.x, self.pan.y + 20
            self.fx.screen.burst(STEAM_BLAST, x, y)
            self.fx.screen.burst(STEAM_CLOUD, x, y + 40)
            self.fx.shake_screen(5, 0.25)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        self._draw_plate()
        self.pan.draw(self.fx is not None)
        if not self.finished:
            for piece in self.pan.slices:
                if not piece.beef.flipped:
                    x, y = self._slice_at(piece)
                    draw_doneness_ring(x, y + self.RING_RISE, piece.beef.doneness, self.elapsed)
            if self.carrying is not None:
                self._draw_free_spots()
        if self.jug is not None:
            self._draw_jug()
        if self.carrying is not None:
            texture = slice_texture()
            arcade.draw_texture_rect(texture, arcade.XYWH(*self.carrying, texture.width,
                                                          texture.height), pixelated=True)
        if self.bubble is not None:
            draw_bubble(self.context, *self.bubble[:2])

    def _draw_plate(self):
        plate = picture("beef_plate", height=PLATE_HEIGHT)
        x, y = self.context.at(*BEEF_PLATE)
        if len(self.pan.slices) < len(SPOTS) and not self.finished:
            # The plate glows while there is beef to take from it.
            pulse = int(110 + 90 * math.sin(self.elapsed * 6))
            arcade.draw_ellipse_outline(x, y - 10, plate.width + 24, plate.height * 0.8,
                                        (*GOLD, pulse), 4)
        arcade.draw_texture_rect(plate, arcade.XYWH(x, y, plate.width, plate.height), pixelated=True)

    def _draw_free_spots(self):
        taken = {piece.spot for piece in self.pan.slices}
        pulse = int(100 + 80 * math.sin(self.elapsed * 6))
        for spot in SPOTS:
            if spot not in taken:
                arcade.draw_ellipse_outline(self.pan.x + spot[0], self.pan.y + spot[1],
                                            SLICE_WIDTH, 52, (*CREAM, pulse), 3)

    def _draw_jug(self):
        x, y, angle, alpha = self.jug_place()
        jug = picture("sauce_jug", height=JUG_HEIGHT)
        if (self.pouring is None and self.simmering is None and not self.finished
                and self.jug >= self.JUG_IN_SECONDS):
            pulse = int(110 + 90 * math.sin(self.elapsed * 6))
            arcade.draw_circle_outline(x, y, 80, (*GOLD, pulse), 4)
        arcade.draw_texture_rect(jug, arcade.XYWH(x, y, jug.width, jug.height), angle=angle,
                                 alpha=alpha, pixelated=True)


class EggStep(GyudonStep):
    id = "gyudon_egg"
    title = "Crack the egg"
    instruction = "Press SPACE (or click) as the needle crosses the middle"
    demo = ("key", "SPACE")
    HOVER = 280             # px above the pan the egg waits
    BAR_RISE = 195          # px above the pan the needle's bar is
    BAR_HALF = 200          # half the bar's width
    FALL_SECONDS = 0.25     # the egg dropping into the pan
    SHELL_SECONDS = 0.8     # the shell halves flying apart
    SHELL_GRAVITY = 1400
    BAR_STAYS = 0.6         # the bar showing where the needle stopped
    END_SECONDS = 0.4       # the white set, before the stars

    def on_start(self):
        self.clock = 0.0            # the step's own clock: the needle is timed on it
        self.ticked = time.perf_counter()
        self.needle = rules.Needle(start=0.0)
        self.cracked = None         # seconds since the crack
        self.crack_point = (0.0, 0.0)
        self.stars = 0
        self.off = 0.0
        self.seed = random.randrange(1000)
        self.shells = []            # [x, y, vx, vy, angle, spin] for each half
        self.bubbles = Trickle()
        self.spike = 0.0            # the sizzle's jump as the egg lands, dying away
        self.pan.flame = 0.55

    # -- input ---------------------------------------------------------------
    def _now(self):
        """The time of an input on the step's clock: the clock only moves on
        in each frame's update, so the time since that frame is added."""
        return self.clock + min(time.perf_counter() - self.ticked, 1 / 30)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            self._crack(self._now())

    def on_mouse_press(self, x, y, button, modifiers):
        self._crack(self._now())

    def _egg_point(self):
        x, y = self.pan.home
        return x, y + self.HOVER + 8 * math.sin(self.clock * 3)

    def _crack(self, at):
        if self.cracked is not None:
            return
        self.cracked = 0.0
        self.off = self.needle.offset(at)
        self.stars = self.needle.judge(at)
        x, y = self.crack_point = self._egg_point()
        self.shells = [[x - 12, y, -170.0, 260.0, 0.0, -420.0],
                       [x + 12, y, 170.0, 240.0, 0.0, 380.0]]
        sounds.play("egg_crack")
        if self.fx is not None:
            self.fx.screen.burst(SHELL_BITS, x, y, floor=self.pan.y - 40)
            self.fx.pop(f"{GRADES[self.stars]}!", x, y + 70, GOLD if self.stars == 3 else CREAM)
        if self.stars == 3:
            self.context.events.emit(ev.PERFECT, station=self.context.station_id,
                                     step=self.id, kind="crack")

    def _land(self):
        pan = self.pan
        pan.egg = FriedEgg(broken=self.stars == 1, seed=self.seed)
        self.spike = 0.8
        sounds.play("oil_pop")
        sounds.play("sizzle_burst", 1.05)
        if self.fx is not None:
            self.fx.screen.burst(EGG_SPLASH, pan.x, pan.y + 10)
            self.fx.screen.burst(presets.OIL_SPLATTER, pan.x, pan.y, count=6)
            self.fx.shake_screen(2)

    def force_perfect(self):
        """The presenter's skip: a whole yolk in a set white."""
        self.pan.egg = FriedEgg(broken=False, seed=self.seed, age=FriedEgg.SET_SECONDS)
        if self.cracked is None:
            self.cracked = self.SHELL_SECONDS    # the whole egg is not drawn any more
        self.stars, self.off, self.shells = 3, 0.0, []
        self.finish(3, perfect=True, offset=0.0, sunny_side_up=True, presenter=True)

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        self.ticked = time.perf_counter()
        self.clock += dt
        pan, fx = self.pan, self.fx
        self.spike = max(0.0, self.spike - dt)
        pan.sizzle.set(max(0.3, self.spike))
        self.context.heat = [pan.heat_region()]
        pan.emit_simmer(dt, fx)
        if self.cracked is None:
            return
        before = self.cracked
        self.cracked += dt
        for shell in self.shells:
            shell[3] -= self.SHELL_GRAVITY * dt
            shell[0] += shell[2] * dt
            shell[1] += shell[3] * dt
            shell[4] += shell[5] * dt
        if before < self.FALL_SECONDS <= self.cracked:
            self._land()
        egg = pan.egg
        if egg is None:
            return
        if fx is not None and egg.set_amount < 1.0:
            # Tiny bubbles on the white as it sets.
            for _ in range(self.bubbles.take(8, dt)):
                fx.screen.burst(EGG_BUBBLES, pan.x + random.uniform(-55, 55),
                                pan.y + random.uniform(-30, 34))
        if egg.age >= FriedEgg.SET_SECONDS + self.END_SECONDS:
            self.finish(self.stars, perfect=self.stars == 3, offset=round(self.off, 3),
                        sunny_side_up=self.stars == 3)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        self.pan.draw(self.fx is not None)
        if self.cracked is None:
            egg = picture("icon_egg", height=EGG_HEIGHT)
            x, y = self._egg_point()
            arcade.draw_texture_rect(egg, arcade.XYWH(x, y, egg.width, egg.height), pixelated=True)
        elif self.cracked < self.FALL_SECONDS:
            self._draw_falling()
        if self.cracked is not None and self.cracked < self.SHELL_SECONDS:
            alpha = int(255 * (1 - self.cracked / self.SHELL_SECONDS))
            for texture, (x, y, _vx, _vy, angle, _spin) in zip(shell_textures(), self.shells):
                arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                                         angle=angle, alpha=alpha, pixelated=True)
        if self.cracked is None or self.cracked < self.BAR_STAYS:
            self._draw_bar()

    def _draw_falling(self):
        """The egg dropping from the shell into the pan, spreading as it goes."""
        t = _ease_in(self.cracked / self.FALL_SECONDS)
        start_x, start_y = self.crack_point
        end_x, end_y = self.pan.x + EGG_SPOT[0], self.pan.y + EGG_SPOT[1]
        FriedEgg(self.stars == 1, self.seed).draw(start_x + (end_x - start_x) * t,
                                                  start_y + (end_y - start_y) * t,
                                                  0.35 + 0.65 * t)

    def _draw_bar(self):
        """The bar under the egg: gold in the middle, blue either side, and
        the needle sweeping across it (stopped where it was pressed)."""
        x, y = self.pan.home[0], self.pan.home[1] + self.BAR_RISE
        half = self.BAR_HALF
        great = rules.NEEDLE_WINDOWS[1][0] * half
        perfect = rules.NEEDLE_WINDOWS[0][0] * half
        arcade.draw_lrbt_rectangle_filled(x - half - 12, x + half + 12, y - 24, y + 24, BAND)
        arcade.draw_lrbt_rectangle_filled(x - half, x + half, y - 8, y + 8, (*CREAM, 60))
        arcade.draw_lrbt_rectangle_filled(x - great, x + great, y - 10, y + 10, (*AQUA, 170))
        arcade.draw_lrbt_rectangle_filled(x - perfect, x + perfect, y - 12, y + 12, GOLD)
        off = self.off if self.cracked is not None else self.needle.offset(self.clock)
        needle_x = x + off * half
        arcade.draw_lrbt_rectangle_filled(needle_x - 5, needle_x + 5, y - 28, y + 28, INK)
        arcade.draw_lrbt_rectangle_filled(needle_x - 3, needle_x + 3, y - 26, y + 26, CREAM)


class SlideStep(GyudonStep):
    id = "gyudon_slide"
    title = "Into the bowl"
    instruction = "Drag the pan by its handle over the bowl - let go when the tilt is in the gold"
    BOWL_SECONDS = 0.35     # the empty bowl popping onto the worktop
    FILL_AT = 0.6           # the rice going in
    READY_AT = 0.9          # the pan can be picked up
    OVER = (150, 120)       # px from the bowl's middle the pan's middle goes to tip into it
    REACH = 110             # px from that spot that still counts as over the bowl
    GRAB = 70               # px from the end of the handle that picks the pan up
    TILT_DEGREES = 38       # the pan at full tilt
    LEAN = 26               # px the food slides towards the lip at full tilt
    SLIDE_SECONDS = 0.5     # the food flying into the bowl
    POP_SECONDS = 0.4
    END_SECONDS = 1.1       # the gyudon on show, before the stars
    BOWL_IN, READY, SLIDING, DONE = "bowl", "ready", "sliding", "done"

    def on_start(self):
        self.clock = 0.0
        self.stage, self.stage_time = self.BOWL_IN, 0.0
        self.filled = False
        self.tilt = rules.Tilt()
        self.grab = None            # the pan's middle less the pointer, while held
        self.over = False
        self.flight = None          # (start, control, end, angle) of the food's arc
        self.stars = 0
        self.splashed = False
        pan = self.pan
        pan.x, pan.y = pan.home
        pan.angle = pan.lean = 0.0
        pan.food_in = True
        pan.flame = 0.5

    @property
    def bowl(self):
        return self.context.at(*BOWL)

    @property
    def target(self):
        """Where the pan's middle goes to tip the food into the bowl."""
        x, y = self.bowl
        return x + self.OVER[0], y + self.OVER[1]

    @property
    def demo(self):
        pan = self.pan
        handle_x, handle_y = pan.handle()
        target_x, target_y = self.target
        return ("drag", [self._fraction(handle_x, handle_y),
                         self._fraction(handle_x + target_x - pan.x, handle_y + target_y - pan.y)])

    def _set_stage(self, stage):
        self.stage, self.stage_time = stage, self.clock

    # -- input ---------------------------------------------------------------
    def on_mouse_press(self, x, y, button, modifiers):
        if self.stage != self.READY:
            return
        pan = self.pan
        handle_x, handle_y = pan.handle()
        on_handle = math.hypot(x - handle_x, y - handle_y) <= self.GRAB
        on_pan = math.hypot(x - pan.x, (y - pan.y) * 1.4) <= 150
        if on_handle or on_pan:
            self.grab = (pan.x - x, pan.y - y)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.grab is not None:
            left, bottom, right, top = self.context.area
            self.pan.x = min(max(x + self.grab[0], left + 160), right - 160)
            self.pan.y = min(max(y + self.grab[1], bottom + 140), top - 180)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.grab is None:
            return
        self.grab = None
        if self.over:
            self._slide()
        # Let go anywhere else and the pan goes back on the burner.

    def _fill(self):
        self.filled = True
        sounds.play("rice_scoop")
        if self.fx is not None:
            x, y = self.bowl
            self.fx.screen.burst(presets.STEAM, x, y + 50, count=10)

    def _slide(self):
        """Let go over the bowl: the food flies along an arc into it."""
        pan = self.pan
        self.stars = self.tilt.judge()
        self.splashed = self.tilt.splash
        start = pan.food_centre()
        bowl_x, bowl_y = self.bowl
        end = (bowl_x, bowl_y + BOWL_BASE * 0.45)
        control = ((start[0] + end[0]) / 2, max(start[1], end[1]) + 70)
        self.flight = (start, control, end, pan.angle)
        pan.food_in = False
        self.over = False
        self._set_stage(self.SLIDING)
        if self.fx is not None:
            self.fx.pop(f"{GRADES[self.stars]}!", bowl_x, bowl_y + 140,
                        GOLD if self.stars == 3 else CREAM)
        if self.stars == 3:
            self.context.events.emit(ev.PERFECT, station=self.context.station_id,
                                     step=self.id, kind="slide")

    def _land(self):
        """The food lands in the rice and the bowl becomes the gyudon."""
        x, y = self.bowl
        self._set_stage(self.DONE)
        sounds.play("plate_place")
        if self.fx is not None:
            self.fx.screen.burst(presets.STEAM, x, y + 40, count=14)
            self.fx.screen.burst(presets.GLINTS, x, y + 20, count=14)
            if self.splashed:
                self.fx.screen.burst(SAUCE_SPLASH, x, y + 50)
                self.fx.pop("Splash!", x + 90, y + 100, WARNING)
            self.fx.shake_screen(2)

    def force_perfect(self):
        """The presenter's skip: tipped just right, the gyudon in the bowl."""
        pan = self.pan
        self.tilt.amount, self.stars, self.splashed = 0.65, 3, False
        self.filled, self.grab = True, None
        pan.food_in = False
        pan.x, pan.y = pan.home
        pan.angle = pan.lean = 0.0
        self.stage, self.stage_time = self.DONE, self.clock - self.POP_SECONDS
        self.finish(3, perfect=True, tilt=0.65, splashed=False, presenter=True)

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        self.clock += dt
        pan = self.pan
        waited = self.clock - self.stage_time
        self.context.heat = [pan.heat_region()]
        pan.sizzle.set(0.3 if pan.food_in else 0.0)
        pan.emit_simmer(dt, self.fx)
        if self.stage == self.BOWL_IN:
            if not self.filled and waited >= self.FILL_AT:
                self._fill()
            if waited >= self.READY_AT:
                self._set_stage(self.READY)
        elif self.stage == self.READY:
            if self.grab is not None:
                target_x, target_y = self.target
                self.over = math.hypot(pan.x - target_x, pan.y - target_y) <= self.REACH
            else:
                self.over = False
                self._settle(dt)
            self.tilt.held = self.over
            self.tilt.update(dt)
            pan.angle = -self.TILT_DEGREES * self.tilt.amount
            pan.lean = self.LEAN * self.tilt.amount
        elif self.stage == self.SLIDING:
            if waited >= self.SLIDE_SECONDS:
                self._land()
        elif self.stage == self.DONE:
            self._settle(dt)
            pan.angle += (0.0 - pan.angle) * min(1.0, dt * 10)
            if waited >= self.END_SECONDS:
                self.finish(self.stars, perfect=self.stars == 3, tilt=round(self.tilt.amount, 3),
                            splashed=self.splashed)

    def _settle(self, dt):
        """Ease the pan back onto the burner."""
        pan = self.pan
        home_x, home_y = pan.home
        pan.x += (home_x - pan.x) * min(1.0, dt * 12)
        pan.y += (home_y - pan.y) * min(1.0, dt * 12)
        if math.dist((pan.x, pan.y), pan.home) < 1:
            pan.x, pan.y = pan.home

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        self._draw_bowl()
        self.pan.draw(self.fx is not None)
        if self.stage == self.SLIDING:
            start, control, end, angle = self.flight
            t = _ease_in((self.clock - self.stage_time) / self.SLIDE_SECONDS)
            self.pan.draw_food(*bezier(start, control, end, t), 1.0 - 0.45 * t, angle * (1.0 - t))
        if self.stage == self.READY and self.grab is not None:
            self._draw_target()
        if self.stage == self.READY and (self.grab is not None or self.tilt.amount > 0):
            self._draw_gauge()

    def _draw_planted(self, texture, x, y, scale=1.0, alpha=255):
        """A bowl picture standing on the worktop: it grows from its base."""
        width, height = texture.width * scale, texture.height * scale
        arcade.draw_texture_rect(texture, arcade.LBWH(x - width / 2, y - BOWL_BASE,
                                                      width, height),
                                 alpha=alpha, pixelated=True)

    def _draw_bowl(self):
        x, y = self.bowl
        if self.stage == self.DONE:
            gyudon = picture("dish_gyudon", width=BOWL_WIDTH)
            self._draw_planted(gyudon, x, y, pop_scale((self.clock - self.stage_time)
                                                       / self.POP_SECONDS))
            return
        scale = 0.6 + 0.4 * ease_out_back(self.clock / self.BOWL_SECONDS)
        fill = _clamp((self.clock - self.FILL_AT) / 0.25) if self.filled else 0.0
        if fill < 1.0:
            self._draw_planted(picture("bowl_empty", width=BOWL_WIDTH), x, y, scale,
                               int(255 * (1 - fill)))
        if fill > 0.0:
            self._draw_planted(picture("bowl_rice", width=BOWL_WIDTH), x, y, scale,
                               int(255 * fill))

    def _draw_target(self):
        """A gold ring round the mouth of the bowl, filled in while the pan
        is over it."""
        x, y = self.bowl
        top = y + BOWL_BASE * 0.45
        pulse = 0.5 + 0.5 * math.sin(self.clock * 6)
        if self.over:
            arcade.draw_ellipse_filled(x, top, 190, 70, (*GOLD, int(60 + 50 * pulse)))
        arcade.draw_ellipse_outline(x, top, 190, 70, (*GOLD, int(140 + 100 * pulse)), 4)

    def _draw_gauge(self):
        """How far the pan is tipped: gold for just right, blue either side,
        red where the sauce splashes."""
        bowl_x, bowl_y = self.bowl
        x, bottom, height = bowl_x - 140, bowl_y - 60, 200

        def at(amount):
            return bottom + height * amount

        (low3, high3, _), (low2, high2, _) = rules.TILT_WINDOWS
        arcade.draw_lrbt_rectangle_filled(x - 22, x + 22, bottom - 12, bottom + height + 12, BAND)
        arcade.draw_lrbt_rectangle_filled(x - 10, x + 10, at(0.0), at(1.0), (*CREAM, 50))
        arcade.draw_lrbt_rectangle_filled(x - 10, x + 10, at(low2), at(high2), (*AQUA, 170))
        arcade.draw_lrbt_rectangle_filled(x - 12, x + 12, at(low3), at(high3), GOLD)
        arcade.draw_lrbt_rectangle_filled(x - 10, x + 10, at(rules.SPLASH_ABOVE), at(1.0),
                                          (*WARNING, 190))
        marker = at(self.tilt.amount)
        arcade.draw_lrbt_rectangle_filled(x - 26, x + 26, marker - 5, marker + 5, INK)
        arcade.draw_lrbt_rectangle_filled(x - 24, x + 24, marker - 3, marker + 3, CREAM)
        draw_label("TILT", x, bottom + height + 32, CREAM, 16)


# ==========================================================================
# The station
# ==========================================================================
class GyudonStation(StationPanel):
    title = "Gyudon"
    backdrop = "closeup_stove"

    def make_steps(self):
        self.pan = Pan(self.context)
        return [SearStep(self.pan), EggStep(self.pan), SlideStep(self.pan)]

    def update(self, dt):
        super().update(dt)
        self.pan.update(dt)     # the flame keeps flickering between steps too
