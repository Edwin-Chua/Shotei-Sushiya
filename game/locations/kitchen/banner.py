"""The "Gyudon complete!" banner.

The shared collection banner (icon pop, sparkles) with the kitchen's own
words, the dish's stars underneath, and the kitchen's dish jingle in place
of the shared chime.
"""

import math
import random

from game.app.constants import SCREEN_WIDTH
from game.locations.kitchen import sounds
from game.locations.kitchen.panel import CREAM, GOLD, draw_label, draw_star
from game.shared.widgets.collection import CollectionPopup


class DishBanner(CollectionPopup):
    HOLD_SECONDS = 1.6     # a little longer than an egg, there are stars to read

    def __init__(self):
        super().__init__()
        self.stars = 0
        self.suffix = "complete!"

    def show(self, icon, label, stars=0, suffix="complete!"):
        """As the shared banner's show(), but with the dish jingle rather
        than the item chime, which would play over it."""
        self.stars = stars
        self.suffix = suffix
        self.active = True
        self.elapsed = 0.0
        self.icon = icon
        self.label = label
        self._sparkles = [
            (random.uniform(0, math.tau), random.uniform(0.75, 1.0),
             random.uniform(*self.SPARKLE_SIZE_RANGE), random.uniform(0, math.tau))
            for _ in range(self.SPARKLE_COUNT)
        ]
        sounds.play("jingle_dish_complete")

    def _draw_banner(self, phase, amount, alpha):
        x = SCREEN_WIDTH / 2
        y = self.ICON_Y - self.ICON_SIZE / 2 - 60
        text = f"{self.label} {self.suffix}"
        draw_label(text, x + 3, y - 3, (74, 46, 18, alpha), 32)
        draw_label(text, x, y, (*self.BANNER_TEXT_COLOR, alpha), 32)
        if not self.stars:
            return
        for star in range(3):
            lit = star < self.stars
            draw_star(x + (star - 1) * 54, y - 58, 20, GOLD if lit else CREAM,
                      alpha=alpha if lit else alpha // 4)
