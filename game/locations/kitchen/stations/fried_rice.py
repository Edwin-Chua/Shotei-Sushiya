"""The stove: golden fried rice.

Two steps around one pan:
    AddStep    drag the ingredients into the pan in the order on the recipe
               card: oil, egg, rice, then the vegetables, which burst into
               dice as they go in
    TossStep   toss the pan on the beat: markers slide to a line beside the
               pan and SPACE (or a click) tosses it; good tosses turn the
               rice golden and Perfect ones throw up a flare of flame

The adding rules and the toss's scoring live in fried_rice_rules.py, and the
beat in rhythm.py. This file draws the pan, the rice and the markers, turns
input into those rules, and adds the effects.
"""

import math
import random
import time
from dataclasses import replace

import arcade
from PIL import Image

from game.locations.kitchen import art, sounds
from game.locations.kitchen import events as ev
from game.locations.kitchen.fire import jet_cells
from game.locations.kitchen.fx import presets
from game.locations.kitchen.fx.fire import PixelFire
from game.locations.kitchen.panel import AQUA, BAND, CREAM, GOLD, GRADE_COLOURS, INK, draw_label
from game.locations.kitchen.rhythm import BeatClock
from game.locations.kitchen.scoring import GRADES
from game.locations.kitchen.stations import fried_rice_rules as rules
from game.locations.kitchen.stations.base import StationPanel, Step
from game.locations.kitchen.stations.gyudon import BURNER, PAN_LIFT, bezier, pop_scale, rotate
from game.locations.kitchen.stations.hangiri import rice_image
from game.locations.kitchen.stations.kama import Trickle

# Particles made for the fried rice.
OIL_GLINTS = replace(presets.GLINTS, tint=(255, 214, 120), count=10, jitter=60)
EGG_SPLAT = replace(presets.JUICE, tint=(250, 240, 200), count=8)
EGG_BITS = replace(presets.DICE, tint=(250, 214, 90), speed=(50, 120), spread=60, count=12,
                   jitter=12)
RICE_POUR = replace(presets.GRAINS, speed=(30, 90), spread=50, count=30, jitter=50)
VEG_DICE = replace(presets.DICE, speed=(60, 150), spread=50, count=14, jitter=10)
TOSS_GRAINS = replace(presets.GRAINS, speed=(200, 330), spread=22, life=(0.7, 0.95), count=14,
                      jitter=40)
TOSS_DICE = replace(presets.DICE, speed=(200, 320), spread=22, life=(0.7, 0.95), count=4,
                    jitter=40)
SPILL = replace(presets.GRAINS, speed=(90, 170), angle=150, spread=20, jitter=6)
FLARE = replace(presets.FLAME, speed=(90, 200), spread=35, count=22, jitter=60)
FLARE_SPARKS = replace(presets.SPARKS, spread=70, count=14)
GOLD_GLINT = replace(presets.GLINTS, tint=(255, 212, 110), count=1, jitter=70)

# Where things sit in the panel, as fractions of its area. The pan sits on
# the burner painted into the backdrop, as at the gyudon stove.
RECIPE = (0.155, 0.700)     # the middle of the recipe card
PLATE = (0.205, 0.300)      # where the finished plate lands
TRAY_Y = 0.155              # the ingredient tray along the bottom
# The tray is mixed up on purpose: the card gives the order.
TRAY = ("onion", "egg", "corn", "oil", "carrot", "rice")
TRAY_X = (0.140, 0.284, 0.428, 0.572, 0.716, 0.860)
HIT_X = 0.715               # the line the markers slide to, beside the pan
TRACK_END = 0.970           # where they slide in from
TRACK_Y = 0.300

# pan.png, drawn PAN_HEIGHT px tall. Measured on it as fractions of the
# trimmed picture from its middle (y up): the middle of its inside, half the
# inside's width and height, and the lowest row.
PAN_HEIGHT = 300
PAN_INSIDE = (-0.098, -0.153)
PAN_INSIDE_HALF = (0.316, 0.264)
PAN_BOTTOM = -0.49
FIRE_DROP = 10              # px the flames start below the pan
# The rice in the pan: a mound this share of the inside, lying this many px
# below the rim, in chunky pixels.
MOUND_SHARE = 0.78
MOUND_DEPTH = 4
RICE_PIXEL = 4

