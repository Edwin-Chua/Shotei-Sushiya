"""
The small four-point sparkle star, shared between game/shared/widgets/collection.py's
one-shot burst and anywhere else something wants to say "this is worth
noticing" without a particle system or new art.

Pulled out of CollectionPopup rather than left as its own private method,
because the plot's ready-to-harvest tiles (game/locations/farm/scene.py) want the
same star, drawn continuously rather than in a single burst - duplicating
the eight-point polygon and its outline would have meant retuning both by
hand every time one changed.
"""

import arcade

# The outline traced round every sparkle, dark enough to hold its edge
# against grass, sea, or its own fill colour glowing over pale art.
OUTLINE_COLOR = (74, 46, 18)


def draw_sparkle(x, y, size, color, outline=OUTLINE_COLOR):
    """A small four-point sparkle: two crossed diamonds, cheaper than a
    textured sprite and sharp at any size. Outlined as well as filled - a
    flat fill alone starts to wash out against a light backdrop at larger
    sizes, and a traced edge is what keeps the sparkle reading as one shape
    rather than a smear of colour.

    `color` carries its own alpha; the outline is drawn at that same alpha
    so a fading sparkle takes its edge with it rather than leaving a solid
    outline behind after the fill has gone translucent."""
    points = [(x, y + size), (x + size * 0.28, y + size * 0.28),
              (x + size, y), (x + size * 0.28, y - size * 0.28),
              (x, y - size), (x - size * 0.28, y - size * 0.28),
              (x - size, y), (x - size * 0.28, y + size * 0.28)]
    arcade.draw_polygon_filled(points, color)
    alpha = color[3] if len(color) > 3 else 255
    arcade.draw_polygon_outline(points, (*outline, alpha),
                                line_width=max(1, size * 0.12))
