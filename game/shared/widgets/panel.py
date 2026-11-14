"""Rounded, cosy UI shapes shared by the dialogue box, prompts and hints.

Everything is drawn as single polygons, so translucent fills never double up
where pieces overlap. The palette is warm paper and timber, matching the
island artwork.
"""

import math
import time

import arcade

from game.shared.text import draw_outlined, label

PAPER = (255, 248, 234)
PAPER_SHADE = (243, 230, 204)
TIMBER = (92, 58, 36)
TIMBER_LIGHT = (198, 142, 84)
INK = (74, 50, 36)
CORAL = (232, 108, 84)
HONEY = (255, 222, 150)
SHADOW = (20, 14, 10, 95)

_keycaps = {}


def rounded_points(left, bottom, right, top, radius, segments=6):
    """Polygon points for a rectangle with rounded corners."""
    radius = max(0.0, min(radius, (right - left) / 2, (top - bottom) / 2))
    corners = ((right - radius, top - radius, 0),
               (left + radius, top - radius, 90),
               (left + radius, bottom + radius, 180),
               (right - radius, bottom + radius, 270))
    points = []
    for cx, cy, start in corners:
        for step in range(segments + 1):
            angle = math.radians(start + 90 * step / segments)
            points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    return points


def draw_rounded(left, bottom, right, top, radius, color):
    arcade.draw_polygon_filled(rounded_points(left, bottom, right, top, radius), color)


def draw_panel(left, bottom, right, top, radius=22, fill=PAPER, border=TIMBER,
               rim=TIMBER_LIGHT, shadow=True, border_width=4, rim_width=4):
    """A soft drop shadow, a timber border, a lighter rim, then paper."""
    if shadow:
        draw_rounded(left - 2, bottom - 9, right + 2, top - 3, radius + 2, SHADOW)
    draw_rounded(left, bottom, right, top, radius, border)
    inset = border_width
    if rim is not None:
        draw_rounded(left + inset, bottom + inset, right - inset, top - inset,
                     radius - inset, rim)
        inset += rim_width
    draw_rounded(left + inset, bottom + inset, right - inset, top - inset,
                 max(4, radius - inset), fill)


def draw_pill(left, bottom, right, top, fill, border=TIMBER, border_width=3):
    """A capsule: rounded ends, an outline."""
    radius = (top - bottom) / 2
    draw_rounded(left, bottom, right, top, radius, border)
    draw_rounded(left + border_width, bottom + border_width, right - border_width,
                 top - border_width, radius - border_width, fill)


def keycap_width(key, size=17):
    return _keycap_text(key, size).content_width + 20


def _keycap_text(key, size):
    text = _keycaps.get((key, size))
    if text is None:
        text = label(key, 0, 0, INK, size, anchor_x="center", anchor_y="center")
        _keycaps[(key, size)] = text
    return text


def draw_keycap(x, y, key, size=17, height=32, alpha=255):
    """A little keyboard key, left edge at x, centred on y. Returns its width."""
    text = _keycap_text(key, size)
    width = max(height, text.content_width + 20)
    bottom, top = y - height / 2, y + height / 2
    draw_rounded(x, bottom - 4, x + width, top, 8, (*TIMBER, alpha))
    draw_rounded(x + 2, bottom - 1, x + width - 2, top - 2, 7, (*PAPER_SHADE, alpha))
    draw_rounded(x + 2, bottom + 3, x + width - 2, top - 2, 7, (*PAPER, alpha))
    text.position = (x + width / 2, y + 1)
    text.color = (*INK, alpha)
    text.draw()
    return width


_button_texts = {}
_ribbon_texts = {}


def draw_button(left, bottom, right, top, text, picked=False, size=26):
    """A capsule button: paper when idle; honey, lifted and glowing when
    picked, with a coral pointer that nudges back and forth."""
    pulse = (math.sin(time.perf_counter() * 5.0) + 1) / 2
    lift = 3 if picked else 0
    radius = (top - bottom) / 2
    draw_rounded(left + 2, bottom - 8, right + 2, top - 6, radius, (20, 14, 10, 110))
    if picked:
        draw_rounded(left - 7, bottom - 7 + lift, right + 7, top + 7 + lift, radius + 7,
                     (255, 214, 120, int(70 + 70 * pulse)))
    draw_pill(left, bottom + lift, right, top + lift, HONEY if picked else PAPER,
              TIMBER, 4)
    draw_rounded(left + 18, top + lift - 14, right - 18, top + lift - 9, 3,
                 (255, 255, 255, 90))
    middle = (bottom + top) / 2 + lift
    if picked:
        nudge = pulse * 5
        x = left + 30 + nudge
        arcade.draw_triangle_filled(x, middle + 11, x, middle - 11, x + 15, middle, CORAL)
    key = (text, size)
    words = _button_texts.get(key)
    if words is None:
        words = label(text, 0, 0, INK, size, anchor_x="center", anchor_y="center")
        _button_texts[key] = words
    words.position = ((left + right) / 2, middle + 1)
    words.draw()


def draw_ribbon(cx, cy, text, size=26, fill=CORAL, ink=PAPER):
    """A banner with folded, notched tails, for headings."""
    measure = _ribbon_texts.get((text, size))
    if measure is None:
        measure = label(text, 0, 0, ink, size)
        _ribbon_texts[(text, size)] = measure
    width = measure.content_width + 80
    height = size * 2.2
    left, right = cx - width / 2, cx + width / 2
    bottom, top = cy - height / 2, cy + height / 2
    dark = tuple(int(c * 0.68) for c in fill[:3])
    for side in (-1, 1):
        inner = cx + side * (width / 2 - 14)
        outer = cx + side * (width / 2 + 40)
        notch = outer - side * 16
        drop = 12
        points = [(inner, bottom - drop), (outer, bottom - drop),
                  (notch, (bottom + top) / 2 - drop), (outer, top - drop),
                  (inner, top - drop)]
        arcade.draw_polygon_filled([(x + 2, y - 5) for x, y in points], (20, 14, 10, 90))
        arcade.draw_polygon_filled(points, TIMBER)
        inset = [(inner, bottom - drop + 3), (outer - side * 4, bottom - drop + 3),
                 (notch - side * 2, (bottom + top) / 2 - drop),
                 (outer - side * 4, top - drop - 3), (inner, top - drop - 3)]
        arcade.draw_polygon_filled(inset, dark)
    draw_rounded(left + 2, bottom - 7, right + 2, top - 5, 12, (20, 14, 10, 100))
    draw_rounded(left, bottom, right, top, 12, TIMBER)
    draw_rounded(left + 4, bottom + 4, right - 4, top - 4, 9, fill)
    draw_rounded(left + 14, top - 14, right - 14, top - 9, 3, (255, 255, 255, 70))
    draw_outlined(text, cx, cy + 1, ink, size, outline=dark, thickness=2, shadow=False)
