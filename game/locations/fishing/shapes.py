"""Shapes the fishing screens draw in code rather than load as art, and the
name across the top of both of them.

The island's name is drawn the way the farm draws its own, by the shared
draw_location_title (game/shared/text.py); only the words are the island's.
The sun and cloud are for the painted sky each screen falls back on when its
painting is missing. Only the fishing island uses them, so they live here
rather than in game/shared/widgets/menu.py, which keeps the helpers other
locations share."""

import arcade

# Across the top of the island and of a fish met face to face - short, so it
# stays clear of the objective card in the island's top-left corner.
ISLAND_TITLE = "Momoshima Island"


def draw_sun(x=820, y=520, radius=44):
    arcade.draw_circle_filled(x, y, radius, (255, 214, 120))
    arcade.draw_circle_filled(x, y, radius * 0.7, (255, 232, 170))


def draw_cloud(x, y):
    arcade.draw_circle_filled(x, y, 18, (255, 255, 255, 230))
    arcade.draw_circle_filled(x + 20, y + 6, 14, (255, 255, 255, 230))
    arcade.draw_circle_filled(x - 20, y + 4, 12, (255, 255, 255, 230))
