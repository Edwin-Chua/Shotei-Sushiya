"""The kama: cooking the rice, "choro-choro, pappa".

Three steps, all around the same pot:
    PourStep   two scoops of rice, then water up to the knuckle mark
    HeatStep   twenty seconds on the gas knob, following the rhyme
    RestStep   eight seconds of NOT lifting the lid, then the reveal

The rules and their scoring live in kama_rules.py. This file draws the pot,
turns input into those rules, and adds the effects.
"""

import math
import random
from dataclasses import replace

import arcade
from PIL import Image

from game.locations.kitchen import art, sounds
from game.locations.kitchen import events as ev
from game.locations.kitchen.fire import jet_cells
from game.locations.kitchen.fx import presets
from game.locations.kitchen.fx.fire import PixelFire
from game.locations.kitchen.panel import AQUA, BAND, CREAM, GOLD, INK, draw_label, ease_out_back
from game.locations.kitchen.stations import kama_rules as rules
from game.locations.kitchen.stations.base import StationPanel, Step

# Particles made for the kama.
GRAIN_DROP = replace(presets.GRAINS, speed=(20, 90), angle=-90, spread=35, jitter=14)
WATER_DROP = replace(presets.JUICE, life=(0.42, 0.5), speed=(40, 80), angle=-90, spread=4,
                     gravity=1400, tint=(170, 215, 240), opacity=0.9, count=1, jitter=4)
SPILL = replace(presets.FOAM, life=(0.9, 1.4), speed=(20, 60), angle=-90, spread=35,
                gravity=160, count=1, jitter=6)
REVEAL_STEAM = replace(presets.STEAM, speed=(40, 110), spread=40, jitter=60, count=40)

# Where things sit in the panel, as fractions of its area. The burner and the
# gas knob are painted into the backdrop, so the pot and the knob follow the
# painting; the props stand on the clear worktop to the right.
BURNER = (0.340, 0.4625)    # where the bottom of the pot rests on the grate
KNOB = (0.327, 0.138)       # the middle of the painted brass knob's face
SACK = (0.57, 0.51)
SCOOP_REST = (0.70, 0.36)
JUG_REST = (0.86, 0.49)
GAUGE = (0.105, 0.50)
COUNTDOWN = (0.62, 0.50)

# Prop heights, canvas px.
SACK_HEIGHT = 190
SCOOP_HEIGHT = 100
JUG_HEIGHT = 120

# Measured on the props' pictures, as fractions of the trimmed picture from
# its middle (y up): the tip of the jug's spout and the middle of the scoop's
# bowl, which leans this many degrees clockwise.
JUG_SPOUT = (-0.50, 0.36)
SCOOP_BOWL = (-0.19, 0.20)
SCOOP_TILT = 32
# The knuckle line on finger_gauge.png, as a fraction of the finger's height
# up from its tip.
FINGER_KNUCKLE = 0.567

# Colours
RAW_RICE = (232, 222, 196)
RAW_GRAIN = (212, 198, 166)
COOKED_RICE = (250, 249, 244)
WATER = (110, 165, 210)
WARNING = (255, 140, 110)

# Grain marks on the rice surface, as points in a unit disc (fixed, so they
# do not dance from frame to frame).
_spots = random.Random(4)
GRAIN_SPOTS = [(math.cos(a) * r, math.sin(a) * r) for a, r in
               ((_spots.uniform(0, math.tau), math.sqrt(_spots.random()) * 0.85)
                for _ in range(26))]

_textures = {}


def scoop_texture():
    return art.prop_texture("rice_scoop", SCOOP_HEIGHT)


def jug_texture():
    """The water jug, spout to the left."""
    return art.prop_texture("water_jug", JUG_HEIGHT)


def kama_textures():
    """The open pot and its lid, scaled the same so the lid still fits the
    rim."""
    if "kama_body" not in _textures:
        for key, name in (("kama_body", "kama_open"), ("kama_lid", "kama_lid")):
            if art.exists(name):
                image = Image.open(art.path(name)).convert("RGBA")
            else:
                image = art.stand_in_image(name, KamaPot.CANVAS)
            size = (round(image.width * KamaPot.SCALE), round(image.height * KamaPot.SCALE))
            _textures[key] = arcade.Texture(image.resize(size, Image.NEAREST),
                                            hash=f"kitchen-kama-{key}")
    return _textures["kama_body"], _textures["kama_lid"]