TRAY_HEIGHT = 84
DISH_HEIGHT = 140
PICTURES = {"oil": "vinegar_bottle", "egg": "icon_egg", "rice": "bowl_rice",
            "carrot": "carrot", "onion": "onion", "corn": "corn"}
LABELS = {"oil": "Oil", "egg": "Egg", "rice": "Rice", "vegetables": "Vegetables"}
OIL_TINT = (255, 214, 120)      # the vinegar bottle, tinted to read as oil
# The colours things are diced into in the pan.
BITS = {"egg": (250, 214, 90), "carrot": (240, 104, 16), "onion": (236, 214, 160),
        "corn": (250, 205, 60)}
VEGETABLES = ("carrot", "onion", "corn")
WHITE_RICE = (245, 240, 230)
GOLDEN_RICE = (235, 185, 90)
WARNING = (255, 140, 110)

_textures = {}


def _clamp(t):
    return min(max(t, 0.0), 1.0)


def _smooth(t):
    t = _clamp(t)
    return t * t * (3 - 2 * t)


def _mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# ==========================================================================
# Pictures
# ==========================================================================
def pan_texture():
    return art.prop_texture("pan", PAN_HEIGHT)


def mound_size():
    """Half the rice mound's width and height, px."""
    texture = pan_texture()
    return (PAN_INSIDE_HALF[0] * texture.width * MOUND_SHARE,
            PAN_INSIDE_HALF[1] * texture.height * MOUND_SHARE)


def mound_texture():
    """The rice in the pan, in chunky pixels; drawn white, tinted golden."""
    if "mound" not in _textures:
        half_w, half_h = mound_size()
        image = rice_image(round(half_w), round(half_h), MOUND_DEPTH, RICE_PIXEL)
        _textures["mound"] = arcade.Texture(image, hash="kitchen-fried-mound")
    return _textures["mound"]


def bits_texture(items):
    """Scrambled egg and diced vegetables scattered over the rice, in the
    same frame as mound_texture(): a little cube of colour for each piece."""
    key = ("bits", items)
    if key not in _textures:
        half_w, half_h = (round(side) for side in mound_size())
        cols = max(1, round(2 * half_w / RICE_PIXEL))
        rows = max(1, round((2 * half_h - MOUND_DEPTH) / RICE_PIXEL))
        image = Image.new("RGBA", (cols, rows), (0, 0, 0, 0))
        pixels = image.load()
        middle_x, middle_y = cols / 2, half_h / RICE_PIXEL - 0.5
        reach_x, reach_y = 0.7 * half_w / RICE_PIXEL, 0.6 * half_h / RICE_PIXEL
        for item in items:
            colour = BITS[item]
            light = (*_mix(colour, (255, 255, 255), 0.35), 255)
            dark = (*_mix(colour, (60, 36, 18), 0.35), 255)
            spots = random.Random(item)         # the same spots every time
            for _ in range(16 if item == "egg" else 14):
                angle, reach = spots.uniform(0, math.tau), math.sqrt(spots.random())
                x = int(min(max(middle_x + math.cos(angle) * reach * reach_x, 0), cols - 2))
                y = int(min(max(middle_y + math.sin(angle) * reach * reach_y, 0), rows - 2))
                if item == "egg":           # ragged bits of scrambled egg
                    pixels[x, y] = light
                    pixels[x + 1, y] = (*colour, 255)
                else:                       # a cube: lit top-left, shaded bottom-right
                    pixels[x, y] = light
                    pixels[x + 1, y] = pixels[x, y + 1] = (*colour, 255)
                    pixels[x + 1, y + 1] = dark
        image = image.resize((cols * RICE_PIXEL, rows * RICE_PIXEL), Image.NEAREST)
        _textures[key] = arcade.Texture(image, hash=f"kitchen-fried-bits-{'-'.join(items)}")
    return _textures[key]


def draw_item(item, x, y, height=TRAY_HEIGHT, alpha=255):
    texture = art.prop_texture(PICTURES[item], height)
    tint = arcade.types.Color(*OIL_TINT, 255) if item == "oil" else arcade.types.Color(255, 255, 255, 255)
    arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                             color=tint, alpha=alpha, pixelated=True)


