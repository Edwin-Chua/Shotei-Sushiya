"""The hangiri: splitting the cooked rice, then seasoning and fanning it.

Two steps around the same bench:
    SplitStep    carry the rice from the kama on the paddle: three scoops of
                 sushi rice into the hangiri, two of plain rice into the ohitsu
    SeasonStep   pour the vinegar, then fan the rice down to skin-warm

The rules and their scoring live in hangiri_rules.py. This file draws the
bench, turns input into those rules, and adds the effects.
"""

import math
import random
from dataclasses import replace

import arcade
from PIL import Image, ImageOps

from game.locations.kitchen import art, sounds
from game.locations.kitchen.fx import presets
from game.locations.kitchen.panel import (BAND, CREAM, GOLD, INK, RANGE_BAD, RANGE_BEST, RANGE_OKAY,
                                          draw_label, ease_out_back)
from game.locations.kitchen.stations import hangiri_rules as rules
from game.locations.kitchen.stations import kama_rules
from game.locations.kitchen.stations.base import StationPanel, Step
from game.locations.kitchen.stations.kama import (COOKED_RICE, SCOOP_BOWL, WARNING, KamaPot,
                                                  Trickle, draw_rice_heap)

# Where things stand in the panel, as fractions of its area. The kama stays
# on the painted burner, as in its own visit.
HANGIRI = (0.62, 0.38)
OHITSU = (0.60, 0.70)
VINEGAR = (0.78, 0.74)
FAN_PIVOT = (0.80, 0.28)    # the hand holding the fan
GAUGE = (0.90, 0.46)        # the vinegar gauge, then the thermometer

# Heights, canvas px.
HANGIRI_HEIGHT = 260
OHITSU_HEIGHT = 200
VINEGAR_HEIGHT = 160
FAN_HEIGHT = 230
PADDLE_HEIGHT = 110

# Measured on the pictures, as fractions of each trimmed picture's height
# (or width) from its middle, y up: (middle of the opening, inside half
# width, inside half height, how deep the tub is from rim to floor).
OPENINGS = {
    "hangiri": (0.203, 0.405, 0.252, 0.216),
    "ohitsu": (0.260, 0.410, 0.191, 0.252),
}
OHITSU_RIM_FRONT = 0.023    # the front edge of the ohitsu's rim, where the lid sits
LID_BOTTOM = -0.489         # the front bottom edge of the lid
LID_ASPECT = 262 / 382      # the lid picture's height over its width
BOTTLE_MOUTH = 0.495        # the top of the bottle
FAN_HANDLE = (0.485, -0.480)    # the end of the fan's handle, once mirrored
FAN_REST = 20               # degrees clockwise: the fan leans a little towards the tub

# The two containers: the picture, where it stands, its height and its label.
CONTAINERS = {
    "hangiri": ("hangiri", HANGIRI, HANGIRI_HEIGHT, "Sushi rice"),
    "ohitsu": ("ohitsu_open", OHITSU, OHITSU_HEIGHT, "Plain rice"),
}

# Colours
SUSHI_TINT = (255, 249, 232)    # the rice with the vinegar in: a touch warmer
RICE_EDGE = (214, 208, 192)     # grains
RICE_WALL = (222, 214, 196)     # where the rice meets the far wall of the tub
RICE_SHADE = (236, 231, 218)    # in the shade of the near wall
VINEGAR_COLOUR = (236, 196, 120)
HOT = (226, 104, 74)
SKIN_WARM = (126, 196, 120)

VINEGAR_DROP = replace(presets.JUICE, life=(0.35, 0.45), speed=(30, 70), angle=-90, spread=6,
                       gravity=1300, tint=VINEGAR_COLOUR, opacity=0.9, count=1, jitter=3)

_textures = {}


def _mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def live_fx(context):
    """The effects layer while effects are on, else None."""
    fx = context.fx if context is not None else None
    return fx if fx is not None and fx.enabled else None


def paddle_texture():
    return art.prop_texture("rice_scoop", PADDLE_HEIGHT)


def bowl_offset(texture, angle=0.0):
    """Where the paddle's bowl is from the middle of its picture, with the
    picture turned `angle` degrees clockwise."""
    dx, dy = SCOOP_BOWL[0] * texture.width, SCOOP_BOWL[1] * texture.height
    turn = math.radians(angle)
    return (dx * math.cos(turn) + dy * math.sin(turn),
            -dx * math.sin(turn) + dy * math.cos(turn))