def _mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Trickle:
    """Particles at a steady rate: how many to make this frame."""

    def __init__(self):
        self.carry = 0.0

    def take(self, rate, dt):
        self.carry += rate * dt
        count = int(self.carry)
        self.carry -= count
        return count


# ==========================================================================
# The pot
# ==========================================================================
class KamaPot:
    """The pot, its contents and the knob, shared by every step."""

    # Measured on kama_open.png and kama_lid.png (both 472 x 528, drawn in the
    # same frame), in their pixels from the top-left corner.
    CANVAS = (472, 528)
    MOUTH_CENTRE = (237, 203)   # middle of the dark opening
    MOUTH_HALF = (93, 40)       # its half width and half height
    RIM_HALF = 124              # half the rim's width, outside edge
    BOTTOM = 446                # lowest row of the pot
    LID_TOP = 69                # highest row of the lid
    SCALE = 0.8
    FIRE_DROP = 16              # the fire's blue base sits this far below the pot

    # The painted knob has its own pointer, straight up. It is covered with
    # the face colour and a pointer that turns is drawn in its place, so at
    # "off" the knob looks just as painted. Lengths in canvas px.
    KNOB_FACE = (134, 101, 58)
    POINTER = (74, 46, 32)
    POINTER_REACH = (6, 31)     # from the middle of the face to each end

    def __init__(self, context):
        # Gas flames: a small fire simulation, burning along a row of jets as
        # wide as the painted burner ring.
        self.fire = PixelFire(burns=jet_cells(80, 19, 61))
        self.x, bottom = context.at(*BURNER)
        self.y = bottom + (self.BOTTOM - self.MOUTH_CENTRE[1]) * self.SCALE    # middle of the mouth
        self.mouth = (self.MOUTH_HALF[0] * self.SCALE, self.MOUTH_HALF[1] * self.SCALE)
        self.rim_half = self.RIM_HALF * self.SCALE
        self.knob = context.at(*KNOB)
        self.rice = 0.0         # 0-1, raw rice in
        self.water = 0.0        # 0-100, the gauge
        self.cooked = 0.0       # 0 raw, 1 glossy and cooked
        self.flame = 0.0        # 0-1, the knob
        self.boil = 0.0         # 0-1, how hard it is boiling
        self.lid_on = False
        self.lid_lift = 0.0     # px above its seat
        self.lid_side = 0.0     # px to the right
        self.jitter = 0.0       # lid rattle, px

    @property
    def base(self):
        """The bottom of the pot."""
        return self.y - (self.BOTTOM - self.MOUTH_CENTRE[1]) * self.SCALE

    @property
    def lid_top(self):
        return self.y + self.lid_lift + (self.MOUTH_CENTRE[1] - self.LID_TOP) * self.SCALE

    def update(self, dt):
        self.fire.update(dt, self.flame)

    def draw(self, effects=True, knob=True):
        body, lid = kama_textures()
        # Both pictures are drawn with their middles here, which puts the
        # middle of the mouth on (x, y).
        width, height = self.CANVAS
        centre_x = self.x + (width / 2 - self.MOUTH_CENTRE[0]) * self.SCALE
        centre_y = self.y - (height / 2 - self.MOUTH_CENTRE[1]) * self.SCALE
        arcade.draw_texture_rect(body, arcade.XYWH(centre_x, centre_y, body.width, body.height),
                                 pixelated=True)
        if effects:
            # In front of the pot's base: the near jets lick up its sides.
            self.fire.draw(self.x, self.base - self.FIRE_DROP)
        self._draw_contents()
        if self.lid_on:
            shake_x = shake_y = 0.0
            if effects and self.jitter > 0:
                shake_x = random.uniform(-1, 1) * self.jitter
                shake_y = random.uniform(0, 1) * self.jitter
            arcade.draw_texture_rect(lid, arcade.XYWH(centre_x + self.lid_side + shake_x,
                                                      centre_y + self.lid_lift + shake_y,
                                                      lid.width, lid.height), pixelated=True)
        if knob:
            self._draw_knob()

    def _draw_contents(self):
        """Rice and water inside the painted opening, turning glossy white as
        it cooks."""
        half_w, half_h = self.mouth
        full = min(1.0, self.rice * 0.7 + self.water / 100 * 0.3)
        if full <= 0:
            return
        width = half_w * 2 * (0.62 + 0.3 * full)
        height = half_h * 2 * (0.55 + 0.3 * full)
        y = self.y - half_h * (1 - full) * 0.5
        if self.rice > 0:
            arcade.draw_ellipse_filled(self.x, y, width, height,
                                       _mix(RAW_RICE, COOKED_RICE, self.cooked))
            grain = _mix(RAW_GRAIN, (255, 255, 255), self.cooked)
            for spot_x, spot_y in GRAIN_SPOTS[:int(len(GRAIN_SPOTS) * self.rice)]:
                gx, gy = self.x + spot_x * width / 2, y + spot_y * height / 2
                arcade.draw_lrbt_rectangle_filled(gx - 3, gx + 3, gy - 1.5, gy + 1.5, grain)
        if self.water > 0 and self.cooked < 0.5:
            alpha = int(150 * min(1.0, self.water / rules.WATER_TARGET) * (1 - self.cooked * 2))
            arcade.draw_ellipse_filled(self.x, y, width, height, (*WATER, alpha))
        if self.cooked > 0:
            # The gloss of cooked rice.
            shine = int(220 * self.cooked)
            arcade.draw_ellipse_filled(self.x - width * 0.18, y + height * 0.15,
                                       width * 0.3, height * 0.25, (255, 255, 255, shine))

    def _draw_knob(self):
        x, y = self.knob
        near, far = self.POINTER_REACH
        arcade.draw_lrbt_rectangle_filled(x - 4, x + 3, y + near - 1, y + far + 1, self.KNOB_FACE)
        angle = math.radians(90 - 240 * self.flame)    # off points up, full is round to the right
        arcade.draw_line(x + math.cos(angle) * near, y + math.sin(angle) * near,
                         x + math.cos(angle) * far, y + math.sin(angle) * far, self.POINTER, 5)
        draw_label("GAS", x + 70, y, CREAM, 16)