# ==========================================================================
# The pan and the rice in it
# ==========================================================================
class Wok:
    """The pan on the burner, the flame under it and the food in it, shared
    by both steps."""

    def __init__(self, context):
        burner_x, burner_y = context.at(*BURNER)
        self.home = (burner_x, burner_y + PAN_LIFT)     # the middle of its inside
        self.x, self.y = self.home
        self.angle = 0.0            # degrees clockwise; tipping it out is negative
        self.lift = 0.0             # px it is jerked up by a toss
        texture = pan_texture()
        middle_y = self.home[1] - PAN_INSIDE[1] * texture.height
        self.fire_at = (burner_x, middle_y + PAN_BOTTOM * texture.height - FIRE_DROP)
        self.fire = PixelFire(height=12, burns=jet_cells(80, 15, 65))
        self.flame = 0.0            # 0-1, the gas
        self.boost = 0.0            # extra flame thrown up by a Perfect toss
        self.added = []             # what is in the pan, in the order it went in
        self.gold = 0.0             # 0 white rice, 1 golden
        self.food_in = True         # False once it has gone onto the plate
        self.sizzle = sounds.Loop("sizzle_loop")

    def update(self, dt):
        self.boost = max(0.0, self.boost - 1.5 * dt)
        self.fire.update(dt, min(1.0, self.flame + self.boost))

    @property
    def floor(self):
        """The height food lands on in the pan."""
        return self.y + self.lift - 0.4 * PAN_INSIDE_HALF[1] * pan_texture().height

    def heat_region(self):
        """Heat shimmer over the burner, as strong as the flame."""
        x, y = self.home
        return (x - 210, y - 50, 420, 300, 1.2 * min(1.0, self.flame + self.boost))

    def rim(self, side):
        """The left (-1) or right (+1) edge of the pan's inside."""
        half = PAN_INSIDE_HALF[0] * pan_texture().width
        dx, dy = rotate(side * half, 0.0, self.angle)
        return self.x + dx, self.y + self.lift + dy

    def draw(self, effects=True):
        texture = pan_texture()
        dx, dy = rotate(-PAN_INSIDE[0] * texture.width, -PAN_INSIDE[1] * texture.height,
                        self.angle)
        arcade.draw_texture_rect(texture, arcade.XYWH(self.x + dx, self.y + self.lift + dy,
                                                      texture.width, texture.height),
                                 angle=self.angle, pixelated=True)
        if effects:
            # In front of the pan's base: the flames lick up round it.
            self.fire.draw(*self.fire_at)
        if self.food_in:
            self.draw_food(self.x, self.y + self.lift, angle=self.angle)

    def draw_food(self, x, y, scale=1.0, angle=0.0):
        """The rice and what is mixed into it, the middle of the pan's inside
        on (x, y)."""
        mound = mound_texture()
        half_w, half_h = mound_size()
        # The mound's far edge lies MOUND_DEPTH below the inside's far edge.
        middle_y = y + (half_h - MOUND_DEPTH - mound.height / 2) * scale
        rect = arcade.XYWH(x, middle_y, mound.width * scale, mound.height * scale)
        if "rice" in self.added:
            tint = _mix(WHITE_RICE, GOLDEN_RICE, self.gold)
            arcade.draw_texture_rect(mound, rect, color=arcade.types.Color(*tint, 255),
                                     angle=angle, pixelated=True)
        bits = tuple(item for item in ("egg", *VEGETABLES) if item in self.added)
        if bits:
            arcade.draw_texture_rect(bits_texture(bits), rect, angle=angle, pixelated=True)


# ==========================================================================
# Steps
# ==========================================================================
class FriedStep(Step):
    def __init__(self, wok):
        super().__init__()
        self.wok = wok

    @property
    def fx(self):
        """The effects layer while effects are on, else None."""
        fx = self.context.fx if self.context is not None else None
        return fx if fx is not None and fx.enabled else None

    def flash(self, amount, seconds):
        """A burst of glow from the shader layer, with effects on."""
        if self.fx is not None and self.context.post is not None:
            self.context.post.flash(amount, seconds)

    def finish(self, stars, perfect=None, **details):
        super().finish(stars, perfect, **details)
        self.context.heat = []

    def silence(self):
        self.wok.sizzle.stop()

    def _fraction(self, x, y):
        """A canvas point as fractions of the panel area, for the ghost hand."""
        left, bottom, right, top = self.context.area
        return ((x - left) / (right - left), (y - bottom) / (top - bottom))