def fan_texture():
    """The uchiwa, mirrored so it leans in towards the tub from the right."""
    if "fan" not in _textures:
        if art.exists("uchiwa"):
            image = ImageOps.mirror(art.trimmed_image("uchiwa"))
        else:
            image = art.stand_in_image("uchiwa", (FAN_HEIGHT, FAN_HEIGHT))
        width = max(1, round(image.width * FAN_HEIGHT / image.height))
        _textures["fan"] = arcade.Texture(image.resize((width, FAN_HEIGHT), Image.NEAREST),
                                          hash="kitchen-hangiri-fan")
    return _textures["fan"]


def rice_pixels(half_w, half_h, depth, pixel):
    """Rice lying in a round tub, as rows of art pixels: an RGBA tuple, or
    None where no rice shows.

    The rice's surface is the tub's opening (half_w by half_h px) sunk
    `depth` px below the rim, so a strip of the far wall shows above it, and
    the near side of the tub hides whatever would fall below the opening.
    The picture is about 2 half_w wide and 2 half_h - depth tall."""
    cols = max(1, round(2 * half_w / pixel))
    rows = max(1, round((2 * half_h - depth) / pixel))
    grains = random.Random(cols * 1000 + rows)      # the same grains every time
    rice_w, rice_h = half_w * 0.96, half_h * 0.96
    grid = []
    for row in range(rows):
        line = []
        for col in range(cols):
            x = (col + 0.5) * pixel - cols * pixel / 2
            y = half_h - depth - (row + 0.5) * pixel    # up from the opening's middle
            on_rice = (x / rice_w) ** 2 + ((y + depth) / rice_h) ** 2
            in_opening = (x / half_w) ** 2 + (y / half_h) ** 2
            if on_rice > 1.0 or in_opening > 0.92:
                line.append(None)
                continue
            if on_rice > 0.78 and y + depth > 0:
                colour = RICE_WALL
            elif in_opening > 0.74:
                colour = RICE_SHADE
            elif (((x + 0.3 * rice_w) / (0.28 * rice_w)) ** 2
                  + ((y + depth - 0.3 * rice_h) / (0.22 * rice_h)) ** 2) <= 1.0:
                colour = (255, 255, 255)
            elif grains.random() < 0.14:
                colour = RICE_EDGE
            else:
                colour = COOKED_RICE
            line.append((*colour, 255))
        grid.append(line)
    return grid


def rice_image(half_w, half_h, depth, pixel):
    """rice_pixels() as a Pillow picture, blown up into chunky pixels."""
    grid = rice_pixels(half_w, half_h, depth, pixel)
    image = Image.new("RGBA", (len(grid[0]), len(grid)), (0, 0, 0, 0))
    image.putdata([colour or (0, 0, 0, 0) for line in grid for colour in line])
    return image.resize((image.width * pixel, image.height * pixel), Image.NEAREST)


def draw_rice(x, y, half_w, half_h, depth, pixel=4, tint=(255, 255, 255)):
    """Rice lying `depth` px down in a round tub whose opening is centred on
    (x, y) with these half sizes."""
    key = (round(half_w), round(half_h), round(depth), pixel)
    if key not in _textures:
        _textures[key] = arcade.Texture(rice_image(*key), hash="kitchen-rice-%d-%d-%d-%d" % key)
    texture = _textures[key]
    far_edge = y + half_h - depth
    arcade.draw_texture_rect(texture, arcade.LBWH(x - texture.width / 2, far_edge - texture.height,
                                                  texture.width, texture.height),
                             color=arcade.types.Color(*tint[:3], 255), pixelated=True)


def rice_ready_icon():
    """The "Rice ready!" banner's icon: the hangiri with its rice in it."""
    if "icon" not in _textures:
        if art.exists("hangiri"):
            image = art.trimmed_image("hangiri")
        else:
            image = art.stand_in_image("hangiri", (222, 222))
        width, height = image.size
        rise, half_w, half_h, deep = OPENINGS["hangiri"]
        half_w, half_h, depth = half_w * width, half_h * height, deep * height * 0.25
        rice = rice_image(half_w, half_h, depth, 4)
        middle_y = height / 2 - rise * height          # Pillow counts y downwards
        image.alpha_composite(rice, dest=(round(width / 2 - rice.width / 2),
                                          round(middle_y - (half_h - depth))))
        _textures["icon"] = arcade.Texture(image, hash="kitchen-rice-ready-icon")
    return _textures["icon"]