# ==========================================================================
# Steps
# ==========================================================================
class KamaStep(Step):
    def __init__(self, pot):
        super().__init__()
        self.pot = pot

    @property
    def fx(self):
        """The effects layer while effects are on, else None."""
        fx = self.context.fx if self.context is not None else None
        return fx if fx is not None and fx.enabled else None

    def finish(self, stars, perfect=None, **details):
        super().finish(stars, perfect, **details)
        self.context.heat = []


class PourStep(KamaStep):
    id = "kama_pour"
    title = "Rice and water"
    SCOOPS = 2
    GRAB_RANGE = 80
    JUG_SECONDS = 0.25      # the jug gliding over to the pot and back
    TILT = 50               # degrees the jug tips to pour

    def __init__(self, pot):
        super().__init__(pot)
        self.scoops = 0
        self.gauge = rules.WaterGauge()
        self.water_sound = sounds.Loop("water_pour")

    def on_start(self):
        self.scoops = 0
        self.gauge = rules.WaterGauge()
        self.holding = None         # where the dragged scoop is
        self.held = False           # mouse or SPACE held to pour
        self.jug = 0.0              # 0 at rest, 1 over the pot
        self.ripples = []
        self.ripple_timer = 0.0
        self.drops = Trickle()
        self.ending = None          # seconds left before finishing

    @property
    def demo(self):
        if self.scoops < self.SCOOPS:
            return ("drag", [SCOOP_REST, (0.52, 0.80), (0.36, 0.74)])
        return ("hold", JUG_REST)

    @property
    def instruction(self):
        if self.scoops < self.SCOOPS:
            return f"Drag the scoop of rice into the kama ({self.scoops + 1} of {self.SCOOPS})"
        return "Hold the mouse on the jug (or SPACE) - let go at the knuckle mark"

    # -- input ---------------------------------------------------------------
    def on_mouse_press(self, x, y, button, modifiers):
        if self.ending is not None:
            return
        if self.scoops < self.SCOOPS:
            scoop_x, scoop_y = self.context.at(*SCOOP_REST)
            if math.hypot(x - scoop_x, y - scoop_y) <= self.GRAB_RANGE:
                self.holding = (x, y)
        else:
            jug_x, jug_y = self.context.at(*JUG_REST)
            if math.hypot(x - jug_x, y - jug_y) <= 90:
                self.held = True

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.holding is not None:
            self.holding = (x, y)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.holding is not None:
            self.holding = None
            if abs(x - self.pot.x) <= 140 and -60 <= y - self.pot.y <= 180:
                self._drop_rice()
        elif self.held:
            self._let_go()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE and self.scoops >= self.SCOOPS and self.ending is None:
            self.held = True

    def on_key_release(self, key, modifiers):
        if key == arcade.key.SPACE and self.held:
            self._let_go()

    def _drop_rice(self):
        self.scoops += 1
        self.pot.rice = self.scoops / self.SCOOPS
        sounds.play("rice_pour")
        if self.fx is not None:
            self.fx.screen.burst(GRAIN_DROP, self.pot.x, self.pot.y + 90, count=40,
                                 floor=self.pot.y - 4)
        if self.scoops == self.SCOOPS:
            # Show the ghost again, this time for the jug.
            self.touched = False
            self.elapsed = 0.0

    def _let_go(self):
        self.held = False
        if self.gauge.level > 0 and self.ending is None:
            self._judge()

    def _judge(self):
        self.gauge.pouring = False
        self.stars = self.gauge.score()
        self.ending = self.JUG_SECONDS + 0.15

    def force_perfect(self):
        self.pot.rice = 1.0
        self.gauge.level = self.pot.water = rules.WATER_TARGET
        super().force_perfect()

    def silence(self):
        self.water_sound.stop()

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        step = dt / self.JUG_SECONDS
        if self.held and self.ending is None:
            self.jug = min(1.0, self.jug + step)
        else:
            self.jug = max(0.0, self.jug - step)

        if self.ending is not None:
            self.water_sound.stop()
            self.ending -= dt
            if self.ending <= 0:
                self.finish(self.stars, level=round(self.gauge.level, 1))
            return

        self.gauge.pouring = self.held and self.jug >= 1.0
        self.gauge.update(dt)
        self.pot.water = self.gauge.level
        self.water_sound.set(1.0 if self.gauge.pouring else 0.0)
        if self.gauge.full:
            self._judge()
            return

        self.ripples = [age + dt for age in self.ripples if age + dt < 0.8]
        if self.gauge.pouring:
            self.ripple_timer -= dt
            if self.ripple_timer <= 0:
                self.ripples.append(0.0)
                self.ripple_timer = 0.12
            if self.fx is not None:
                spout_x, spout_y = self._spout()
                for _ in range(self.drops.take(40, dt)):
                    self.fx.screen.burst(WATER_DROP, spout_x, spout_y, count=1,
                                         floor=self._surface_y())

    # -- drawing -------------------------------------------------------------------
    def _jug_place(self):
        """Centre and tilt of the jug: it glides up beside the pot to pour."""
        t = _smooth(self.jug)
        rest_x, rest_y = self.context.at(*JUG_REST)
        pour_x, pour_y = self.pot.x + 90, self.pot.y + 140
        return (rest_x + (pour_x - rest_x) * t, rest_y + (pour_y - rest_y) * t, self.TILT * t)

    def _spout(self):
        x, y, tilt = self._jug_place()
        texture = jug_texture()
        dx, dy = JUG_SPOUT[0] * texture.width, JUG_SPOUT[1] * texture.height
        turn = math.radians(tilt)       # anticlockwise: the spout dips
        return (x + dx * math.cos(turn) - dy * math.sin(turn),
                y + dx * math.sin(turn) + dy * math.cos(turn))

    def _surface_y(self):
        return self.pot.y - 4

    def draw(self):
        context, pot = self.context, self.pot
        sack = art.prop_texture("rice_sack", SACK_HEIGHT)
        sack_x, sack_y = context.at(*SACK)
        arcade.draw_texture_rect(sack, arcade.XYWH(sack_x, sack_y, sack.width, sack.height),
                                 pixelated=True)
        pot.draw(self.fx is not None)
        draw_knuckle_gauge(context, self.gauge.level)

        if self.gauge.pouring:
            spout_x, spout_y = self._spout()
            arcade.draw_line(spout_x, spout_y, spout_x, self._surface_y(), (*WATER, 200), 8)
            arcade.draw_line(spout_x - 1, spout_y, spout_x - 1, self._surface_y(),
                             (210, 235, 250, 200), 2)
        if self.fx is not None:
            hit_x = self._spout()[0]
            # Rings spread from where the stream lands, but stay inside the mouth.
            room = 2 * 0.9 * (pot.mouth[0] - abs(hit_x - pot.x))
            for age in self.ripples:
                t = age / 0.8
                width = min(20 + 140 * t, room)
                if width > 8:
                    arcade.draw_ellipse_outline(hit_x, self._surface_y(), width, width * 0.3,
                                                (220, 240, 255, int(200 * (1 - t))), 2)

        x, y, tilt = self._jug_place()
        jug = jug_texture()
        arcade.draw_texture_rect(jug, arcade.XYWH(x, y, jug.width, jug.height), angle=-tilt,
                                 pixelated=True)

        if self.scoops < self.SCOOPS:
            scoop = scoop_texture()
            scoop_x, scoop_y = self.holding or context.at(*SCOOP_REST)
            arcade.draw_texture_rect(scoop, arcade.XYWH(scoop_x, scoop_y, scoop.width,
                                                        scoop.height), pixelated=True)
            draw_rice_heap(scoop_x, scoop_y, scoop)


