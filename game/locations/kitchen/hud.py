"""What the kitchen shows on top of the room.

The objective, the three dishes with their stars, the rice that is left and
the pantry. The scene hides all of it while a station panel is open.
"""

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.locations.kitchen import art, scoring
from game.locations.kitchen.panel import CREAM, GOLD, draw_label, draw_star

# The same dark plate as Scene 1's objective, so the HUD feels like one game.
PLATE = (18, 26, 34, 190)
EDGE = (150, 170, 186)
LABEL = (247, 214, 138)
TEXT = (240, 236, 224)

DISH_ICONS = {"nigiri": "dish_nigiri", "gyudon": "dish_gyudon",
              "fried_rice": "dish_fried_rice"}
PANTRY_ICONS = (("processed_rice", "icon_rice"), ("sushi_fish", "icon_fish"),
                ("beef", "icon_beef"), ("eggs", "icon_egg"), ("vegetables", "icon_veg"))

SLIDE_SECONDS = 0.3     # a new objective sliding in
FLICK_SECONDS = 0.25    # a pantry count jumping when it changes


def _plate(left, bottom, right, top):
    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, PLATE)
    arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, EDGE, 2)


def _icon(name, x, y, height, alpha=255):
    texture = art.prop_texture(name, height)
    arcade.draw_texture_rect(
        texture, arcade.LRBT(x - texture.width / 2, x + texture.width / 2,
                             y - texture.height / 2, y + texture.height / 2),
        alpha=alpha, pixelated=True)


class KitchenHud:
    def __init__(self):
        self.objective = ""
        self.slide = 1.0
        self.counts = {}
        self.flicks = {}

    def update(self, dt, objective, inventory):
        if objective != self.objective:
            self.objective = objective
            self.slide = 0.0
        self.slide = min(1.0, self.slide + dt / SLIDE_SECONDS)
        for field, _icon_name in PANTRY_ICONS:
            value = getattr(inventory, field)
            if field in self.counts and self.counts[field] != value:
                self.flicks[field] = FLICK_SECONDS
            self.counts[field] = value
        for field in list(self.flicks):
            self.flicks[field] -= dt
            if self.flicks[field] <= 0:
                del self.flicks[field]

    def draw(self, progress):
        self._draw_objective()
        self._draw_dishes(progress)
        self._draw_pantry()

    def _draw_objective(self):
        if not self.objective:
            return
        width, height = 760, 84
        eased = 1.0 - (1.0 - self.slide) ** 3
        left = 30 - (width + 40) * (1.0 - eased)
        top = SCREEN_HEIGHT - 28
        _plate(left, top - height, left + width, top)
        draw_label("OBJECTIVE", left + 18, top - 30, LABEL, 14, anchor_x="left",
                   anchor_y="baseline")
        draw_label(self.objective, left + 18, top - 64, TEXT, 22, anchor_x="left",
                   anchor_y="baseline")

    def _draw_dishes(self, progress):
        right, top = SCREEN_WIDTH - 30, SCREEN_HEIGHT - 28
        left, bottom = right - 360, top - 170
        _plate(left, bottom, right, top)
        for index, dish in enumerate(scoring.DISHES):
            x, y = left + 70 + index * 110, top - 56
            done = progress.dish_done(dish)
            _icon(DISH_ICONS[dish], x, y, 60, alpha=255 if done else 70)
            stars = progress.dish_stars(dish)
            for star in range(3):
                lit = star < stars
                draw_star(x - 26 + star * 26, y - 50, 10, GOLD if lit else CREAM,
                          alpha=255 if lit else 60)

        y = bottom + 24
        if not progress.rice_ready:
            draw_label("Rice not cooked yet", left + 18, y, (*TEXT, 170), 16,
                       anchor_x="left", bold=False)
            return
        sushi, plain = progress.rice_portions()
        draw_label("Sushi rice", left + 18, y, TEXT, 16, anchor_x="left", bold=False)
        self._dot(left + 150, y, sushi)
        draw_label("Plain rice", left + 185, y, TEXT, 16, anchor_x="left", bold=False)
        self._dot(left + 310, y, plain >= 1)
        self._dot(left + 334, y, plain >= 2)

    @staticmethod
    def _dot(x, y, full):
        if full:
            arcade.draw_circle_filled(x, y, 8, CREAM)
        else:
            arcade.draw_circle_outline(x, y, 8, (*CREAM, 120), 2)

    def _draw_pantry(self):
        left, bottom = 24, 46
        _plate(left, bottom, left + 30 + len(PANTRY_ICONS) * 100, bottom + 64)
        for index, (field, icon_name) in enumerate(PANTRY_ICONS):
            x, y = left + 42 + index * 100, bottom + 32
            _icon(icon_name, x, y, 44)
            flick = self.flicks.get(field, 0.0) / FLICK_SECONDS
            draw_label(f"x{self.counts.get(field, 0)}", x + 30, y,
                       GOLD if flick > 0 else TEXT, int(18 * (1 + 0.35 * flick)),
                       anchor_x="left")