class AddStep(FriedStep):
    id = "fried_add"
    title = "Add the ingredients"
    instruction = "Drag the ingredients into the pan in the order on the recipe card"
    GRAB = 60               # px from an ingredient that picks it up
    REACH = 170             # px from the pan's middle it may be let go
    BOUNCE_SECONDS = 0.45   # a wrong ingredient flying back to the tray
    END_SECONDS = 0.7       # after the last one goes in, before the stars

    def on_start(self):
        self.order = rules.AddOrder()
        self.carrying = None        # [item, x, y] while one is dragged
        self.bouncing = {}          # item -> [seconds, where it was let go]
        self.ending = None
        self.wok.added = []
        self.wok.flame = 0.75

    @property
    def demo(self):
        return ("drag", [(TRAY_X[TRAY.index("oil")], TRAY_Y), self._fraction(*self.wok.home)])

    def _slot(self, item):
        return self.context.at(TRAY_X[TRAY.index(item)], TRAY_Y)

    # -- input ---------------------------------------------------------------
    def on_mouse_press(self, x, y, button, modifiers):
        for item in TRAY:
            if item in self.order.added or item in self.bouncing:
                continue
            slot_x, slot_y = self._slot(item)
            if math.hypot(x - slot_x, y - slot_y) <= self.GRAB:
                self.carrying = [item, x, y]
                return

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.carrying is not None:
            self.carrying[1:] = [x, y]

    def on_mouse_release(self, x, y, button, modifiers):
        if self.carrying is None:
            return
        item = self.carrying[0]
        self.carrying = None
        if math.hypot(x - self.wok.x, y - self.wok.y) > self.REACH:
            return          # let go off the pan: back to the tray
        if self.order.drop(item):
            self._added(item, x, y)
        else:
            self.bouncing[item] = [0.0, (x, y)]
            sounds.play("wood_thunk", 1.3)
            if self.fx is not None:
                self.fx.pop("Hmm...", x, y + 60, WARNING)

    def _added(self, item, x, y):
        wok, fx = self.wok, self.fx
        wok.added.append(item)
        sounds.play("sizzle_burst", random.uniform(0.95, 1.05))
        if item == "egg":
            sounds.play("egg_crack")
        if fx is None:
            return
        if item == "oil":
            fx.screen.burst(OIL_GLINTS, wok.x, wok.y)
            fx.screen.burst(presets.SMOKE, wok.x, wok.y + 10, count=4)
        elif item == "egg":
            fx.screen.burst(EGG_SPLAT, wok.x, wok.y + 10)
            fx.screen.burst(EGG_BITS, wok.x, wok.y + 20, floor=wok.floor)
        elif item == "rice":
            fx.screen.burst(RICE_POUR, wok.x, wok.y + 120, floor=wok.floor)
            fx.screen.burst(presets.STEAM, wok.x, wok.y + 20, count=6)
        else:
            # The vegetable bursts into dice of its colour, which settle in the pan.
            fx.screen.burst(VEG_DICE, x, y, floor=wok.floor, tint=BITS[item])
        fx.shake_screen(2)

    def force_perfect(self):
        """The presenter's skip: everything in, in order."""
        self.carrying, self.bouncing = None, {}
        self.wok.added = ["oil", "egg", "rice", *VEGETABLES]
        self.finish(3, mistakes=0, presenter=True)

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        wok = self.wok
        wok.sizzle.set(min(1.0, 0.25 + 0.12 * len(wok.added)) if wok.added else 0.0)
        self.context.heat = [wok.heat_region()]
        for item in list(self.bouncing):
            self.bouncing[item][0] += dt
            if self.bouncing[item][0] >= self.BOUNCE_SECONDS:
                del self.bouncing[item]
        if self.order.done:
            self.ending = (self.ending or 0.0) + dt
            if self.ending >= self.END_SECONDS:
                self.finish(self.order.score(), mistakes=self.order.mistakes)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        draw_recipe(self.context, self.order)
        self.wok.draw(self.fx is not None)
        if self.carrying is not None:
            # The pan lights up while there is something to drop in it.
            pulse = int(110 + 90 * math.sin(self.elapsed * 6))
            arcade.draw_ellipse_outline(self.wok.x, self.wok.y, 300, 170, (*GOLD, pulse), 4)
        self._draw_tray()

    def _draw_tray(self):
        left_x, y = self.context.at(TRAY_X[0], TRAY_Y)
        right_x, _y = self.context.at(TRAY_X[-1], TRAY_Y)
        arcade.draw_lrbt_rectangle_filled(left_x - 80, right_x + 80, y - 56, y + 56, BAND)
        carried = self.carrying[0] if self.carrying is not None else None
        for item in TRAY:
            if item in self.order.added or item == carried:
                continue
            x, y = self._slot(item)
            if item in self.bouncing:
                seconds, start = self.bouncing[item]
                t = _smooth(seconds / self.BOUNCE_SECONDS)
                control = ((start[0] + x) / 2, max(start[1], y) + 120)
                x, y = bezier(start, control, (x, y), t)
            draw_item(item, x, y)
        if carried is not None:
            draw_item(carried, *self.carrying[1:])


