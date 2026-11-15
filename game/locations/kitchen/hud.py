"""What the kitchen shows on top of the room.

The objective card. The scene hides it while a station panel is open.
"""

import arcade

from game.app.constants import SCREEN_HEIGHT
from game.locations.kitchen.panel import draw_label
from game.shared.text import label
from game.shared.widgets import panel as ui

TEXT = (240, 236, 224)

DISH_ICONS = {"nigiri": "dish_nigiri", "gyudon": "dish_gyudon",
              "fried_rice": "dish_fried_rice"}

SLIDE_SECONDS = 0.3     # a new objective sliding in


class KitchenHud:
    def __init__(self):
        self.objective = ""
        self.slide = 1.0
        self._heading = None    # the objective card's text, built on first draw
        self._text = None

    def update(self, dt, objective, inventory):
        if objective != self.objective:
            self.objective = objective
            self.slide = 0.0
        self.slide = min(1.0, self.slide + dt / SLIDE_SECONDS)

    def draw(self, progress):
        self._draw_objective()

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


