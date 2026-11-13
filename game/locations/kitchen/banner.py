"""The "Gyudon complete!" banner.

The shared collection banner (icon pop, sparkles, chime) with the kitchen's
own words and the dish's stars underneath.
"""

from game.app.constants import SCREEN_WIDTH
from game.locations.kitchen.panel import CREAM, GOLD, draw_label, draw_star
from game.shared.widgets.collection import CollectionPopup


class DishBanner(CollectionPopup):
    HOLD_SECONDS = 1.6     # a little longer than an egg, there are stars to read

    def __init__(self):
        super().__init__()
        self.stars = 0
        self.suffix = "complete!"

    def show(self, icon, label, stars=0, suffix="complete!"):
        self.stars = stars
        self.suffix = suffix
        super().show(icon, label)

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
