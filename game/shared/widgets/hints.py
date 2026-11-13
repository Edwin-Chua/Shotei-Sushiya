"""The in-game control hints: small keyboard keys with a word beside each.

Scenes keep describing their controls as one plain string, the way they
always have ("WASD walk - SPACE hop - Hold E to interact - ESCAPE pause").
`draw_key_hints()` splits that into key/action pairs and draws them as a row
of keycaps along the bottom-left. Developer keys (F1-F10) are left out of
the player's view; they still work. The layout is worked out once per string.
"""

import re

import arcade

from game.shared.text import label
from game.shared.widgets import panel

KEY_NAMES = {"ESCAPE": "Esc", "ESC": "Esc", "SPACE": "Space", "ENTER": "Enter",
             "MOUSE": "Mouse",
             "TAB/I": "Tab / I", "TAB": "Tab", "SHIFT": "Shift"}
DEV_KEY = re.compile(r"^F([1-9]|10)\b")
KEY_TOKEN = re.compile(r"^[A-Z0-9/+]+$")

HEIGHT = 46
KEY_SIZE = 15
TEXT_SIZE = 17
TEXT = (255, 246, 226)
STRIP = (34, 24, 18, 175)

_layouts = {}


def parse_hints(text):
    """[(key, action)] from a scene's footer string; action-only entries
    have key None."""
    hints = []
    for part in (p.strip() for p in text.split(" - ")):
        if not part or DEV_KEY.match(part):
            continue
        held = re.match(r"^Hold (\w+) (.*)$", part)
        if held:
            key, action = held.group(1), "Hold " + held.group(2)
        else:
            words = part.split()
            key = words[0] if KEY_TOKEN.match(words[0]) else None
            action = " ".join(words[1:]) if key else part
        if key:
            key = KEY_NAMES.get(key, key)
        action = action[:1].upper() + action[1:]
        hints.append((key, action))
    return hints


def _layout(text):
    layout = _layouts.get(text)
    if layout is None:
        items, x = [], 18
        for key, action in parse_hints(text):
            key_w = panel.keycap_width(key, KEY_SIZE) if key else 0
            words = label(action, 0, 0, TEXT, TEXT_SIZE, anchor_y="center")
            items.append((x, key, key_w, words))
            x += key_w + (8 if key else 0) + words.content_width + 26
        layout = (items, x - 8)
        _layouts[text] = layout
    return layout


def draw_key_hints(text, y=30):
    """The row of hints, on a soft dark strip at the bottom-left."""
    items, width = _layout(text)
    left = 12
    panel.draw_rounded(left, y - HEIGHT / 2, left + width, y + HEIGHT / 2, 14, STRIP)
    for x, key, key_w, words in items:
        x += left
        if key:
            panel.draw_keycap(x, y + 1, key, KEY_SIZE, 28)
            x += key_w + 8
        words.position = (x, y)
        words.draw()