# ==========================================================================
# The bench
# ==========================================================================
class RiceBench:
    """The kama of cooked rice, the hangiri and the ohitsu, shared by both
    steps."""

    LID_DROP = 0.35         # seconds for the ohitsu lid to fall on
    LID_HEIGHT = 80.0       # px it falls from
    SHAKE_SECONDS = 0.35    # a full container refusing a scoop
    SHEEN_SECONDS = 0.6     # a glint sweeping across glossy rice

    def __init__(self, context):
        self.context = context
        self.pot = KamaPot(context)
        self.pot.rice, self.pot.water, self.pot.cooked = 1.0, kama_rules.WATER_TARGET, 1.0
        self.split = rules.SplitCounter()
        self.shake = dict.fromkeys(rules.TARGETS, 0.0)      # seconds of shaking left
        self.full_note = dict.fromkeys(rules.TARGETS, 0.0)  # seconds "Full!" stays up
        self.show_counts = True
        self.lid_time = None    # seconds since the lid started to fall
        self.wisp = 0.0         # seconds of steam still escaping round the lid
        self.vinegar = 0.0      # % poured, which tints the sushi rice
        self.sheen = None       # seconds into a glint sweep, or None
        self.steam = Trickle()
        self.wisps = Trickle()

    # -- where things are ----------------------------------------------------
    def texture(self, name):
        picture, _where, height, _label = CONTAINERS[name]
        return art.prop_texture(picture, height)

    def centre(self, name):
        x, y = self.context.at(*CONTAINERS[name][1])
        left = self.shake[name]
        if left > 0:
            x += math.sin(left * 70) * 6 * left / self.SHAKE_SECONDS
        return x, y

    def rice(self, name, fill):
        """The rice in a container that is `fill` (0-1) full: the middle of
        the opening, its half width and half height, and how far below the
        rim the rice lies. Each scoop raises it towards the rim."""
        texture = self.texture(name)
        x, y = self.centre(name)
        rise, half_w, half_h, deep = OPENINGS[name]
        return (x, y + rise * texture.height, half_w * texture.width, half_h * texture.height,
                deep * texture.height * (1.0 - 0.75 * fill))

    def rice_top(self, name, fill):
        """A point on the rice's surface, and its half width: where steam
        rises and puffs land."""
        x, y, half_w, half_h, depth = self.rice(name, fill)
        return x, y - depth + half_h * 0.3, half_w

    def container_at(self, x, y):
        """The container a scoop let go at (x, y) falls into, or None. The
        ohitsu stands just behind the hangiri, so where both could take it,
        the nearer opening wins."""
        best, nearest = None, None
        for name in rules.TARGETS:
            texture = self.texture(name)
            cx, cy = self.context.at(*CONTAINERS[name][1])
            if (abs(x - cx) <= texture.width / 2 + 20
                    and -texture.height / 2 <= y - cy <= texture.height / 2 + 60):
                rim_y = cy + OPENINGS[name][0] * texture.height
                distance = math.hypot(x - cx, y - rim_y)
                if nearest is None or distance < nearest:
                    best, nearest = name, distance
        return best

    def fill(self, name):
        return self.split.counts[name] / rules.TARGETS[name]

    # -- what happens ------------------------------------------------------------
    def landed(self, name):
        """A scoop dropped into a container: the kama empties a little."""
        taken = sum(self.split.counts.values())
        self.pot.rice = 1.0 - 0.16 * taken
        self.pot.water = kama_rules.WATER_TARGET * self.pot.rice
        sounds.play("rice_scoop")
        fx = live_fx(self.context)
        if fx is not None:
            x, y, _half_w = self.rice_top(name, self.fill(name))
            fx.screen.burst(presets.STEAM, x, y, count=10)
        if name == "ohitsu" and self.split.full("ohitsu") and self.lid_time is None:
            self.lid_time = 0.0

    def refused(self, name):
        self.shake[name] = self.SHAKE_SECONDS
        self.full_note[name] = 1.0

    def fill_all(self):
        """The presenter's skip: both containers full, the lid already on."""
        for name, target in rules.TARGETS.items():
            self.split.counts[name] = target
        self.pot.rice = 1.0 - 0.16 * sum(rules.TARGETS.values())
        self.pot.water = kama_rules.WATER_TARGET * self.pot.rice
        if self.lid_time is None:
            self.lid_time = self.LID_DROP

    def update(self, dt):
        for name in rules.TARGETS:
            self.shake[name] = max(0.0, self.shake[name] - dt)
            self.full_note[name] = max(0.0, self.full_note[name] - dt)
        if self.lid_time is not None and self.lid_time < self.LID_DROP:
            self.lid_time += dt
            if self.lid_time >= self.LID_DROP:
                self._lid_landed()
        if self.sheen is not None:
            self.sheen += dt
            if self.sheen >= self.SHEEN_SECONDS:
                self.sheen = None
        self.wisp = max(0.0, self.wisp - dt)

        fx = live_fx(self.context)
        if fx is None:
            return
        pot = self.pot
        for _ in range(self.steam.take(5 * pot.rice, dt)):
            fx.screen.burst(presets.STEAM, pot.x + random.uniform(-30, 30), pot.y + 10, count=1)
        if self.wisp > 0:
            # Steam squeezing out from under the lid, at both sides.
            ohitsu = self.texture("ohitsu")
            x, y = self.centre("ohitsu")
            rim_y = y + OHITSU_RIM_FRONT * ohitsu.height
            for _ in range(self.wisps.take(14, dt)):
                side = random.choice((-1, 1))
                fx.screen.burst(presets.STEAM, x + side * ohitsu.width * 0.45, rim_y, count=1)

    def _lid_landed(self):
        sounds.play("wood_thunk")
        sounds.play("steam_hiss")
        self.wisp = 1.0
        fx = live_fx(self.context)
        if fx is not None:
            fx.shake_screen(2)

    # -- drawing -----------------------------------------------------------------
    def draw(self):
        self.pot.draw(effects=False, knob=False)
        self._draw_container("ohitsu")      # further back, so first
        self._draw_container("hangiri")

    def _draw_container(self, name):
        texture = self.texture(name)
        x, y = self.centre(name)
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                                 pixelated=True)
        fill = self.fill(name)
        if fill > 0:
            tint = (255, 255, 255)
            if name == "hangiri":
                tint = _mix(tint, SUSHI_TINT, min(1.0, self.vinegar / 50))
            draw_rice(*self.rice(name, fill), tint=tint)
            if name == "hangiri" and self.sheen is not None:
                self._draw_sheen()
        if name == "ohitsu" and self.lid_time is not None:
            self._draw_lid()
        if self.show_counts:
            self._draw_count(name)
        if self.full_note[name] > 0:
            x, y = self.rice(name, fill)[:2]
            draw_label("Full!", x, y, WARNING, 30)

    def _draw_lid(self):
        ohitsu = self.texture("ohitsu")
        lid = art.prop_texture("ohitsu_lid", ohitsu.width * LID_ASPECT)
        x, y = self.centre("ohitsu")
        t = min(1.0, self.lid_time / self.LID_DROP)
        lift = max(-4.0, self.LID_HEIGHT * (1.0 - ease_out_back(t)))
        rim_front = y + OHITSU_RIM_FRONT * ohitsu.height
        lid_y = rim_front - LID_BOTTOM * lid.height + lift
        arcade.draw_texture_rect(lid, arcade.XYWH(x, lid_y, lid.width, lid.height),
                                 pixelated=True)

    def _draw_count(self, name):
        """"Sushi rice 2/3" under the hangiri, "Plain rice 1/2" over the ohitsu."""
        texture = self.texture(name)
        x, y = self.context.at(*CONTAINERS[name][1])
        y += (-1 if name == "hangiri" else 1) * (texture.height / 2 + 26)
        label = f"{CONTAINERS[name][3]} {self.split.counts[name]}/{rules.TARGETS[name]}"
        half = len(label) * 6.5 + 12
        arcade.draw_lrbt_rectangle_filled(x - half, x + half, y - 18, y + 18, BAND)
        draw_label(label, x, y, GOLD if self.split.full(name) else CREAM, 18)

    def _draw_sheen(self):
        """A bright band sliding across the sushi rice: glossy, well-fanned.
        It stays on the rice that shows, between its far edge and the rim."""
        x, y, half_w, half_h, depth = self.rice("hangiri", 1.0)
        along = (-1.0 + 2.0 * self.sheen / self.SHEEN_SECONDS) * 0.9
        far = y - depth + half_h * 0.96 * math.sqrt(max(0.0, 1.0 - (along / 0.96) ** 2))
        near = y - half_h * math.sqrt(max(0.0, 0.92 - along ** 2))
        if far > near:
            band_x = x + along * half_w
            arcade.draw_lrbt_rectangle_filled(band_x - 4, band_x + 4, near, far,
                                              (255, 255, 255, 150))


