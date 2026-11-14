"""Shapes the fishing screens draw in code rather than load as art.

The wooden sign that heads both screens ("Day 1 - Fishing", "Day 1 -
Catching"), and the sun and cloud of the painted sky each one falls back on
when its painting is missing. Only the fishing island uses them, so they live
here rather than in game/shared/widgets/menu.py, which keeps the helpers
other locations share."""

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH, WOOD
from game.app.constants import WOOD_DARK_PROTOTYPE as WOOD_DARK


def draw_sun(x=820, y=520, radius=44):
    arcade.draw_circle_filled(x, y, radius, (255, 214, 120))
    arcade.draw_circle_filled(x, y, radius * 0.7, (255, 232, 170))


def draw_cloud(x, y):
    arcade.draw_circle_filled(x, y, 18, (255, 255, 255, 230))
    arcade.draw_circle_filled(x + 20, y + 6, 14, (255, 255, 255, 230))
    arcade.draw_circle_filled(x - 20, y + 4, 12, (255, 255, 255, 230))


def draw_wood_sign(x, y, w=180, h=50):
    arcade.draw_lrbt_rectangle_filled(x - w / 2, x + w / 2, y - h / 2, y + h / 2, WOOD)
    arcade.draw_lrbt_rectangle_outline(x - w / 2, x + w / 2, y - h / 2, y + h / 2, WOOD_DARK, 4)


def draw_scene_title(title):
    """Hanging wooden sign header at the top of the screen."""
    draw_wood_sign(SCREEN_WIDTH / 2, SCREEN_HEIGHT - 40, w=420, h=60)
    arcade.draw_text(title, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 55,
                     (255, 250, 230), font_size=24, anchor_x="center", bold=True)
