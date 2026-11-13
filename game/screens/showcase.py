"""Wood, parchment and brass drawing primitives (originally for the About
screen; the kitchen panels use ShowcaseArt.frame).

Reuse small texture regions from the Settings board; do not bake interface
text into assets. All positions use the project's virtual canvas.
"""
import arcade

from game.app.constants import GENERATED_DIR, INK_WARM, CREAM
from game.screens.settings_art import ensure_settings_slices
from pathlib import Path

# Local alias for backwards compatibility
INK = INK_WARM


def rect(box, color):
    left, bottom, right, top = box
    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, color)


class ShowcaseArt:
    def __init__(self):
        ensure_settings_slices()
        board = arcade.load_texture(Path(GENERATED_DIR) / 'ui/settings_board.png')
        self.paper = board.crop(110, 290, 900, 370)
        self.wood = board.crop(125, 215, 190, 30)

    @staticmethod
    def texture(texture, box, alpha=255):
        left, bottom, right, top = box
        arcade.draw_texture_rect(texture, arcade.LRBT(left, right, bottom, top),
                                 alpha=alpha, pixelated=True)

    def frame(self, box, paper=True, border=19):
        left, bottom, right, top = box
        rect((left + 8, bottom - 10, right + 8, top - 10), (27, 19, 17, 150))
        rect(box, (54, 31, 24))
        inner = (left + border, bottom + border, right - border, top - border)
        if paper:
            self.texture(self.paper, inner)
        else:
            rect(inner, (64, 42, 32))
        self.texture(self.wood, (left + 4, bottom + 4, right - 4, bottom + border))
        self.texture(self.wood, (left + 4, top - border, right - 4, top - 4))
        for x in (left + 4, right - border):
            self.texture(self.wood, (x, bottom + border, x + border - 4, top - border))
        arcade.draw_lrbt_rectangle_outline(left + border, right - border,
                                           bottom + border, top - border,
                                           (176, 124, 70), 2)
        for x in (left + 7, right - 24):
            for y in (bottom + 7, top - 24):
                rect((x, y, x + 17, y + 17), (174, 127, 62))
                arcade.draw_circle_filled(x + 8, y + 8, 3, (70, 44, 29))

    def button(self, box, active=False):
        left, bottom, right, top = box
        rect((left + 3, bottom - 4, right + 3, top - 4), (65, 39, 24, 120))
        rect(box, (100, 61, 34))
        rect((left + 3, bottom + 3, right - 3, top - 3),
             (221, 163, 77) if active else (238, 211, 159))
        arcade.draw_line(left + 4, top - 5, right - 4, top - 5, CREAM, 2)

    @staticmethod
    def card_points(left, bottom, right, top, inset=0):
        return [(left + 48 + inset, bottom + inset),
                (right + 48 - inset, bottom + inset),
                (right - 25 - inset, top - inset),
                (left - 25 + inset, top - inset)]

    def banner(self, box, color, active=False):
        left, bottom, right, top = box
        points = self.card_points(left, bottom, right, top)
        arcade.draw_polygon_filled([(x + 10, y - 12) for x, y in points], (48, 31, 23, 100))
        arcade.draw_polygon_filled(points, (73, 46, 31))
        arcade.draw_polygon_filled(self.card_points(left, bottom, right, top, 5), color)
        # Translucent diagonal light bands stay inside the inset banner.
        for row in range(7):
            y = bottom + 100 + row * 52
            shift = 48 - 73 * ((y - bottom) / (top - bottom))
            arcade.draw_line(left + shift + 17, y, right + shift - 17, y + 16,
                             (255, 244, 200, 22), 13)
        arcade.draw_polygon_outline(self.card_points(left, bottom, right, top, 10),
                                    CREAM if active else (231, 202, 143, 140), 2)
