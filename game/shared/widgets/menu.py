"""Reusable menu buttons, readable labels, footers and the farm's plain scenery.

The front-screen island background lives in game.screens.background; the pause
overlay lives in game.shared.pause.menu."""

import arcade

from game.app.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    SKY_TOP,
    SKY_BOTTOM,
    GRASS_LIGHT,
    GRASS_DARK,
)
from game.shared.art import build_texture, make_sprite
from game.shared.audio import get_click_sound
from game.shared.widgets import panel


# =========================================================================
# 1. SCREEN DRESSING HELPERS
# =========================================================================

def draw_gradient_sky(bands=8, top_y=SCREEN_HEIGHT, bottom_y=380):
    """Vertical gradient sky (the farm draws it if its painting is missing)."""
    band_height = (top_y - bottom_y) / bands
    for i in range(bands):
        t = i / (bands - 1)
        color = tuple(int(SKY_TOP[c] + (SKY_BOTTOM[c] - SKY_TOP[c]) * t) for c in range(3))
        y0 = bottom_y + i * band_height
        y1 = y0 + band_height + 1
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, y0, y1, color)


_GROUND = {}


def draw_dithered_ground(top_y=380, color_a=GRASS_LIGHT, color_b=GRASS_DARK, block=20):
    """Checkerboard grass/dirt dithered ground fallback."""
    key = (top_y, color_a, color_b, block)
    if key not in _GROUND:
        cols = SCREEN_WIDTH // block + 1
        rows = int(top_y) // block + 1
        grid = ["".join("B" if (row + col) % 2 == 0 else "A" for col in range(cols))
                for row in reversed(range(rows))]
        texture = build_texture(f"ground_{int(top_y)}_{block}", grid,
                                {"A": color_a + (255,), "B": color_b + (255,)},
                                scale=block)
        sprites = arcade.SpriteList()
        sprites.append(make_sprite(texture, texture.width / 2, texture.height / 2))
        _GROUND[key] = sprites
    _GROUND[key].draw()


def draw_readable_text(text, x, y, color, font_size=14, anchor_x="left"):
    """Text with an offset dark drop shadow for high-contrast over artwork."""
    arcade.draw_text(text, x + 3, y - 3, (18, 26, 32, 210), font_size=font_size,
                      anchor_x=anchor_x, bold=True)
    arcade.draw_text(text, x, y, color, font_size=font_size,
                      anchor_x=anchor_x, bold=True)


def draw_footer(text):
    """Plain bottom help bar (used by the F4 collider editor)."""
    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, 36, (30, 24, 20, 210))
    arcade.draw_text(text, 24, 10, (255, 250, 230), font_size=15, bold=True)


# =========================================================================
# 2. INTERACTIVE MENU BUTTON COLUMN
# =========================================================================

class Menu:
    """A column of capsule buttons, worked with mouse or keyboard.

    Used by the title screen, the Guide's Back button and the pause menu.
    """

    HEIGHT = 65
    GAP = 18

    UP_KEYS = (arcade.key.UP, arcade.key.W)
    DOWN_KEYS = (arcade.key.DOWN, arcade.key.S)
    TAKE_KEYS = (arcade.key.ENTER, arcade.key.RETURN)

    def __init__(self, labels, centre_x=SCREEN_WIDTH / 2, top=None, width=460):
        self.labels = list(labels)
        self.centre_x = centre_x
        self.width = width
        self.top = SCREEN_HEIGHT / 2 if top is None else top
        self.picked = 0

    @property
    def bottom(self):
        return self.top - len(self.labels) * (self.HEIGHT + self.GAP) + self.GAP

    def _row(self, index):
        top = self.top - index * (self.HEIGHT + self.GAP)
        return (self.centre_x - self.width / 2, top - self.HEIGHT,
                self.centre_x + self.width / 2, top)

    def _row_at(self, x, y):
        for index in range(len(self.labels)):
            left, bottom, right, top = self._row(index)
            if left <= x <= right and bottom <= y <= top:
                return index
        return None

    def draw(self):
        """Rounded capsule buttons (game.shared.widgets.panel.draw_button)."""
        for index, label in enumerate(self.labels):
            left, bottom, right, top = self._row(index)
            panel.draw_button(left, bottom, right, top, label, index == self.picked)

    def on_mouse_motion(self, x, y):
        row = self._row_at(x, y)
        if row is not None:
            self.picked = row

    def on_mouse_press(self, x, y):
        """The label clicked, or None if the click missed every button."""
        row = self._row_at(x, y)
        if row is None:
            return None
        self.picked = row
        get_click_sound().play()
        return self.labels[row]

    def on_key_press(self, key):
        """The label taken, or None if the key only moved the highlight."""
        if key in self.UP_KEYS:
            self.picked = (self.picked - 1) % len(self.labels)
        elif key in self.DOWN_KEYS:
            self.picked = (self.picked + 1) % len(self.labels)
        elif key in self.TAKE_KEYS:
            get_click_sound().play()
            return self.labels[self.picked]
        return None


# =========================================================================
# 3. REUSABLE IN-GAME PAUSE OVERLAY (OVERWATCH STYLE)
# =========================================================================
