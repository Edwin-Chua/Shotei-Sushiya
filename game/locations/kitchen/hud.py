"""What the kitchen shows on top of the room.

The objective, the three dishes with their stars, the rice that is left and
the pantry. The scene hides all of it while a station panel is open.
"""

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.locations.kitchen import art, scoring
from game.locations.kitchen.panel import CREAM, GOLD, draw_label, draw_star
from game.shared.text import label
from game.shared.widgets import panel as ui

# A soft dark plate with rounded corners, like the key-hint strip along the
# bottom of every scene.
PLATE = (34, 24, 18, 190)
TEXT = (240, 236, 224)

DISH_ICONS = {"nigiri": "dish_nigiri", "gyudon": "dish_gyudon",
              "fried_rice": "dish_fried_rice"}
# Each ingredient by kind, as the kitchen uses them.
PANTRY_ICONS = (("processed_rice", "icon_rice"), ("salmon", "salmon_whole"),
                ("red_tuna", "red_tuna_whole"), ("white_tuna", "white_tuna_whole"),
                ("beef", "icon_beef"), ("eggs", "icon_egg"), ("carrot", "carrot"),
                ("onion", "onion"), ("corn", "corn"))
PANTRY_STEP = 88        # px from one ingredient to the next along the strip

SLIDE_SECONDS = 0.3     # a new objective sliding in
FLICK_SECONDS = 0.25    # a pantry count jumping when it changes


def _plate(left, bottom, right, top):
    ui.draw_rounded(left, bottom, right, top, 16, PLATE)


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
        self._heading = None    # the objective card's text, built on first draw
        self._text = None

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
        """The same quest card the other scenes show in the top-left corner. It
        slides in again when the objective changes."""
        if self._heading is None:
            self._heading = label("OBJECTIVE", 0, 0, ui.CORAL, 15, anchor_y="center")
            self._text = label("", 0, 0, ui.INK, 23, anchor_y="center")
        if self._text.text != self.objective:
            self._text.text = self.objective
        eased = 1.0 - (1.0 - self.slide) ** 3
        width = max(380, self._text.content_width + 120)
        height = 100
        left = 26 - (1.0 - eased) * 80
        top = SCREEN_HEIGHT - 24
        ui.draw_panel(left, top - height, left + width, top, radius=20, rim_width=3)
        badge_x, badge_y = left + 44, top - height / 2
        arcade.draw_circle_filled(badge_x, badge_y - 2, 22, (20, 14, 10, 70))
        arcade.draw_circle_filled(badge_x, badge_y, 21, ui.TIMBER)
        arcade.draw_circle_filled(badge_x, badge_y, 17, ui.CORAL)
        draw_label("!", badge_x, badge_y + 1, ui.PAPER, 22)
        self._heading.position = (left + 80, top - 31)
        self._heading.draw()
        self._text.position = (left + 80, top - 65)
        self._text.draw()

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
        _plate(left, bottom, left + 30 + len(PANTRY_ICONS) * PANTRY_STEP, bottom + 64)
        for index, (field, icon_name) in enumerate(PANTRY_ICONS):
            x, y = left + 42 + index * PANTRY_STEP, bottom + 32
            _icon(icon_name, x, y, 44)
            flick = self.flicks.get(field, 0.0) / FLICK_SECONDS
            draw_label(f"x{self.counts.get(field, 0)}", x + 30, y,
                       GOLD if flick > 0 else TEXT, int(18 * (1 + 0.35 * flick)),
                       anchor_x="left")
