"""Hold-to-interact prompt shared by characters, doors and stations."""

import math
import arcade


class HoldPrompt:
    """A label that floats over something worth interacting with, and a ring
    that fills while the player holds the key down.

    `update()` returns True on the one frame the hold completes, and only
    once per hold: the key has to be let go and pressed again before it can
    complete a second time. Without that latch a player who kept the key
    down after a conversation would walk straight back into it."""

    HOLD_SECONDS = 0.7
    LABEL = "Hold E to interact"

    # The label plate. Dark and mostly opaque rather than the wood-and-paper
    # of the menus: this one floats in the middle of the scene over whatever
    # happens to be behind it, and it has to stay readable there.
    PLATE = (18, 26, 34, 215)
    PLATE_EDGE = (150, 170, 186)
    TEXT = (240, 236, 224)
    FONT_SIZE = 18
    PLATE_PAD = 20
    PLATE_HEIGHT = 40

    # The ring, sitting off the left end of the plate.
    RING_RADIUS = 17
    RING_GAP = 16                    # between the ring and the plate
    RING_TRACK = (92, 108, 122, 200)  # the groove it fills along
    RING_FILL = (247, 214, 138)       # the same warm highlight the menus use
    RING_WIDTH = 5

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
    @property
    def _plate_width(self):
        """Wide enough for the label. Measured off the character count
        rather than by asking the font, which would mean building a text
        object every frame for a string that never changes."""
        return len(self.label) * (self.FONT_SIZE * 0.56) + self.PLATE_PAD * 2

    def draw(self, x, y):
        """Centred on (x, y) in canvas coordinates - usually a little above
        whatever it belongs to. Draws nothing when the player is out of
        range, so a scene can call this unconditionally."""
        if not self.in_range:
            return
        drift = math.sin(self.elapsed * self.FLOAT_SPEED) * self.FLOAT_HEIGHT
        middle = y + drift
        width = self._plate_width
        # The ring hangs off the left end, so the plate is pushed right by
        # half of what the ring and its gap take up - that keeps the whole
        # group centred on x rather than the plate alone.
        ring_span = self.RING_RADIUS * 2 + self.RING_GAP
        left = x - width / 2 + ring_span / 2
        right = left + width
        ring_x = left - self.RING_GAP - self.RING_RADIUS

        arcade.draw_lrbt_rectangle_filled(left, right,
                                          middle - self.PLATE_HEIGHT / 2,
                                          middle + self.PLATE_HEIGHT / 2,
                                          self.PLATE)
        arcade.draw_lrbt_rectangle_outline(left, right,
                                           middle - self.PLATE_HEIGHT / 2,
                                           middle + self.PLATE_HEIGHT / 2,
                                           self.PLATE_EDGE, 2)
        arcade.draw_text(self.label, (left + right) / 2, middle, self.TEXT,
                          font_size=self.FONT_SIZE, anchor_x="center",
                          anchor_y="center", bold=True)
        self._draw_ring(ring_x, middle)

    def _draw_ring(self, x, y):
        """An empty groove, and the sweep of it that has been earned so far.

        It fills clockwise from the top, which is the direction every dial
        the player has ever seen fills in. Arcade measures angles the other
        way round and from due east, hence the arithmetic: the arc is drawn
        from (90 - the sweep) up to 90, so its finished end stays pinned at
        the top and the open end travels."""
        diameter = self.RING_RADIUS * 2
        arcade.draw_circle_filled(x, y, self.RING_RADIUS, self.PLATE)
        arcade.draw_circle_outline(x, y, self.RING_RADIUS, self.RING_TRACK,
                                   self.RING_WIDTH)
        if self.progress <= 0.0:
            # Nothing earned yet, so the groove is all there is to show -
            # plus the key itself, which is what the player is looking for.
            arcade.draw_text("E", x, y, self.TEXT, font_size=17,
                              anchor_x="center", anchor_y="center", bold=True)
            return
        sweep = 360.0 * min(self.progress, 1.0)
        arcade.draw_arc_outline(x, y, diameter, diameter, self.RING_FILL,
                                90.0 - sweep, 90.0, self.RING_WIDTH,
                                num_segments=64)
        arcade.draw_text("E", x, y, self.TEXT, font_size=17,
                          anchor_x="center", anchor_y="center", bold=True)