# ==========================================================================
# Steps
# ==========================================================================
class HangiriStep(Step):
    def __init__(self, bench):
        super().__init__()
        self.bench = bench

    @property
    def fx(self):
        return live_fx(self.context)


class SplitStep(HangiriStep):
    id = "hangiri_split"
    title = "Split the rice"
    instruction = "Drag rice from the kama: 3 scoops to the hangiri, 2 to the ohitsu - gently!"
    demo = ("drag", [(0.34, 0.69), (0.50, 0.80), (0.62, 0.44)])
    GRAB_RANGE = 130
    END_SECONDS = 0.8       # the ohitsu lid landing before the stars
    SPEED_SMOOTHING = 0.05  # seconds: one jerky frame alone is not a spill

    def on_start(self):
        self.carrying = False
        self.paddle = (0.0, 0.0)    # where the bowl of the paddle is while carried
        self.moved = 0.0            # px dragged since the last frame
        self.speed = 0.0            # px/s, smoothed
        self.ending = None
        self.trail = Trickle()
        self.rising = Trickle()

    # -- input ---------------------------------------------------------------
    def on_mouse_press(self, x, y, button, modifiers):
        pot = self.bench.pot
        if (not self.carrying and self.ending is None
                and math.hypot(x - pot.x, y - pot.y) <= self.GRAB_RANGE):
            self.carrying = True
            self.paddle = (x, y)
            self.moved = self.speed = 0.0

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.carrying:
            self.moved += math.hypot(dx, dy)
            self.paddle = (x, y)

    def on_mouse_release(self, x, y, button, modifiers):
        if not self.carrying:
            return
        self.carrying = False
        container = self.bench.container_at(x, y)
        if container is None:
            return      # put back in the kama, nothing lost
        if self.bench.split.drop(container):
            self.bench.landed(container)
        else:
            self.bench.refused(container)

    def force_perfect(self):
        self.carrying = False
        self.bench.fill_all()
        super().force_perfect()

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        if dt <= 0:
            return      # frozen for a moment: nothing moves
        raw = self.moved / dt
        self.moved = 0.0
        self.speed += (raw - self.speed) * min(1.0, dt / self.SPEED_SMOOTHING)
        if self.carrying and rules.is_spill(self.speed):
            self._spill()

        fx, bench = self.fx, self.bench
        if fx is not None:
            if self.carrying:
                for _ in range(self.trail.take(14, dt)):
                    fx.screen.burst(presets.STEAM, *self.paddle, count=1)
            if bench.fill("hangiri") > 0:
                x, y, half_w = bench.rice_top("hangiri", bench.fill("hangiri"))
                for _ in range(self.rising.take(3, dt)):
                    fx.screen.burst(presets.STEAM, x + random.uniform(-half_w, half_w) * 0.6,
                                    y, count=1)

        if bench.split.done and self.ending is None:
            self.ending = self.END_SECONDS
        if self.ending is not None:
            self.ending -= dt
            if self.ending <= 0:
                self.finish(bench.split.score(), spills=bench.split.spills)

    def _spill(self):
        """Carried too fast: the clump falls off and the grains scatter."""
        self.carrying = False
        self.bench.split.spill()
        x, y = self.paddle
        if self.fx is not None:
            self.fx.screen.burst(presets.GRAINS, x, y, count=30, floor=y - 110)
            self.fx.pop("Oops!", x, y + 50, WARNING)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        self.bench.draw()
        paddle = paddle_texture()
        if self.carrying:
            bowl_x, bowl_y = bowl_offset(paddle)
            x, y = self.paddle[0] - bowl_x, self.paddle[1] - bowl_y
            arcade.draw_texture_rect(paddle, arcade.XYWH(x, y, paddle.width, paddle.height),
                                     pixelated=True)
            draw_rice_heap(x, y, paddle, COOKED_RICE, RICE_EDGE, size=1.15)
        else:
            # Resting in the kama, its bowl in the rice and the handle up.
            pot = self.bench.pot
            bowl_x, bowl_y = bowl_offset(paddle, -90)
            x, y = pot.x + 18 - bowl_x, pot.y - 2 - bowl_y
            arcade.draw_texture_rect(paddle, arcade.XYWH(x, y, paddle.width, paddle.height),
                                     angle=-90, pixelated=True)


