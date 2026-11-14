"""Iris transition: black everywhere except a circle around a point.

A closing iris shrinks the circle onto the player as they leave; an opening
iris grows it from the player out to the whole screen as they arrive.

Drawn from plain fills: four rectangles cover everything outside the
circle's bounding square, and triangle fans fill the square's four corners
outside the circle.
"""

import math

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH

SEGMENTS = 24            # triangles per quarter circle
_PAD = 4000              # rectangles reach well past the canvas edge


def full_radius(x, y):
    """The radius that uncovers the whole canvas from (x, y)."""
    return max(math.hypot(x - cx, y - cy)
               for cx in (0, SCREEN_WIDTH) for cy in (0, SCREEN_HEIGHT)) + 10


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def draw_iris(x, y, radius, alpha=255):
    """Black outside a circle of `radius` around (x, y). Radius 0 is all black."""
    colour = (0, 0, 0, alpha)
    if radius < 1:
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, colour)
        return
    r = radius
    # Outside the bounding square.
    arcade.draw_lrbt_rectangle_filled(x - r - _PAD, x - r, y - r - _PAD, y + r + _PAD, colour)
    arcade.draw_lrbt_rectangle_filled(x + r, x + r + _PAD, y - r - _PAD, y + r + _PAD, colour)
    arcade.draw_lrbt_rectangle_filled(x - r, x + r, y + r, y + r + _PAD, colour)
    arcade.draw_lrbt_rectangle_filled(x - r, x + r, y - r - _PAD, y - r, colour)
    # The square's corners outside the circle: a fan from each corner.
    for qx, qy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        corner = (x + qx * r, y + qy * r)
        points = [(x + r * math.cos(math.radians(start + 90 * i / SEGMENTS)),
                   y + r * math.sin(math.radians(start + 90 * i / SEGMENTS)))
                  for i in range(SEGMENTS + 1)]
        for a, b in zip(points, points[1:]):
            arcade.draw_triangle_filled(*corner, *a, *b, colour)