def draw_rice_heap(x, y, scoop, rice=RAW_RICE, grain=RAW_GRAIN, size=1.0):
    """A heap of rice in the bowl of the scoop drawn at (x, y): raw by
    default, or any colour (cooked rice is white)."""
    bowl_x = x + SCOOP_BOWL[0] * scoop.width
    bowl_y = y + SCOOP_BOWL[1] * scoop.height
    width, height = scoop.width * 0.42 * size, scoop.height * 0.30 * size
    arcade.draw_ellipse_filled(bowl_x, bowl_y, width, height, rice, tilt_angle=SCOOP_TILT)
    arcade.draw_ellipse_outline(bowl_x, bowl_y, width, height, grain, 2,
                                tilt_angle=SCOOP_TILT)
    turn = math.radians(SCOOP_TILT)     # clockwise, the way arcade tilts the ellipse
    for spot_x, spot_y in GRAIN_SPOTS[:12]:
        dx, dy = spot_x * width / 2, spot_y * height / 2
        gx = bowl_x + dx * math.cos(turn) + dy * math.sin(turn)
        gy = bowl_y - dx * math.sin(turn) + dy * math.cos(turn)
        arcade.draw_lrbt_rectangle_filled(gx - 2, gx + 2, gy - 1, gy + 1, grain)


