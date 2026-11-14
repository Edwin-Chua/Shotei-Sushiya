"""Front-screen island painting background."""

import arcade
from game.app.constants import SCREEN_WIDTH, SCREEN_HEIGHT
from game.locations.fishing.backdrop import get_island_backdrop


def draw_menu_backdrop(elapsed=0.0, dim=140):
    """Dimmed island painting backdrop for front-of-game screens."""
    get_island_backdrop().draw(elapsed)
    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                      (10, 18, 26, dim))