class SeasonStep(HangiriStep):
    id = "hangiri_season"
    title = "Season and fan"
    VINEGAR, BETWEEN, FAN = "vinegar", "between", "fan"
    BOTTLE_SECONDS = 0.3    # the bottle gliding over the tub and back
    BETWEEN_SECONDS = 0.6   # after the vinegar, before the fan
    TILT = 115              # degrees the bottle tips to pour
    SWING = 25              # degrees the fan swings each way
    GUST = 220              # px/s of wind each stroke
    DOWN_KEYS = (arcade.key.A, arcade.key.LEFT)
    UP_KEYS = (arcade.key.D, arcade.key.RIGHT)

    def __init__(self, bench):
        super().__init__(bench)
        self.pour_sound = sounds.Loop("water_pour")

    def on_start(self):
        self.bench.show_counts = False
        self.phase = self.VINEGAR
        self.vinegar = rules.VinegarGauge()
        self.vinegar_stars = None
        self.fan = rules.FanCooling()
        self.held = False           # mouse or SPACE held to pour
        self.bottle = 0.0           # 0 at rest, 1 tipped over the tub
        self.wait = 0.0
        self.fan_in = 0.0           # the fan coming into view, 0-1
        self.swing = 0.0            # degrees, - towards the tub
        self.swing_target = 0.0
        self.idle = 0.0             # seconds since the last stroke
        self.sheen_timer = 0.0
        self.frantic_note = 0.0
        self.drops = Trickle()
        self.sparkles = Trickle()
        self.steam = Trickle()

    @property
    def demo(self):
        if self.phase == self.VINEGAR:
            return ("hold", VINEGAR)
        if self.phase == self.FAN:
            return ("key", "A / D")
        return None

    @property
    def instruction(self):
        if self.phase == self.FAN:
            return "Fan with A and D in turn, steadily - SPACE when it is skin-warm"
        return "Hold the mouse on the vinegar (or SPACE) - let go in the green zone"

    # -- input ---------------------------------------------------------------
    def on_mouse_press(self, x, y, button, modifiers):
        if self.phase == self.VINEGAR:
            rest_x, rest_y = self.context.at(*VINEGAR)
            if math.hypot(x - rest_x, y - rest_y) <= 90:
                self.held = True

    def on_mouse_release(self, x, y, button, modifiers):
        if self.held:
            self._let_go()

    def on_key_press(self, key, modifiers):
        if self.phase == self.VINEGAR and key == arcade.key.SPACE:
            self.held = True
        elif self.phase == self.FAN:
            if key == arcade.key.SPACE:
                self._finish_fanning()
            elif key in self.DOWN_KEYS:
                self._stroke("left")
            elif key in self.UP_KEYS:
                self._stroke("right")

    def on_key_release(self, key, modifiers):
        if key == arcade.key.SPACE and self.held:
            self._let_go()

    def _let_go(self):
        self.held = False
        if self.phase == self.VINEGAR and self.vinegar.level > 0:
            self._judge_vinegar()

    def _judge_vinegar(self):
        self.vinegar.pouring = False
        self.vinegar_stars = self.vinegar.score()
        self.phase, self.wait = self.BETWEEN, self.BETWEEN_SECONDS
        self.pour_sound.stop()

    def _stroke(self, key):
        fan = self.fan
        gap = fan.time - fan.last_time if fan.last_time is not None else None
        kind = fan.stroke(key)
        if kind is None:
            return
        self.swing_target = -self.SWING if key == "left" else self.SWING
        self.idle = 0.0
        # A quicker stroke whooshes higher.
        speed = 1.0 if gap is None else min(1.5, max(0.8, 0.35 / max(gap, 0.05)))
        sounds.play("fan_whoosh", speed)
        if self.fx is not None:
            self.fx.screen.gust(-self.GUST if key == "left" else self.GUST)
            if kind == "frantic" and self.frantic_note <= 0:
                x, y, _half_w = self.bench.rice_top("hangiri", 1.0)
                self.fx.pop("Too fast - it's drying out!", x, y + 110, WARNING)
                self.frantic_note = 1.5

    def _finish_fanning(self):
        fan_stars = self.fan.score()
        self.finish(rules.season_stars(self.vinegar_stars, fan_stars),
                    vinegar=round(self.vinegar.level, 1), temp=round(self.fan.temp, 1),
                    gloss=round(self.fan.gloss, 2), fan=fan_stars, frantic=self.fan.frantic)

    def force_perfect(self):
        self.vinegar.level = self.bench.vinegar = 52.0
        self.vinegar_stars = 3
        self.fan.temp, self.fan.gaps, self.fan.steady = 34.0, 20, 20
        super().force_perfect()

    def silence(self):
        self.pour_sound.stop()

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        step = dt / self.BOTTLE_SECONDS
        if self.held and self.phase == self.VINEGAR:
            self.bottle = min(1.0, self.bottle + step)
        else:
            self.bottle = max(0.0, self.bottle - step)
        self.frantic_note = max(0.0, self.frantic_note - dt)

        if self.phase == self.VINEGAR:
            self._pour(dt)
        elif self.phase == self.BETWEEN:
            self.wait -= dt
            if self.wait <= 0:
                self.phase = self.FAN
                self.touched = False        # show the ghost again, now for the fan
                self.elapsed = 0.0
        elif self.phase == self.FAN:
            self._fan(dt)
        self._steam(dt)

    def _pour(self, dt):
        gauge = self.vinegar
        gauge.pouring = self.held and self.bottle >= 1.0
        gauge.update(dt)
        self.bench.vinegar = gauge.level
        self.pour_sound.set(0.7 if gauge.pouring else 0.0)
        if gauge.full:
            self._judge_vinegar()
            return
        if gauge.pouring and self.fx is not None:
            mouth_x, mouth_y = self._bottle()[3:]
            surface = self._surface_y()
            for _ in range(self.drops.take(40, dt)):
                self.fx.screen.burst(VINEGAR_DROP, mouth_x, mouth_y, count=1, floor=surface)
            for _ in range(self.sparkles.take(8, dt)):
                self.fx.screen.burst(presets.GLINTS, mouth_x,
                                     random.uniform(surface, mouth_y), count=1)

    def _fan(self, dt):
        self.fan_in = min(1.0, self.fan_in + dt / 0.3)
        self.fan.update(dt)
        self.idle += dt
        if self.idle > 0.4:
            self.swing_target = 0.0
        self.swing += (self.swing_target - self.swing) * min(1.0, dt * 18)
        # Steady fanning makes the rice shine: a glint sweeps across it now and then.
        if self.fan.gaps >= 6 and self.fan.gloss >= 0.8:
            self.sheen_timer -= dt
            if self.sheen_timer <= 0 and self.bench.sheen is None:
                self.bench.sheen = 0.0
                self.sheen_timer = 1.6
        if self.fan.done:
            self._finish_fanning()

    def _steam(self, dt):
        """The rice steams less as it cools."""
        if self.fx is None:
            return
        heat = min(max((self.fan.temp - rules.BAND[0]) / 40.0, 0.0), 1.0)
        x, y, half_w = self.bench.rice_top("hangiri", 1.0)
        for _ in range(self.steam.take(2 + 26 * heat, dt)):
            self.fx.screen.burst(presets.STEAM, x + random.uniform(-half_w, half_w) * 0.6,
                                 y, count=1)

    # -- where the bottle is -----------------------------------------------------
    def _surface_y(self):
        return self.bench.rice_top("hangiri", 1.0)[1]

    def _bottle(self):
        """The bottle's middle, its tilt and its mouth, gliding from its place
        to just over the tub as it tips."""
        texture = art.prop_texture("vinegar_bottle", VINEGAR_HEIGHT)
        t = _smooth(self.bottle)
        tilt = self.TILT * t
        reach = BOTTLE_MOUTH * texture.height
        turn = math.radians(self.TILT)
        hangiri = self.bench.texture("hangiri")
        tub_x, tub_y = self.bench.centre("hangiri")
        # Tipped right over, the mouth is a little right of the rice's middle.
        mouth_x, mouth_y = tub_x + 40, tub_y + hangiri.height / 2 + 40
        pour_x = mouth_x + reach * math.sin(turn)
        pour_y = mouth_y - reach * math.cos(turn)
        rest_x, rest_y = self.context.at(*VINEGAR)
        x, y = rest_x + (pour_x - rest_x) * t, rest_y + (pour_y - rest_y) * t
        turn = math.radians(tilt)       # anticlockwise: the mouth tips to the left
        return x, y, tilt, x - reach * math.sin(turn), y + reach * math.cos(turn)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        self.bench.draw()
        if self.phase == self.VINEGAR:
            draw_vinegar_gauge(self.context, self.vinegar.level)
        elif self.phase == self.FAN:
            draw_thermometer(self.context, self.fan.temp)
            self._draw_fan()
        if self.vinegar.pouring:
            mouth_x, mouth_y = self._bottle()[3:]
            surface = self._surface_y()
            arcade.draw_line(mouth_x, mouth_y, mouth_x, surface, (*VINEGAR_COLOUR, 200), 5)
            arcade.draw_line(mouth_x - 1, mouth_y, mouth_x - 1, surface, (255, 236, 196, 200), 2)
        bottle = art.prop_texture("vinegar_bottle", VINEGAR_HEIGHT)
        x, y, tilt = self._bottle()[:3]
        arcade.draw_texture_rect(bottle, arcade.XYWH(x, y, bottle.width, bottle.height),
                                 angle=-tilt, pixelated=True)

    def _draw_fan(self):
        texture = fan_texture()
        pivot_x, pivot_y = self.context.at(*FAN_PIVOT)
        pivot_y -= (1.0 - self.fan_in) * 120        # it rises into the hand
        angle = FAN_REST + self.swing                # degrees clockwise, as arcade turns
        handle_x, handle_y = FAN_HANDLE[0] * texture.width, FAN_HANDLE[1] * texture.height
        turn = math.radians(angle)
        # The handle end stays in the hand, so the picture's middle swings round it.
        x = pivot_x - (handle_x * math.cos(turn) + handle_y * math.sin(turn))
        y = pivot_y - (-handle_x * math.sin(turn) + handle_y * math.cos(turn))
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                                 angle=angle, alpha=int(255 * self.fan_in), pixelated=True)