def draw_recipe(context, order):
    """The recipe card: the four things to add, in order, ticked off as they
    go in, with the one wanted now in gold."""
    x, y = context.at(*RECIPE)
    left, right, top = x - 150, x + 150, y + 170
    arcade.draw_lrbt_rectangle_filled(left, right, y - 170, top, BAND)
    arcade.draw_lrbt_rectangle_outline(left, right, y - 170, top, GOLD, 3)
    draw_label("Recipe", x, top - 30, GOLD, 24)
    for number, group in enumerate(rules.GROUPS):
        row_y = top - 92 - number * 64
        items = [item for item in rules.ITEMS if rules.GROUP_OF[item] == group]
        done = all(item in order.added for item in items)
        wanted = group == order.wanted
        colour = GOLD if wanted else CREAM
        arcade.draw_circle_filled(left + 32, row_y, 16, colour if wanted else (*CREAM, 60))
        draw_label(str(number + 1), left + 32, row_y, INK, 18)
        for index, item in enumerate(items):
            draw_item(item, left + 78 + index * 34, row_y, 40 if len(items) == 1 else 30)
        draw_label(LABELS[group], left + 124 + 30 * (len(items) - 1), row_y, colour, 18,
                   anchor_x="left")
        if done:
            arcade.draw_line(right - 40, row_y, right - 30, row_y - 10, GOLD, 5)
            arcade.draw_line(right - 30, row_y - 10, right - 12, row_y + 12, GOLD, 5)


