"""
Parchment document popups: the family letter, the archipelago map and the
ingredient checklist.

One class, three kinds. Each unfolds from a thin strip into a full sheet
(S1-V04), then holds until the player acknowledges it. Dismissal is held
back for MIN_READ seconds after the unfold finishes, so a player hammering E
through the dialogue that preceded it cannot skip a document unread (S1-F10,
S1-F19).

The popup owns only its own drawing and timing. The scene decides when to
open one, which shared GameState flag a receipt sets, and what a dismissal
means - which is what lets the same class serve both the first reveal and
the later re-opening of the map and checklist (S1-F23) from M and Tab/I.

The checklist reads its counts from GameState.inventory and never writes to
it. It shows what has been collected, not invented targets: required
quantities are still an open decision in docs/Scene1_Req.md.

All drawing is in the 1920x1080 canvas, y counted UP.
"""

import math
import textwrap

import arcade

from core.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    WOOD,
    WOOD_DARK_PROTOTYPE as WOOD_DARK,
    PARCHMENT_BG,
    INK_WARM,
    BRASS,
)

LETTER = "letter"
MAP = "map"
MENU = "menu"
KINDS = (LETTER, MAP, MENU)

# The family letter, exactly as supplied in docs/Scene1_Req.md.
LETTER_TEXT = ("Dear Shotei, we're coming to visit you soon! Make sure you "
               "prepare plenty of delicious food for us!")


