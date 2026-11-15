"""Serving the feast.

    Tray            the three dishes, carried over the player's head from the
                    pass to the table
    HappinessMeter  nine segments at the top of the screen, filled by the
                    stars of each dish as it is tasted
    FeastSequence   the meal itself, played without input: the dishes land
                    on the table, "Itadakimasu!", the parents taste each dish
                    and react to its stars, "Gochisōsama deshita!"

The sequence is a list of beats, each a few timed cues. F8 skips a beat by
firing the rest of its cues at once, so skipping never loses a star or a
reaction. Every number comes from scoring.py.
"""

import math
from dataclasses import replace

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.locations.kitchen import art, layout, scoring, sounds, story
from game.locations.kitchen import events as ev
from game.locations.kitchen.fx import presets
from game.locations.kitchen.hud import DISH_ICONS
from game.locations.kitchen.panel import CREAM, GOLD, INK, draw_label, draw_star, ease_out_back
from game.locations.kitchen.stations.counter import nigiri_platter
from game.shared.player.character import direction_from_vector

# The dishes in the order they are laid out (one per layout.DISH_SPOTS) and
# tasted. The hot ones steam; sushi is served cool.
ORDER = scoring.DISHES
HOT = ("gyudon", "fried_rice")
WISP = replace(presets.STEAM, speed=(12, 28), jitter=5, opacity=0.45)

# How big each dish is drawn: the nigiri platter by its width, the others by
# their height, px.
TRAY_SIZES = {"nigiri": 46, "gyudon": 28, "fried_rice": 24}
TABLE_SIZES = {"nigiri": 84, "gyudon": 50, "fried_rice": 44}

TRAY_WIDTH = 124
TRAY_STAND_IN = (124, 30)
TRAY_RISE = 18              # px above the top of the player's head
TRAY_BOB = 3                # px it bobs of its own
TRAY_SPOTS = (-38, 0, 38)   # where each dish sits along the tray, px from its middle

_stand_ins = {}


def dish_texture(dish, size):
    if dish == "nigiri":
        platter = nigiri_platter()
        return platter, size / platter.width
    texture = art.prop_texture(DISH_ICONS[dish], size)
    return texture, 1.0


def draw_dish(dish, x, bottom, size, scale=1.0):
    """A finished dish standing on `bottom`, `size` big (see TRAY_SIZES)."""
    texture, fit = dish_texture(dish, size)
    width, height = texture.width * fit * scale, texture.height * fit * scale
    arcade.draw_texture_rect(texture, arcade.LBWH(x - width / 2, bottom, width, height),
                             pixelated=True)


def tray_texture():
    if art.exists("tray"):
        texture = art.prop_texture("tray", 64)
        return texture, TRAY_WIDTH / texture.width
    texture = _stand_ins.get("tray")
    if texture is None:
        art._report_missing("tray")
        texture = _stand_ins["tray"] = arcade.Texture(art.stand_in_image("tray", TRAY_STAND_IN),
                                                      hash="kitchen-tray-stand-in")
    return texture, 1.0


class Tray:
    """The three dishes on a tray, carried over the player's head. It is
    anchored to the boots and the sprite's height, not to the walking bob,
    and bobs a little of its own."""

    STEAM_EVERY = 0.45

    def __init__(self):
        self.clock = 0.0
        self.steam = 0.0

    def top(self, x, head):
        """The tray's middle, for a player whose head is at `head`."""
        return x, head + TRAY_RISE + TRAY_BOB * math.sin(self.clock * 3.0)

    def update(self, dt, fx, x, head):
        self.clock += dt
        self.steam += dt
        if self.steam >= self.STEAM_EVERY:
            self.steam = 0.0
            _middle_x, y = self.top(x, head)
            for dish, offset in zip(ORDER, TRAY_SPOTS):
                if dish in HOT:
                    fx.world.burst(WISP, x + offset, y + TRAY_SIZES[dish], count=1)

    def draw(self, x, head):
        x, y = self.top(x, head)
        texture, fit = tray_texture()
        width, height = texture.width * fit, texture.height * fit
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y, width, height), pixelated=True)
        for dish, offset in zip(ORDER, TRAY_SPOTS):
            draw_dish(dish, x + offset, y + height * 0.1, TRAY_SIZES[dish])