def draw_vinegar_gauge(context, level):
    """The vinegar poured, with the green zone to stop in."""
    x, y = context.at(*GAUGE)
    bottom, top = y - 150, y + 150
    left, right = x - 22, x + 22

    def at_level(value):
        return bottom + (top - bottom) * value / 100

    low, high = rules.VINEGAR_ZONE
    near = rules.VINEGAR_NEAR
    arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, BAND)
    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (*RANGE_BAD, 110))
    arcade.draw_lrbt_rectangle_filled(left, right, at_level(low - near), at_level(high + near),
                                      (*RANGE_OKAY, 170))
    arcade.draw_lrbt_rectangle_filled(left, right, at_level(low), at_level(high), RANGE_BEST)
    if level > 0:
        arcade.draw_lrbt_rectangle_filled(left + 6, right - 6, bottom, at_level(level),
                                          (*VINEGAR_COLOUR, 230))
    arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, CREAM, 2)
    draw_label("vinegar", x, top + 26, CREAM, 16)
    draw_label(f"{round(level)}%", x, bottom - 30, CREAM, 18)


def draw_thermometer(context, temp):
    """The rice's temperature, with the green skin-warm band to stop in."""
    x, y = context.at(*GAUGE)
    bottom, top = y - 150, y + 150
    left, right = x - 16, x + 16
    coldest, hottest = rules.ROOM_TEMP, 75.0

    def at_temp(value):
        return bottom + (top - bottom) * (value - coldest) / (hottest - coldest)

    low, high = rules.BAND
    warm = low <= temp <= high
    arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, BAND)
    arcade.draw_lrbt_rectangle_filled(left, right, at_temp(high), top, (*RANGE_BAD, 110))
    arcade.draw_lrbt_rectangle_filled(left, right, at_temp(low), at_temp(high), RANGE_BEST)
    arcade.draw_lrbt_rectangle_filled(left + 6, right - 6, bottom, at_temp(temp),
                                      SKIN_WARM if warm else HOT)
    arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, CREAM, 2)
    arcade.draw_circle_filled(x, bottom - 14, 20, SKIN_WARM if warm else HOT)
    arcade.draw_circle_outline(x, bottom - 14, 20, INK, 3)
    middle = at_temp((low + high) / 2)
    draw_label("hitohada", right + 14, middle + 11, GOLD, 16, anchor_x="left")
    draw_label("skin-warm", right + 14, middle - 11, CREAM, 14, anchor_x="left")
    draw_label(f"{temp:.0f}°C", x, top + 26, RANGE_BEST if warm else CREAM, 20)


# ==========================================================================
# The station
# ==========================================================================
class HangiriStation(StationPanel):
    title = "Hangiri"
    backdrop = "closeup_rice"

    def make_steps(self):
        self.bench = RiceBench(self.context)
        return [SplitStep(self.bench), SeasonStep(self.bench)]

    def update(self, dt):
        super().update(dt)
        self.bench.update(dt)   # lids, shakes and steam carry on between steps too