class DocumentPopup:
    """A parchment sheet that unfolds, holds, and waits to be dismissed."""

    OPEN_SECONDS = 0.6
    MIN_READ = 1.2          # seconds after the unfold before it can be closed

    SIZES = {               # (width, height) of the full sheet
        LETTER: (900, 640),
        MAP: (1240, 740),
        MENU: (820, 800),
    }
    TITLES = {
        LETTER: "A Letter From Home",
        MAP: "Archipelago Map",
        MENU: "Ingredient Checklist",
    }

    SEA = (86, 170, 190)
    SEA_DARK = (62, 140, 164)
    SAND = (232, 208, 150)
    GRASS = (120, 168, 84)

    def __init__(self, kind, state):
        if kind not in KINDS:
            raise ValueError(f"unknown document kind: {kind!r}")
        self.kind = kind
        self.state = state
        self.age = 0.0
        self.centre = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 20)

    # -- timing ---------------------------------------------------------------
    def update(self, dt):
        self.age += dt

    @property
    def unfolded(self):
        return self.age >= self.OPEN_SECONDS

    @property
    def can_dismiss(self):
        return self.age >= self.OPEN_SECONDS + self.MIN_READ

    @property
    def _open(self):
        """Eased 0..1 unfold progress (ease-out-back for a little settle)."""
        t = min(self.age / self.OPEN_SECONDS, 1.0)
        c1 = 1.70158
        c3 = c1 + 1.0
        return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2

    # -- drawing --------------------------------------------------------------
    def draw(self):
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                          (10, 18, 26, int(150 * min(1.0, self._open))))
        width, height = self.SIZES[self.kind]
        grow = max(0.0, self._open)
        scale_x = 0.30 + 0.70 * min(grow, 1.04)
        scale_y = 0.05 + 0.95 * min(grow, 1.04)
        half_w, half_h = width * scale_x / 2, height * scale_y / 2
        cx, cy = self.centre
        left, right = cx - half_w, cx + half_w
        bottom, top = cy - half_h, cy + half_h

        arcade.draw_lrbt_rectangle_filled(left + 10, right + 10, bottom - 12,
                                          top - 12, (10, 16, 24, 150))
        arcade.draw_lrbt_rectangle_filled(left - 12, right + 12, bottom - 12,
                                          top + 12, WOOD)
        arcade.draw_lrbt_rectangle_outline(left - 12, right + 12, bottom - 12,
                                           top + 12, WOOD_DARK, 4)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, PARCHMENT_BG)
        # Fold creases, fading as the sheet opens flat.
        crease = int(70 * (1.0 - min(self.age / self.OPEN_SECONDS, 1.0)))
        if crease > 0:
            for fraction in (0.33, 0.66):
                y = bottom + (top - bottom) * fraction
                arcade.draw_line(left, y, right, y, (150, 125, 90, crease), 2)
        arcade.draw_lrbt_rectangle_outline(left + 10, right - 10, bottom + 10,
                                           top - 10, (180, 150, 120, 150), 2)

        if not self.unfolded:
            return
        alpha = int(255 * min(1.0, (self.age - self.OPEN_SECONDS) / 0.25 + 0.0))
        self._draw_title(cx, top, alpha)
        if self.kind == LETTER:
            self._draw_letter(cx, cy, alpha)
        elif self.kind == MAP:
            self._draw_map(cx, cy, width, height, alpha)
        else:
            self._draw_menu(cx, cy, width, height, alpha)
        self._draw_hint(cx, bottom, alpha)

    @staticmethod
    def _ink(alpha, colour=INK_WARM):
        return (colour[0], colour[1], colour[2], alpha)

    def _draw_title(self, cx, top, alpha):
        arcade.draw_text(self.TITLES[self.kind], cx, top - 62, self._ink(alpha),
                         font_size=30, anchor_x="center", bold=True)
        arcade.draw_line(cx - 220, top - 78, cx + 220, top - 78,
                         (190, 165, 135, alpha), 2)
        arcade.draw_circle_filled(cx, top - 78, 5, (160, 125, 90, alpha))

    def _draw_hint(self, cx, bottom, alpha):
        if not self.can_dismiss:
            return
        if self.age % 1.0 > 0.65:
            return
        arcade.draw_text("E / Enter / Click to close", cx, bottom + 26,
                         self._ink(alpha, (120, 95, 75)), font_size=16,
                         anchor_x="center", bold=True)

    # -- the letter -----------------------------------------------------------
    def _draw_letter(self, cx, cy, alpha):
        lines = textwrap.wrap(LETTER_TEXT, 36)
        y = cy + 110
        for line in lines:
            arcade.draw_text(line, cx, y, self._ink(alpha), font_size=27,
                             anchor_x="center")
            y -= 46
        arcade.draw_text("- Mama & Papa", cx + 230, cy - 150,
                         self._ink(alpha, (120, 60, 50)), font_size=24,
                         anchor_x="center", italic=True)
        # A small red seal.
        arcade.draw_circle_filled(cx - 250, cy - 150, 26, (170, 50, 46, alpha))
        arcade.draw_circle_outline(cx - 250, cy - 150, 26, (110, 30, 28, alpha), 3)

    # -- the map --------------------------------------------------------------
    def _draw_island(self, x, y, w, h, label, alpha, note=None, highlight=False,
                     pulse=0.0):
        arcade.draw_ellipse_filled(x, y, w + 26, h + 20,
                                   (255, 255, 255, int(alpha * 0.45)))
        arcade.draw_ellipse_filled(x, y, w, h, (*self.SAND, alpha))
        arcade.draw_ellipse_filled(x, y + 4, w * 0.78, h * 0.72,
                                   (*self.GRASS, alpha))
        if highlight:
            arcade.draw_ellipse_outline(x, y, w + 40 + pulse, h + 32 + pulse * 0.6,
                                        (247, 214, 138, alpha), 5)
        arcade.draw_text(label, x, y - h / 2 - 34, self._ink(alpha), font_size=20,
                         anchor_x="center", bold=True)
        if note:
            arcade.draw_text(note, x, y - h / 2 - 60,
                             self._ink(alpha, (150, 60, 50)), font_size=15,
                             anchor_x="center", bold=True)

    def _draw_map(self, cx, cy, width, height, alpha):
        inner_w, inner_h = width - 120, height - 190
        left, bottom = cx - inner_w / 2, cy - inner_h / 2 - 20
        arcade.draw_lrbt_rectangle_filled(left, left + inner_w, bottom,
                                          bottom + inner_h, (*self.SEA, alpha))
        arcade.draw_lrbt_rectangle_outline(left, left + inner_w, bottom,
                                           bottom + inner_h, (90, 60, 40, alpha), 5)
        # Faint wave marks.
        for i in range(14):
            wx = left + 60 + (i * 83) % (inner_w - 120)
            wy = bottom + 40 + (i * 57) % (inner_h - 80)
            arcade.draw_line(wx, wy, wx + 30, wy, (*self.SEA_DARK, alpha), 3)

        home = (cx - 20, bottom + inner_h * 0.26)
        fishing = (cx - inner_w * 0.28, bottom + inner_h * 0.70)
        farming = (cx + inner_w * 0.28, bottom + inner_h * 0.66)

        # The route home -> Momoshima, dotted.
        steps = 14
        for i in range(1, steps):
            f = i / steps
            px = home[0] + (fishing[0] - home[0]) * f
            py = home[1] + (fishing[1] - home[1]) * f + math.sin(f * math.pi) * 36
            arcade.draw_circle_filled(px, py, 5, (150, 60, 50, alpha))

        pulse = math.sin(self.age * 4.0) * 6.0
        self._draw_island(*home, 230, 110, "Shotei Sushiya (Home)", alpha)
        self._draw_island(*fishing, 250, 130, "Momoshima Fishing Island", alpha,
                          note="NEXT DESTINATION", highlight=True, pulse=pulse)
        self._draw_island(*farming, 250, 130, "Farming Island", alpha,
                          note="Later")
        # "You are here" pin over the home island.
        arcade.draw_triangle_filled(home[0] - 12, home[1] + 70, home[0] + 12,
                                    home[1] + 70, home[0], home[1] + 44,
                                    (190, 50, 46, alpha))
        arcade.draw_circle_filled(home[0], home[1] + 78, 12, (190, 50, 46, alpha))
        arcade.draw_text("You are here", home[0], home[1] + 100,
                         self._ink(alpha, (150, 60, 50)), font_size=15,
                         anchor_x="center", bold=True)

    # -- the checklist --------------------------------------------------------
    def _sections(self):
        inv = self.state.inventory
        return (
            ("Fishing Island", (
                ("Sushi fish", inv.sushi_fish),
                ("Mythical Fish (Captain's trade)", inv.mythical_fish),
            )),
            ("Farming Island", (
                ("Rice (processed)", inv.processed_rice),
                ("Vegetables", inv.vegetables),
                ("Eggs", inv.eggs),
                ("Beef", inv.beef),
            )),
            ("Kitchen", (
                ("Nigiri Sushi", inv.dish_nigiri_sushi),
                ("Gyudon", inv.dish_gyudon),
                ("Golden Fried Rice", inv.dish_fried_rice),
            )),
        )

    def _draw_menu(self, cx, cy, width, height, alpha):
        left = cx - width / 2 + 80
        right = cx + width / 2 - 80
        y = cy + height / 2 - 150
        for heading, rows in self._sections():
            arcade.draw_text(heading, left, y, self._ink(alpha, (150, 60, 50)),
                             font_size=22, bold=True)
            y -= 14
            arcade.draw_line(left, y, right, y, (190, 165, 135, alpha), 2)
            y -= 40
            for label, count in rows:
                box = 15
                arcade.draw_lrbt_rectangle_outline(left + 10, left + 10 + box * 2,
                                                   y - 2, y - 2 + box * 2,
                                                   self._ink(alpha), 3)
                if count:
                    arcade.draw_line(left + 15, y + 12, left + 22, y + 4,
                                     (60, 130, 70, alpha), 5)
                    arcade.draw_line(left + 22, y + 4, left + 36, y + 24,
                                     (60, 130, 70, alpha), 5)
                arcade.draw_text(label, left + 60, y, self._ink(alpha),
                                 font_size=22)
                arcade.draw_text(f"x {count}", right, y, self._ink(alpha),
                                 font_size=22, anchor_x="right", bold=True)
                y -= 46
            y -= 22