class HappinessMeter:
    """Nine segments at the top of the screen. Stars are added at once but
    shown a segment at a time, each with a sparkle."""

    SEGMENTS = 9
    FILL_SECONDS = 0.25     # between one segment lighting and the next
    SIZE = (46, 24)
    GAP = 8

    def __init__(self):
        self.target = 0
        self.shown = 0
        self.timer = 0.0

    def add(self, stars):
        self.target = min(self.SEGMENTS, self.target + stars)

    def fill_now(self):
        self.shown = self.target

    def segment(self, index):
        """The middle of a segment on the screen."""
        width, _height = self.SIZE
        span = self.SEGMENTS * width + (self.SEGMENTS - 1) * self.GAP
        return (SCREEN_WIDTH / 2 - span / 2 + width / 2 + index * (width + self.GAP),
                SCREEN_HEIGHT - 86)

    def update(self, dt, fx):
        if self.shown >= self.target:
            self.timer = 0.0
            return
        self.timer += dt
        if self.timer >= self.FILL_SECONDS:
            self.timer = 0.0
            self.shown += 1
            if fx is not None:
                fx.screen.burst(presets.GLINTS, *self.segment(self.shown - 1), count=5)

    def draw(self):
        width, height = self.SIZE
        first_x, y = self.segment(0)
        last_x, _y = self.segment(self.SEGMENTS - 1)
        arcade.draw_lrbt_rectangle_filled(first_x - width / 2 - 16, last_x + width / 2 + 16,
                                          y - height / 2 - 14, y + height / 2 + 44,
                                          (24, 16, 12, 205))
        draw_label("Happiness", SCREEN_WIDTH / 2, y + height / 2 + 20, CREAM, 18)
        for index in range(self.SEGMENTS):
            x, _y = self.segment(index)
            lit = index < self.shown
            arcade.draw_lrbt_rectangle_filled(x - width / 2, x + width / 2, y - height / 2,
                                              y + height / 2, GOLD if lit else (70, 52, 40))
            arcade.draw_lrbt_rectangle_outline(x - width / 2, x + width / 2, y - height / 2,
                                               y + height / 2, INK, 2)


class Beat:
    """One part of the meal: how long it lasts, and what happens when."""

    def __init__(self, seconds, cues):
        self.seconds = seconds
        self.cues = sorted(cues, key=lambda cue: cue[0])   # [(seconds in, action)]
        self.fired = 0

    def fire_until(self, time):
        while self.fired < len(self.cues) and self.cues[self.fired][0] <= time:
            self.cues[self.fired][1]()
            self.fired += 1