def draw_knuckle_gauge(context, level):
    """A tall water gauge beside a finger: the knuckle mark is the target."""
    x, y = context.at(*GAUGE)
    bottom, top = y - 150, y + 150
    left, right = x - 22, x + 22

    def at_level(value):
        return bottom + (top - bottom) * value / 100

    arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, BAND)
    for reach, colour in ((rules.WATER_GREAT, (*AQUA, 90)), (rules.WATER_PERFECT, (*GOLD, 150))):
        arcade.draw_lrbt_rectangle_filled(left, right, at_level(rules.WATER_TARGET - reach),
                                          at_level(rules.WATER_TARGET + reach), colour)
    if level > 0:
        arcade.draw_lrbt_rectangle_filled(left + 6, right - 6, bottom, at_level(level),
                                          (*WATER, 230))
    arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, CREAM, 2)
    mark = at_level(rules.WATER_TARGET)
    arcade.draw_line(left - 10, mark, right + 10, mark, GOLD, 3)

    # The finger beside it: fingertip at the bottom, knuckle level with the mark.
    finger = art.prop_texture("finger_gauge", (mark - bottom) / FINGER_KNUCKLE)
    arcade.draw_texture_rect(finger, arcade.LBWH(right + 14, bottom, finger.width, finger.height),
                             pixelated=True)
    draw_label("knuckle", left - 16, mark, GOLD, 16, anchor_x="right")
    draw_label(f"{round(level)}%", x, bottom - 30, CREAM, 18)


