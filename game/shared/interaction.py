"""Hold-to-interact prompt shared by characters, doors and stations."""

import math

import arcade

from game.shared.text import label
from game.shared.widgets import panel


class HoldPrompt:
    """A label that floats over something worth interacting with, and a ring
    that fills while the player holds the key down.

    `update()` returns True on the one frame the hold completes, and only
    once per hold: the key has to be let go and pressed again before it can
    complete a second time. Without that latch a player who kept the key
    down after a conversation would walk straight back into it."""

    HOLD_SECONDS = 0.7
    LABEL = "Hold E to interact"

    # The label: a paper capsule with a timber outline, readable over any
    # part of the scene it floats above.
    TEXT = (74, 50, 36)
    FONT_SIZE = 20
    PLATE_PAD = 22
    PLATE_HEIGHT = 44

    # The key and its progress ring, sitting off the left end of the label.
    RING_RADIUS = 24
    RING_GAP = 10                     # between the ring and the label
    RING_TRACK = (40, 28, 20, 170)    # the groove it fills along
    RING_FILL = (255, 206, 92)
    RING_WIDTH = 6

    FLOAT_HEIGHT = 3.0    # how far the whole thing drifts up and down
    FLOAT_SPEED = 2.0

    def __init__(self, label=LABEL, hold_seconds=HOLD_SECONDS):
        self.label = label
        self.hold_seconds = float(hold_seconds)
        self.in_range = False
        self.progress = 0.0
        self.elapsed = 0.0
        # Whether a hold is currently allowed to complete. Cleared the
        # moment one does, and set again only by letting the key go or by
        # walking away - see the class note.
        self.armed = True

    def reset(self):
        """Back to nothing held and ready to be held again."""
        self.progress = 0.0
        self.armed = True

    @property
    def held(self):
        return self.in_range and self.progress > 0.0

    def update(self, dt, in_range, held_seconds):
        """Two facts a frame: whether the player is close enough, and how
        long they have had the key down (0 if they have not). Returns True on
        the frame the hold completes.

        Walking out of range and letting go are treated the same way - the
        hold is abandoned and the ring empties - because they mean the same
        thing to the player, who in either case has stopped asking."""
        self.elapsed += dt
        self.in_range = bool(in_range)
        if not self.in_range or held_seconds <= 0.0:
            self.reset()
            return False
        self.progress = min(held_seconds / self.hold_seconds, 1.0)
        if self.progress >= 1.0 and self.armed:
            self.armed = False
            return True
        return False

    # -- drawing --------------------------------------------------------------
    def _text(self):
        """The label's Text object, rebuilt only if the label changes."""
        cached = getattr(self, "_label_text", None)
        if cached is None or cached.text != self.label:
            cached = label(self.label, 0, 0, self.TEXT, self.FONT_SIZE,
                           anchor_x="center", anchor_y="center")
            self._label_text = cached
        return cached

    @property
    def _plate_width(self):
        return self._text().content_width + self.PLATE_PAD * 2

    def draw(self, x, y):
        """Centred on (x, y) in canvas coordinates - usually a little above
        whatever it belongs to. Draws nothing when the player is out of
        range, so a scene can call this unconditionally."""
        if not self.in_range:
            return
        drift = math.sin(self.elapsed * self.FLOAT_SPEED) * self.FLOAT_HEIGHT
        middle = y + drift
        width = self._plate_width
        ring_span = self.RING_RADIUS * 2 + self.RING_GAP
        left = x - (width + ring_span) / 2 + ring_span
        right = left + width
        ring_x = left - self.RING_GAP - self.RING_RADIUS

        half = self.PLATE_HEIGHT / 2
        panel.draw_rounded(left - 2, middle - half - 6, right + 2, middle + half - 2,
                           half, (20, 14, 10, 80))
        panel.draw_pill(left, middle - half, right, middle + half, panel.PAPER)
        text = self._text()
        text.position = ((left + right) / 2, middle + 1)
        text.draw()
        self._draw_ring(ring_x, middle)

    def _draw_ring(self, x, y):
        """A keycap inside a groove that fills clockwise from the top as
        the key is held."""
        diameter = self.RING_RADIUS * 2
        arcade.draw_circle_filled(x, y - 3, self.RING_RADIUS + 3, (20, 14, 10, 80))
        arcade.draw_circle_filled(x, y, self.RING_RADIUS + 2, panel.TIMBER)
        arcade.draw_circle_outline(x, y, self.RING_RADIUS - 3, self.RING_TRACK,
                                   self.RING_WIDTH)
        if self.progress > 0.0:
            sweep = 360.0 * min(self.progress, 1.0)
            arcade.draw_arc_outline(x, y, diameter - 6, diameter - 6, self.RING_FILL,
                                    90.0 - sweep, 90.0, self.RING_WIDTH,
                                    num_segments=64)
        cap = panel.keycap_width("E", 17)
        panel.draw_keycap(x - cap / 2, y + 1, "E", 17, 26)
