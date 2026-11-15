"""
[Member 2] Scene 2 - the objective card in the top-left corner.

The same quest card the restaurant (Scene 1) and the kitchen show: a paper
panel in a timber frame, a coral "!" badge, and OBJECTIVE over one line of
what to do next. When the line changes the card slides in again from the
left, so the player notices there is something new to do.

What the line says is the island's business (FishIslandScene._objective);
this only draws it.
"""

import arcade

from game.app.constants import SCREEN_HEIGHT
from game.shared.text import label
from game.shared.widgets import panel

SLIDE_SECONDS = 0.35    # a new objective sliding in, as in the restaurant
LEFT = 26               # the card's resting left edge
TOP_GAP = 24            # and how far below the top of the canvas it hangs
HEIGHT = 100
MIN_WIDTH = 380
SLIDE_FROM = 80         # how far left of its place a new card starts


class ObjectiveCard:
    """Handed the current objective every frame by update(); draw() puts the
    card up. Nothing is drawn while there is no objective."""

    def __init__(self):
        self.text = ""
        self.slide = 1.0        # 0 the moment it changed, 1 settled in place
        self._heading = None    # the Text objects, built on the first draw
        self._line = None
        self._badge = None

    @property
    def bottom(self):
        """The card's lower edge, for whatever is laid out underneath it."""
        return SCREEN_HEIGHT - TOP_GAP - HEIGHT

    def update(self, dt, text):
        if text != self.text:
            self.text = text
            self.slide = 0.0
        self.slide = min(1.0, self.slide + dt / SLIDE_SECONDS)

    def draw(self):
        if not self.text:
            return
        if self._heading is None:
            self._heading = label("OBJECTIVE", 0, 0, panel.CORAL, 15, anchor_y="center")
            self._line = label("", 0, 0, panel.INK, 23, anchor_y="center")
            self._badge = label("!", 0, 0, panel.PAPER, 22, anchor_x="center",
                                anchor_y="center")
        if self._line.text != self.text:
            self._line.text = self.text
        eased = 1.0 - (1.0 - self.slide) ** 3
        left = LEFT - (1.0 - eased) * SLIDE_FROM
        top = SCREEN_HEIGHT - TOP_GAP
        width = max(MIN_WIDTH, self._line.content_width + 120)
        panel.draw_panel(left, top - HEIGHT, left + width, top, radius=20, rim_width=3)
        badge_x, badge_y = left + 44, top - HEIGHT / 2
        arcade.draw_circle_filled(badge_x, badge_y - 2, 22, (20, 14, 10, 70))
        arcade.draw_circle_filled(badge_x, badge_y, 21, panel.TIMBER)
        arcade.draw_circle_filled(badge_x, badge_y, 17, panel.CORAL)
        self._badge.position = (badge_x, badge_y + 1)
        self._badge.draw()
        self._heading.position = (left + 80, top - 31)
        self._heading.draw()
        self._line.position = (left + 80, top - 65)
        self._line.draw()