class HeatStep(KamaStep):
    id = "kama_heat"
    title = "Choro-choro, pappa"
    instruction = "A/D or LEFT/RIGHT, the mouse wheel or drag the knob - keep the flame in the band"
    demo = ("key", "A / D")
    KEY_RATE = 0.8          # flame per second while a key is held
    WHEEL_STEP = 0.1
    DRAG_RATE = 1 / 220     # flame per pixel dragged
    LID_DROP = 0.35         # seconds for the lid to fall on
    LID_HEIGHT = 90.0       # px it falls from
    DOWN_KEYS = (arcade.key.A, arcade.key.LEFT)
    UP_KEYS = (arcade.key.D, arcade.key.RIGHT)

    def __init__(self, pot):
        super().__init__(pot)
        self.rhyme = rules.HeatRhyme()
        self.boil_sound = sounds.Loop("boil_loop")
        self.rattle_sound = sounds.Loop("lid_rattle")

    def on_start(self):
        self.rhyme = rules.HeatRhyme()
        self.flame = 0.0
        self.down = set()           # keys held
        self.dragging = False
        self.lit = False
        self.landed = False
        self.trail = []             # (time, flame) for the line on the timeline
        self.trail_timer = 0.0
        self.spill_left = 0.0
        self.steam = Trickle()
        self.spill = Trickle()
        self.pot.lid_on = True
        self.pot.lid_lift = self.LID_HEIGHT

    # -- input ---------------------------------------------------------------
    def on_key_press(self, key, modifiers):
        if key in self.DOWN_KEYS or key in self.UP_KEYS:
            self.down.add(key)

    def on_key_release(self, key, modifiers):
        self.down.discard(key)

    def on_mouse_press(self, x, y, button, modifiers):
        knob_x, knob_y = self.pot.knob
        self.dragging = math.hypot(x - knob_x, y - knob_y) <= 60

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.dragging:
            self._set_flame(self.flame + (dx + dy) * self.DRAG_RATE)

    def on_mouse_release(self, x, y, button, modifiers):
        self.dragging = False

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        self._set_flame(self.flame + scroll_y * self.WHEEL_STEP)

    def _set_flame(self, value):
        self.flame = min(max(value, 0.0), 1.0)
        if not self.lit and self.flame > 0.02:
            self.lit = True
            sounds.play("gas_ignite")
            if self.fx is not None:
                self.fx.screen.burst(presets.SPARKS, self.pot.x, self.pot.base - 8, count=12)

    def silence(self):
        self.boil_sound.stop()
        self.rattle_sound.stop()

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        pot, fx = self.pot, self.fx
        self._drop_lid()
        up = any(key in self.down for key in self.UP_KEYS)
        down = any(key in self.down for key in self.DOWN_KEYS)
        if up != down:
            self._set_flame(self.flame + (self.KEY_RATE if up else -self.KEY_RATE) * dt)

        boiled_over = self.rhyme.update(dt, self.flame)
        pot.flame, pot.boil = self.flame, self.rhyme.boil
        boil = pot.boil

        self.trail_timer -= dt
        if self.trail_timer <= 0:
            self.trail.append((self.rhyme.time, self.flame))
            self.trail_timer = 0.1

        # Everything the pot does follows the boil. Past three quarters the
        # lid starts to rattle, louder and wider the harder it boils.
        self.boil_sound.set(boil)
        rattle = (boil - 0.75) / 0.25 if boil > 0.75 else 0.0
        pot.jitter = 6 * rattle
        self.rattle_sound.set(rattle)
        self.context.heat = ([(pot.x - 170, pot.y - 40, 340, 330, 1.4 * boil)]
                             if boil > 0.05 else [])
        if fx is not None:
            for _ in range(self.steam.take(2 + 30 * boil, dt)):
                fx.screen.burst(presets.STEAM, pot.x + random.uniform(-30, 30),
                                pot.lid_top - 10, count=1)
            if self.spill_left > 0:
                # Foam pushes out from under the lid, at the rim's edges.
                for _ in range(self.spill.take(40, dt)):
                    side = random.choice((-1, 1))
                    fx.screen.burst(SPILL, pot.x + side * (pot.rim_half + 4), pot.y, count=1)
        self.spill_left = max(0.0, self.spill_left - dt)

        if boiled_over:
            self._boil_over()
        if self.rhyme.done:
            self.finish(self.rhyme.score(), fraction=round(self.rhyme.fraction, 3),
                        boiled_over=self.rhyme.boiled_over)

    def _drop_lid(self):
        """The lid falls on with a little bounce, and lands with a thunk."""
        t = self.elapsed / self.LID_DROP
        self.pot.lid_lift = max(-6.0, self.LID_HEIGHT * (1.0 - ease_out_back(t)))
        if t >= 1.0 and not self.landed:
            self.landed = True
            self.pot.lid_lift = 0.0
            sounds.play("wood_thunk")
            if self.fx is not None:
                self.fx.shake_screen(3)

    def _boil_over(self):
        sounds.play("steam_hiss")
        self.spill_left = 1.5
        self.context.events.emit(ev.BOILED_OVER, station=self.context.station_id)
        if self.fx is not None:
            self.fx.pop("Boiled over!", self.pot.x, self.pot.lid_top + 60, WARNING)
            self.fx.shake_screen(4)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        self.pot.draw(self.fx is not None)
        self._draw_rhyme()
        self._draw_timeline()

    def _draw_rhyme(self):
        """The rhyme's line for now, in a band to the right of the pot."""
        _left, _bottom, right, _top = self.context.area
        band_left, y = self.context.at(0.47, 0.88)
        x = (band_left + right) / 2
        romaji, english = self.rhyme.line
        arcade.draw_lrbt_rectangle_filled(band_left, right, y - 58, y + 26, BAND)
        draw_label(romaji, x, y, GOLD, 30)
        draw_label(english, x, y - 36, CREAM, 18)

    def _draw_timeline(self):
        """The rhyme as a strip: time across, flame up. The gold boxes are
        where the flame should be; the line is where it has been."""
        left, bottom = self.context.at(0.50, 0.68)
        right, top = self.context.at(0.95, 0.78)

        def at_time(t):
            return left + (right - left) * t / rules.RHYME_SECONDS

        def at_flame(f):
            return bottom + (top - bottom) * f

        arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, BAND)
        for index, (start, end, low, high, *_line) in enumerate(rules.RHYME):
            alpha = 190 if index == self.rhyme.phase else 90
            arcade.draw_lrbt_rectangle_filled(at_time(start), at_time(end), at_flame(low),
                                              max(at_flame(high), at_flame(low) + 4),
                                              (*GOLD, alpha))
            if index:
                arcade.draw_line(at_time(start), bottom, at_time(start), top, CREAM, 1)
        points = [(at_time(t), at_flame(f)) for t, f in self.trail]
        if len(points) > 1:
            arcade.draw_line_strip(points, CREAM, 3)
        now = at_time(self.rhyme.time)
        arcade.draw_line(now, bottom - 6, now, top + 6, GOLD, 3)
        low, high = self.rhyme.band
        colour = GOLD if low <= self.flame <= high else WARNING
        arcade.draw_circle_filled(now, at_flame(self.flame), 9, colour)
        arcade.draw_circle_outline(now, at_flame(self.flame), 9, INK, 2)