class TossStep(FriedStep):
    id = "fried_toss"
    title = "Toss on the beat"
    instruction = "Press SPACE (or click) as each marker reaches the line"
    demo = ("key", "SPACE")
    JUMP = 18               # px the pan jerks up on a toss
    JUMP_SECONDS = 0.12
    MARKER = 22             # a toss marker's radius
    WOK_HEI_EVERY = 3       # Perfects in a row for a "Wok hei!"
    TIP_SECONDS = 0.4       # plating: the pan tipping out
    FLY_SECONDS = 0.45      # the rice flying onto the plate
    END_SECONDS = 2.0       # plating over, before the stars

    def on_start(self):
        self.clock = BeatClock()
        self.ticked = time.perf_counter()
        self.jump = 0.0
        self.perfect_run = 0
        self.plating = None         # seconds since the beats ended
        self.flight = None          # the rice's arc onto the plate
        self.landed = False
        self.rhythm_over = False
        self.drum_log = []          # (beat time, clock time its drum was played)
        self.glints = Trickle()
        self.wok.flame = 0.85
        self.context.events.emit(ev.RHYTHM_STARTED, station=self.context.station_id)
        self._hit_stop(False)

    def _hit_stop(self, on):
        """No freeze frames while the beat runs: they would steal time from it."""
        fx = self.context.fx
        if fx is not None:
            fx.hitstop.enabled = on
            if not on:
                fx.hitstop.left = 0.0

    def _end_rhythm(self):
        if not self.rhythm_over:
            self.rhythm_over = True
            self.context.events.emit(ev.RHYTHM_FINISHED, station=self.context.station_id)
            self._hit_stop(True)

    # -- input ---------------------------------------------------------------
    def _now(self):
        """The time of an input on the beat clock: the clock only moves on in
        each frame's update, so the time since that frame is added."""
        return self.clock.time + min(time.perf_counter() - self.ticked, 1 / 30)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            self._press(self._now())

    def on_mouse_press(self, x, y, button, modifiers):
        self._press(self._now())

    def _press(self, at):
        if self.plating is not None:
            return
        judged = self.clock.judge(at)
        if judged is not None:
            self._hit(judged[1])

    @property
    def hit_line(self):
        return self.context.at(HIT_X, TRACK_Y)

    def _hit(self, stars):
        wok, fx = self.wok, self.fx
        self.jump = self.JUMP_SECONDS
        self.perfect_run = self.perfect_run + 1 if stars == 3 else 0
        sounds.play("pan_toss", random.uniform(0.96, 1.04))
        if stars == 3:
            wok.boost = 0.6
            sounds.play("flame_burst", random.uniform(0.96, 1.04))
            self.context.events.emit(ev.PERFECT, station=self.context.station_id,
                                     step=self.id, kind="toss")
        if fx is None:
            return
        # Rice and vegetables arc up out of the pan and land back in it.
        floor = wok.floor
        fx.screen.burst(TOSS_GRAINS, wok.x, wok.y + 20, floor=floor)
        for item in VEGETABLES:
            fx.screen.burst(TOSS_DICE, wok.x, wok.y + 20, floor=floor, tint=BITS[item])
        hit_x, hit_y = self.hit_line
        fx.pop(f"{GRADES[stars]}!", hit_x, hit_y + 110, GRADE_COLOURS[stars])
        if stars == 3:
            # A flare of flame off the far rim, with sparks and a flash of glow.
            far_x, far_y = wok.x, wok.y + wok.lift + 60
            fx.screen.burst(FLARE, far_x, far_y)
            fx.screen.burst(FLARE_SPARKS, far_x, far_y)
            fx.shake_screen(4)
            self.flash(0.35, 0.25)
            if self.perfect_run % self.WOK_HEI_EVERY == 0:
                fx.pop("Wok hei!", wok.x, wok.y + 230, GOLD)

    def _miss(self):
        self.perfect_run = 0
        fx = self.fx
        if fx is None:
            return
        rim_x, rim_y = self.wok.rim(-1)
        fx.screen.burst(SPILL, rim_x, rim_y, count=random.randint(3, 5),
                        floor=self.wok.fire_at[1])
        hit_x, hit_y = self.hit_line
        fx.pop("Miss", hit_x, hit_y + 110, WARNING)

    def force_perfect(self):
        """The presenter's skip: every beat Perfect, the rice golden and plated."""
        clock = self.clock
        clock.results = [3] * clock.beats
        clock.combo = clock.max_combo = clock.beats
        self.wok.gold = 1.0
        self.wok.food_in = False
        self.wok.angle = self.wok.lift = 0.0
        self.landed = True
        self.plating = self.END_SECONDS
        self._finish(presenter=True)

    def _finish(self, **extra):
        clock = self.clock
        self._end_rhythm()
        self.finish(rules.toss_stars(clock.results), perfect=clock.full_combo,
                    hits=list(clock.results), full_combo=clock.full_combo,
                    max_combo=clock.max_combo, golden=round(self.wok.gold, 3), **extra)

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        self.ticked = time.perf_counter()
        clock, wok, fx = self.clock, self.wok, self.fx
        clock.advance(dt)
        for beat, toss in clock.beats_due():
            sounds.play("taiko_don" if toss else "taiko_ka")
            self.drum_log.append((clock.times[beat], clock.time))
        for _ in clock.missed():
            self._miss()
        wok.gold = rules.golden(clock.results, clock.beats)
        self.jump = max(0.0, self.jump - dt)
        wok.lift = self.JUMP * math.sin(math.pi * self.jump / self.JUMP_SECONDS)
        wok.sizzle.set(0.7 if wok.food_in else 0.0)
        self.context.heat = [wok.heat_region()]
        if fx is not None and wok.food_in:
            # Golden sparkles over the rice, more the more golden it is.
            for _ in range(self.glints.take(0.4 + 7 * wok.gold, dt)):
                fx.screen.burst(GOLD_GLINT, wok.x, wok.y + wok.lift + 10)
        if self.plating is None:
            if clock.finished and clock.time >= clock.times[-1] + 0.25:
                self._end_rhythm()
                self.plating = 0.0
        else:
            self._plate(dt)

    def _plate(self, dt):
        """The pan tips, the rice flies onto the plate and the plate pops."""
        wok = self.wok
        before = self.plating
        self.plating += dt
        t = self.plating
        flown = self.TIP_SECONDS + self.FLY_SECONDS
        if t < flown:
            wok.angle = -30 * _smooth(t / self.TIP_SECONDS)
        else:
            wok.angle = -30 * (1 - _smooth((t - flown) / 0.35))
        if before < self.TIP_SECONDS <= t:
            wok.food_in = False
            start = wok.rim(-1)
            plate_x, plate_y = self.context.at(*PLATE)
            end = (plate_x, plate_y + 10)
            self.flight = (start, ((start[0] + end[0]) / 2, max(start[1], end[1]) + 90), end)
        if before < flown <= t:
            self._land()
        if t >= self.END_SECONDS:
            self._finish()

    def _land(self):
        self.landed = True
        sounds.play("plate_place")
        self.flash(0.4, 0.3)
        if self.fx is not None:
            x, y = self.context.at(*PLATE)
            self.fx.screen.burst(GOLD_GLINT, x, y + 20, count=18)
            self.fx.screen.burst(presets.STEAM, x, y + 40, count=10)
            self.fx.shake_screen(2)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        wok = self.wok
        if self.landed:
            dish = art.prop_texture("dish_fried_rice", DISH_HEIGHT)
            x, y = self.context.at(*PLATE)
            since = self.plating - self.TIP_SECONDS - self.FLY_SECONDS
            scale = pop_scale(since / 0.4)
            width, height = dish.width * scale, dish.height * scale
            arcade.draw_texture_rect(dish, arcade.LBWH(x - width / 2, y - DISH_HEIGHT / 2,
                                                       width, height), pixelated=True)
        wok.draw(self.fx is not None)
        if self.flight is not None and not self.landed:
            t = _clamp((self.plating - self.TIP_SECONDS) / self.FLY_SECONDS)
            x, y = bezier(*self.flight, t * t)
            wok.draw_food(x, y, 1.0 - 0.4 * t)
        if self.plating is None:
            self._draw_track()
            self._draw_count()

    def _draw_track(self):
        """Markers sliding in from the right to the line beside the pan:
        small blue dots for the count-in, big ones to toss on."""
        clock = self.clock
        hit_x, y = self.hit_line
        end_x, _y = self.context.at(TRACK_END, TRACK_Y)
        speed = (end_x - hit_x) / clock.lead
        arcade.draw_lrbt_rectangle_filled(hit_x - 50, end_x + 30, y - 36, y + 36, BAND)
        since = min(abs(clock.time - t) for t in clock.times)
        pulse = max(0.0, 1.0 - since / 0.15)            # the line throbs on every beat
        arcade.draw_circle_outline(hit_x, y, self.MARKER + 6 + 4 * pulse, GOLD, 4)
        for beat, beat_time in enumerate(clock.times):
            x = hit_x + (beat_time - clock.time) * speed
            if not hit_x - 40 <= x <= end_x + 20:
                continue
            if beat < clock.count_in:
                arcade.draw_circle_filled(x, y, 10, AQUA)
            elif clock.results[beat - clock.count_in] is None:
                arcade.draw_circle_filled(x, y, self.MARKER, CREAM)
                arcade.draw_circle_outline(x, y, self.MARKER, INK, 3)
        if clock.combo >= 2:
            draw_label(f"x{clock.combo}", hit_x, y + 60, GOLD, 26)

    def _draw_count(self):
        """The count-in, big, above the pan: 4, 3, 2, 1, Toss!"""
        clock = self.clock
        label = None
        if clock.time < clock.times[0] - 0.6:
            label = "Get ready"
        for beat in range(clock.count_in):
            if clock.times[beat] <= clock.time < clock.times[beat] + clock.interval:
                label = str(clock.count_in - beat)
        first = clock.toss_time(0)
        if first <= clock.time < first + 0.5:
            label = "Toss!"
        if label is not None:
            x, y = self.wok.home
            draw_label(label, x, y + 240, GOLD, 48)


# ==========================================================================
# The station
# ==========================================================================
class FriedRiceStation(StationPanel):
    title = "Golden Fried Rice"
    backdrop = "closeup_stove"

    def make_steps(self):
        self.wok = Wok(self.context)
        return [AddStep(self.wok), TossStep(self.wok)]

    def update(self, dt):
        super().update(dt)
        self.wok.update(dt)     # the flame keeps flickering between steps too
