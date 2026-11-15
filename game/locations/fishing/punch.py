"""
[Member 2] Scene 2 - punching a hooked fish (catching.py): how a hit looks.

A hit is a star-shaped flash on the fish with short lines flying out of it,
and a big X popping in where it landed; a stunned fish has stars circling
over its head. None of it is an image - it is all arcade shapes - and none
of it keeps time: the catching scene ages each Hit and hands the drawing
functions how far through it is (0 to 1), so every timing and size stays one
of its own named constants.
"""

import math
import random

import arcade

# The flash is a deep orange-yellow with a dark edge, not a pale one: the
# fish sits on a sandbar, and pale yellow on sand is all but invisible.
FLASH = (255, 186, 36)         # the burst's star
FLASH_CORE = (255, 252, 226)   # and the paler star inside it
FLASH_EDGE = (150, 66, 18)     # round the outside of it
STREAK = (255, 252, 236)       # the lines flying out
STREAK_EDGE = (70, 40, 24)     # under them, so they read on sand and sea alike
MARK = (255, 255, 255)         # the X's strokes
MARK_EDGE = (36, 24, 30)       # and the dark outline round them
STAR = (255, 216, 64)          # the stunned fish's stars
STAR_EDGE = (122, 72, 22)


class Hit:
    """One punch landing at (x, y): how long ago, which way its flash is
    turned, and the lines it throws out - each an angle and a reach."""

    __slots__ = ("x", "y", "age", "spin", "lines")

    def __init__(self, x, y, lines):
        self.x, self.y = x, y
        self.age = 0.0
        self.spin = random.uniform(0.0, math.tau)
        # Spread evenly round the flash, each nudged off its slot, so they
        # read as a burst rather than a clock face.
        self.lines = [(self.spin + (index + random.uniform(-0.3, 0.3)) * math.tau / lines,
                       random.uniform(0.75, 1.15))
                      for index in range(lines)]


def star_points(x, y, outer, inner, points, turn=0.0):
    """A star's outline round (x, y): `points` tips at radius `outer`, the
    notches between them at `inner`, the first tip `turn` radians round."""
    corners = []
    for index in range(points * 2):
        radius = outer if index % 2 == 0 else inner
        angle = turn + index * math.pi / points
        corners.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius))
    return corners


def _ease_out(t):
    return 1.0 - (1.0 - t) ** 3


def _fading(through, holds=0.0):
    """Full until `holds` of the way through, then down to nothing."""
    if through <= holds:
        return 255
    return int(255 * max(0.0, 1.0 - (through - holds) / (1.0 - holds)))


def draw_burst(hit, through, size):
    """The flash of a hit, `through` (0 to 1) of the way through it: an
    eight-pointed star growing out of the spot and fading as it goes, with
    the hit's short lines flying outward, thinning as they go."""
    if not 0.0 <= through < 1.0:
        return
    grow = _ease_out(through)
    alpha = _fading(through, 0.2)
    outer = size * (0.7 + 0.6 * grow)
    star = star_points(hit.x, hit.y, outer, outer * 0.42, 8, hit.spin)
    arcade.draw_polygon_filled(star, (*FLASH, alpha))
    arcade.draw_polygon_outline(star, (*FLASH_EDGE, alpha), 3)
    arcade.draw_polygon_filled(star_points(hit.x, hit.y, outer * 0.55, outer * 0.24, 8,
                                           hit.spin + math.pi / 8),
                               (*FLASH_CORE, alpha))
    width = 2.5 + 4.5 * (1.0 - through)
    for colour, thick in ((STREAK_EDGE, width + 3.0), (STREAK, width)):
        for angle, reach in hit.lines:
            start = size * reach * (0.75 + 0.8 * grow)
            length = size * reach * 0.5 * (1.0 - 0.6 * through)
            cos, sin = math.cos(angle), math.sin(angle)
            arcade.draw_line(hit.x + cos * start, hit.y + sin * start,
                             hit.x + cos * (start + length), hit.y + sin * (start + length),
                             (*colour, alpha), thick)


def draw_x_mark(hit, through, size):
    """The big X where a hit landed, `through` (0 to 1) of the way through
    it: it pops in, keeps growing a little, and fades out over its second
    half. Two thick crossed strokes, white over a dark outline - the
    outlines both drawn first, so neither cuts across the other's white."""
    if not 0.0 <= through < 1.0:
        return
    pop = _ease_out(min(through / 0.2, 1.0))
    scale = 0.45 + 0.55 * pop + 0.18 * through
    alpha = _fading(through, 0.5)
    reach = size * scale            # from the middle to the end of a stroke
    width = size * 0.3 * scale
    edge = 5.0
    strokes = [(math.cos(angle), math.sin(angle)) for angle in (math.pi / 4, -math.pi / 4)]
    for colour, thick, long in ((MARK_EDGE, width + 2 * edge, reach + edge),
                                (MARK, width, reach)):
        for cos, sin in strokes:
            arcade.draw_line(hit.x - cos * long, hit.y - sin * long,
                             hit.x + cos * long, hit.y + sin * long,
                             (*colour, alpha), thick)


def draw_dizzy_stars(x, y, clock, count, orbit, speed, size):
    """`count` little stars circling (x, y) - over a stunned fish's head -
    on a flat ellipse `orbit` (half its width, half its depth), `speed`
    radians a second. The ones round the back are drawn first, smaller and
    dimmer, so the circle reads as going round rather than up and down."""
    across, deep = orbit
    stars = []
    for index in range(count):
        angle = clock * speed + index * math.tau / count
        near = (1.0 - math.sin(angle)) / 2       # 1 at the front, 0 at the back
        stars.append((near, x + math.cos(angle) * across, y + math.sin(angle) * deep, angle))
    for near, star_x, star_y, angle in sorted(stars):
        radius = size * (0.7 + 0.3 * near)
        alpha = int(165 + 90 * near)
        corners = star_points(star_x, star_y, radius, radius * 0.45, 5,
                              math.pi / 2 + angle * 0.5)
        arcade.draw_polygon_filled(corners, (*STAR, alpha))
        arcade.draw_polygon_outline(corners, (*STAR_EDGE, alpha), 2)
