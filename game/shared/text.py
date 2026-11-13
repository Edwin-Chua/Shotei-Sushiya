"""The game's font and the text styles every player-facing label shares.

`game_font()` loads Fredoka once (it needs a GL context, so never at import
time) and falls back to Arcade's default face if the file is missing.
`label()` builds an `arcade.Text` in that font; `draw_outlined()` draws text
with a thick rounded outline for titles and banners that sit straight on
the artwork. Developer overlays keep Arcade's default font on purpose.
"""

import math
import os

import arcade

from game.app.constants import GAME_FONT, GAME_FONT_NAME, SCREEN_HEIGHT, SCREEN_WIDTH

FALLBACK = ("calibri", "arial")
INK = (74, 50, 36)
OUTLINE = (58, 36, 24)
CREAM = (255, 248, 230)

_font = None
_outlined = {}


def game_font():
    """The font name to hand Arcade, loading the file on first use."""
    global _font
    if _font is None:
        _font = FALLBACK
        if os.path.isfile(GAME_FONT):
            try:
                arcade.load_font(GAME_FONT)
                _font = GAME_FONT_NAME
            except Exception as error:
                print(f"cannot load {os.path.basename(GAME_FONT)} ({error}); "
                      "using the default font.")
        else:
            print(f"{GAME_FONT} not found; using the default font.")
    return _font


def label(text, x=0, y=0, color=INK, size=22, bold=True, **kwargs):
    """An arcade.Text in the game font. Build once and reuse it: creating
    text objects every frame is the slow path in Arcade."""
    return arcade.Text(text, x, y, color, size, font_name=game_font(),
                       bold=bold, **kwargs)


def _ring(thickness):
    steps = 8 if thickness <= 2 else 16
    return [(math.cos(2 * math.pi * i / steps) * thickness,
             math.sin(2 * math.pi * i / steps) * thickness) for i in range(steps)]


def draw_outlined(text, x, y, color=CREAM, size=32, outline=OUTLINE,
                  thickness=3, anchor_x="center", anchor_y="center",
                  alpha=255, shadow=True):
    """Text with a rounded outline (and a soft drop shadow), readable over
    any artwork. The Text objects are cached per string and style, so this
    is cheap to call every frame."""
    key = (text, size, thickness, anchor_x, anchor_y)
    parts = _outlined.get(key)
    if parts is None:
        offsets = _ring(thickness)
        parts = {
            "shadow": label(text, 0, 0, (0, 0, 0), size, anchor_x=anchor_x,
                            anchor_y=anchor_y),
            "ring": [(dx, dy, label(text, 0, 0, outline, size, anchor_x=anchor_x,
                                    anchor_y=anchor_y)) for dx, dy in offsets],
            "face": label(text, 0, 0, color, size, anchor_x=anchor_x,
                          anchor_y=anchor_y),
        }
        _outlined[key] = parts
    if shadow:
        _place(parts["shadow"], x, y - thickness - 3, (20, 12, 8, int(alpha * 0.45)))
    for dx, dy, piece in parts["ring"]:
        _place(piece, x + dx, y + dy, (*outline[:3], alpha))
    _place(parts["face"], x, y, (*color[:3], alpha))


def _place(text, x, y, color):
    if text.x != x or text.y != y:
        text.position = (x, y)
    if tuple(text.color) != tuple(color):
        text.color = color
    text.draw()


def draw_location_title(text, alpha=255):
    """A location's name, centred at the top of the screen."""
    draw_outlined(text, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 62, CREAM, 40,
                  thickness=4, alpha=alpha)