class RestStep(KamaStep):
    id = "kama_rest"
    title = "Let it rest"
    instruction = "Never lift the lid! Let the rice rest"
    LINES = {1: ("Mum", "Just a little peek?"), 2: ("Dad", "Is it ready yet? It smells ready!")}
    EARLY_SECONDS = 1.0     # the lid popping off, before the stars
    REVEAL_SECONDS = 1.6    # the lid sliding away and the rice turning glossy

    def __init__(self, pot):
        super().__init__(pot)
        self.rest = rules.RestTemptation()

    def on_start(self):
        self.rest = rules.RestTemptation()
        self.rattle = 0.0           # seconds of hard rattle left
        self.bubble = None          # [speaker, line, seconds left]
        self.ending = None          # "early" or "reveal"
        self.ending_time = 0.0
        self.glinted = False
        self.steam = Trickle()
        self.pot.lid_on = True
        self.pot.lid_lift = self.pot.lid_side = 0.0

    def on_key_press(self, key, modifiers):
        if key == arcade.key.E and self.ending is None:
            self._lift_early()

    def force_perfect(self):
        self.pot.cooked = 1.0
        self.pot.lid_on = False
        self.context.events.emit(ev.RICE_COOKED, station=self.context.station_id)
        super().force_perfect()

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        pot, fx = self.pot, self.fx
        pot.flame = max(0.0, pot.flame - 2.0 * dt)      # the flames shrink away
        pot.boil *= math.exp(-0.4 * dt)

        if self.ending is None:
            for number in self.rest.update(dt):
                self._bait(number)
            if self.rest.done:
                self._reveal()
        else:
            self._play_ending(dt)

        self.rattle = max(0.0, self.rattle - dt)
        pot.jitter = 7.0 if self.rattle > 0 else 0.0
        if self.bubble is not None:
            self.bubble[2] -= dt
            if self.bubble[2] <= 0:
                self.bubble = None
        self.context.heat = ([(pot.x - 170, pot.y - 40, 340, 330, 1.4 * pot.boil)]
                             if pot.boil > 0.05 and self.ending is None else [])
        if fx is not None and self.ending is None:
            for _ in range(self.steam.take(3 + 12 * pot.boil, dt)):
                fx.screen.burst(presets.STEAM, pot.x + random.uniform(-30, 30),
                                pot.lid_top - 10, count=1)

    def _bait(self, number):
        """The lid rattles hard and someone tempts you to peek."""
        self.rattle = 0.6
        self.bubble = [*self.LINES[number], 2.4]
        sounds.play("lid_rattle")
        self.context.events.emit(ev.LID_BAIT, which=number)
        if self.fx is not None:
            self.fx.shake_screen(2)

    def _lift_early(self):
        self.rest.lift()
        self.ending, self.ending_time = "early", 0.0
        self.bubble = None
        self.pot.cooked = 0.45      # not quite done
        sounds.play("steam_hiss")
        self.context.events.emit(ev.LID_LIFTED_EARLY, station=self.context.station_id)
        if self.fx is not None:
            self.fx.screen.burst(presets.STEAM_JET, self.pot.x, self.pot.y + 20, count=60)

    def _reveal(self):
        self.ending, self.ending_time = "reveal", 0.0
        self.bubble = None
        sounds.play("steam_hiss")
        self.context.events.emit(ev.RICE_COOKED, station=self.context.station_id)
        if self.fx is not None:
            self.fx.screen.burst(REVEAL_STEAM, self.pot.x, self.pot.y + 20)
            self.fx.screen.burst(presets.STEAM_JET, self.pot.x, self.pot.y + 20, count=20)

    def _play_ending(self, dt):
        pot = self.pot
        self.ending_time += dt
        t = self.ending_time
        if self.ending == "early":
            pot.lid_lift = 130 * ease_out_back(t / 0.3)
            pot.lid_side = 40 * _smooth(t)
            if t >= self.EARLY_SECONDS:
                self.finish(1, lifted_early=True)
            return
        pot.lid_lift = 80 * _smooth(t / 0.8)
        pot.lid_side = 320 * _smooth((t - 0.2) / 0.6)
        pot.cooked = min(1.0, t / 0.6)
        if t >= 0.35 and not self.glinted:
            self.glinted = True
            if self.fx is not None:
                self.fx.screen.burst(presets.GLINTS, pot.x, pot.y, count=16)
        if t >= self.REVEAL_SECONDS:
            self.finish(3)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        pot, context = self.pot, self.context
        pot.draw(self.fx is not None)
        if self.ending is None:
            self._draw_countdown()
            if self.rest.tempting and int(self.rest.time * 6) % 2 == 0:
                y = pot.lid_top + 50
                arcade.draw_lrbt_rectangle_filled(pot.x - 140, pot.x + 140, y - 24, y + 24, BAND)
                draw_label("[E] Lift lid?", pot.x, y, GOLD, 26)
        if self.bubble is not None:
            speaker, line, _left = self.bubble
            _left_edge, _bottom, right, top = context.area
            box_right, box_top = right - 40, top - 90
            box_left, box_bottom = box_right - 640, box_top - 80
            arcade.draw_triangle_filled(box_left + 60, box_bottom, box_left + 100, box_bottom,
                                        box_left + 40, box_bottom - 30, CREAM)
            arcade.draw_lrbt_rectangle_filled(box_left, box_right, box_bottom, box_top, CREAM)
            arcade.draw_lrbt_rectangle_outline(box_left, box_right, box_bottom, box_top, INK, 3)
            draw_label(f'{speaker}: "{line}"', (box_left + box_right) / 2,
                       (box_bottom + box_top) / 2, INK, 20)

    def _draw_countdown(self):
        x, y = self.context.at(*COUNTDOWN)
        left = self.rest.left
        arcade.draw_circle_filled(x, y, 78, BAND)
        arcade.draw_arc_outline(x, y, 132, 132, GOLD, 90 - 360 * left / rules.REST_SECONDS,
                                90, 10)
        draw_label(str(math.ceil(left)), x, y, CREAM, 36)


# ==========================================================================
# The station
# ==========================================================================
class KamaStation(StationPanel):
    title = "Kama rice"
    backdrop = "closeup_rice"

    def make_steps(self):
        self.pot = KamaPot(self.context)
        return [PourStep(self.pot), HeatStep(self.pot), RestStep(self.pot)]

    def update(self, dt):
        super().update(dt)
        self.pot.update(dt)     # the fire keeps flickering between steps too