class FeastSequence:
    ZOOM = 1.4              # the camera on the table
    CAMERA_SECONDS = 0.8    # easing in to the table
    PAN_SECONDS = 0.6       # from one dish to the next
    LAND_GAP = 0.3          # between one dish landing on the table and the next
    STAR_GAP = 0.25         # between one star popping over a dish and the next
    DING_SPEEDS = (1.0, 1.12, 1.26)
    HEARTS = {1: 2, 2: 4, 3: 7}
    EAT_SECONDS = 2.0

    def __init__(self, scene):
        self.scene = scene
        self.meter = HappinessMeter()
        self.landed = {}            # dish -> seconds since it landed on the table
        self.stars = {}             # dish -> [seconds since each star popped]
        self.title = None           # [text, gloss, seconds shown, seconds to show]
        self.camera = ((SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2), 1.0)
        self._move = None           # (from, to, seconds, seconds done)
        self.time = 0.0
        self.index = 0
        self.done = False
        self.beats = [Beat(1.0, [(0.0, self._arrive)]),
                      Beat(0.4 + len(ORDER) * self.LAND_GAP + 0.6,
                           [(0.0, self._tray_down)]
                           + [(0.4 + index * self.LAND_GAP, lambda dish=dish: self._land(dish))
                              for index, dish in enumerate(ORDER)]),
                      Beat(3.0, [(0.0, self._itadakimasu)])]
        for index, dish in enumerate(ORDER):
            self.beats.append(self._tasting(index, dish))
        self.beats.append(Beat(3.2, [(0.0, self._gochisosama), (3.1, self._finished)]))

    # -- the beats -----------------------------------------------------------------
    def _tasting(self, index, dish):
        stars = self.scene.progress.dish_stars(dish)
        start = self.PAN_SECONDS + self.EAT_SECONDS
        cues = [(0.0, lambda: self._taste(index)),
                *((start + n * self.STAR_GAP, lambda n=n: self._pop_star(dish, n))
                  for n in range(stars)),
                (start + 0.8, lambda: self._react(dish, stars)),
                (start + 1.0, lambda: self.meter.add(stars)),
                (7.9, lambda: self.scene.events.emit(ev.DISH_TASTED, dish=dish, stars=stars))]
        return Beat(8.0, cues)

    def _arrive(self):
        """The player at the serve spot, facing the table; the camera eases in."""
        character = self.scene.character
        character.place_feet(*layout.SERVE_STAND)
        x, y = layout.SERVE_STAND
        table_x, table_y = layout.TABLE_CENTRE
        character.face(direction_from_vector(table_x - x, table_y - y,
                                             character.art.directions, character.facing))
        self._camera_to(layout.TABLE_CENTRE, self.ZOOM, self.CAMERA_SECONDS)

    def _tray_down(self):
        self.scene.carrying = None

    def _land(self, dish):
        self.landed[dish] = 0.0
        sounds.play("plate_place")
        fx = self._fx
        if fx is not None and dish in HOT:
            x, y = self._spot(dish)
            fx.world.burst(presets.STEAM, x, y + 30, count=6)

    def _itadakimasu(self):
        self.title = [*story.ITADAKIMASU, 0.0, 2.8]
        sounds.play("taiko_don")
        self.scene.progress.start_feast()
        self.scene.events.emit(ev.FEAST_STARTED)
        for parent in self.scene.family.parents:
            parent.play("happy", 1.5)
        fx = self._fx
        if fx is not None:
            fx.screen.burst(presets.PETALS, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 240)

    def _taste(self, index):
        self._camera_to(layout.DISH_SPOTS[index], self.ZOOM, self.PAN_SECONDS)
        for parent in self.scene.family.parents:
            parent.play("eat", self.PAN_SECONDS + self.EAT_SECONDS)

    def _pop_star(self, dish, number):
        self.stars.setdefault(dish, []).append(0.0)
        sounds.play("star_ding", self.DING_SPEEDS[min(number, len(self.DING_SPEEDS) - 1)])

    def _react(self, dish, stars):
        speaker, line = story.FEAST_REACTIONS[dish][stars]
        family = self.scene.family
        family.by_name[speaker].say(story.say(line, self.scene.state), seconds=3.0)
        fx = self._fx
        if fx is not None:
            x, y = self._spot(dish)
            fx.world.burst(presets.HEARTS, x, y + 50, count=self.HEARTS[stars])

    def _gochisosama(self):
        self.title = [*story.GOCHISOSAMA, 0.0, 3.0]
        for parent in self.scene.family.parents:
            parent.play("happy", 2.5)
        self._camera_to(layout.TABLE_CENTRE, self.ZOOM, self.PAN_SECONDS)

    def _finished(self):
        self.scene.events.emit(ev.FEAST_FINISHED)

    # -- helpers -------------------------------------------------------------------
    @property
    def _fx(self):
        fx = self.scene.fx
        return fx if fx.enabled else None

    def _spot(self, dish):
        return layout.DISH_SPOTS[ORDER.index(dish)]

    def _camera_to(self, target, zoom, seconds):
        self._move = (self.camera, (target, zoom), seconds, 0.0)

    # -- every frame -----------------------------------------------------------------
    def update(self, dt):
        if self.done:
            return
        self.time += dt
        if self._move is not None:
            start, end, seconds, done = self._move
            done += dt
            t = min(1.0, done / seconds)
            t = t * t * (3 - 2 * t)
            (sx, sy), szoom = start
            (ex, ey), ezoom = end
            self.camera = ((sx + (ex - sx) * t, sy + (ey - sy) * t), szoom + (ezoom - szoom) * t)
            self._move = None if done >= seconds else (start, end, seconds, done)
        for dish in self.landed:
            self.landed[dish] += dt
        for popped in self.stars.values():
            popped[:] = [age + dt for age in popped]
        if self.title is not None:
            self.title[2] += dt
            if self.title[2] >= self.title[3]:
                self.title = None
        self.meter.update(dt, self._fx)
        beat = self.beats[self.index]
        beat.fire_until(self.time)
        if self.time >= beat.seconds:
            self._next()

    def skip(self):
        """F8: the rest of this beat at once, then the next."""
        if self.done:
            return
        self.beats[self.index].fire_until(float("inf"))
        if self._move is not None:
            start, end, seconds, _done = self._move
            self._move = (start, end, seconds, seconds)
        self.meter.fill_now()
        self._next()

    def _next(self):
        self.index += 1
        self.time = 0.0
        if self.index >= len(self.beats):
            self.done = True
            self.meter.fill_now()
            self.title = None

    # -- drawing -------------------------------------------------------------------
    def draw_table(self):
        """The dishes on the table, each popping as it lands."""
        for dish, age in self.landed.items():
            x, y = self._spot(dish)
            scale = 0.4 + 0.6 * ease_out_back(age / 0.3)
            draw_dish(dish, x, y - 14, TABLE_SIZES[dish], scale)

    def draw_world(self):
        """Each dish's stars, popping in over it one at a time."""
        for dish, popped in self.stars.items():
            x, y = self._spot(dish)
            for number, age in enumerate(popped):
                radius = 13 * (0.4 + 0.6 * ease_out_back(age / 0.2))
                draw_star(x + (number - 1) * 30, y + 70, radius, GOLD)

    def draw_screen(self):
        """The meter, and the big words of the meal."""
        self.meter.draw()
        if self.title is None:
            return
        text, gloss, shown, seconds = self.title
        grow = 0.6 + 0.4 * ease_out_back(shown / 0.3)
        alpha = int(255 * max(0.0, min(1.0, (seconds - shown) / 0.4)))
        x, y = SCREEN_WIDTH / 2, SCREEN_HEIGHT - 240
        size = int(64 * grow)
        draw_label(text, x + 4, y - 4, (74, 46, 18, alpha), size)
        draw_label(text, x, y, (*GOLD, alpha), size)
        draw_label(gloss, x, y - 66, (*CREAM, alpha), 26)


def rank(results):
    """(happiness, rank key, rank name) for the evening's results."""
    happiness = scoring.happiness(results)
    key, name = scoring.feast_rank(happiness)
    return happiness, key, name

