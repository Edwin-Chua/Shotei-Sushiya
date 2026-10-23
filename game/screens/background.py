"""Front-screen island painting and fallback background."""

import arcade
from game.app.constants import SCREEN_WIDTH, SCREEN_HEIGHT
from game.locations.fishing.backdrop import get_island_backdrop
from game.shared.widgets.menu import draw_gradient_sky, draw_sun, draw_cloud, draw_dithered_ground


def draw_menu_backdrop(elapsed=0.0, dim=140):
    """Dimmed island painting backdrop for front-of-game screens."""
    island = get_island_backdrop()
    if island:
        island.draw(elapsed)
    else:
        draw_gradient_sky()
        draw_sun()
        draw_cloud(220, 540)
        draw_dithered_ground()
    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                      (10, 18, 26, dim))
