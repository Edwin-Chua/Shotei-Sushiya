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

from game.app.constants import (
    ARCHIPELAGO_MAP,
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    WOOD,
    WOOD_DARK_PROTOTYPE as WOOD_DARK,
    PARCHMENT_BG,
    INK_WARM,
)
from game.shared.journal.letter_art import letter_paper
from game.shared.text import game_font
from game.shared.widgets import panel

def _draw_text(*args, **kwargs):
    """arcade.draw_text in the game font, bold unless told otherwise."""
    kwargs.setdefault("font_name", game_font())
    kwargs.setdefault("bold", True)
    arcade.draw_text(*args, **kwargs)


LETTER = "letter"
MAP = "map"
MENU = "menu"
KINDS = (LETTER, MAP, MENU)

# The map artwork (ARCHIPELAGO_MAP, 1120x550) fills the map's sea area exactly,
# at 1:1 on the canvas. Where each island sits in that image, as fractions of
# its size (y up): (centre x, centre y, box width, box height, label plaque y).
# The popup places labels, the pin and the route from these numbers, so they
# must match the artwork if the image is replaced.
MAP_ISLANDS = {
    "home": (0.53, 0.29, 0.33, 0.37, 0.06),
    "fishing": (0.19, 0.72, 0.33, 0.37, 0.48),
    "farming": (0.81, 0.67, 0.33, 0.37, 0.43),
}
# Dotted route home -> Momoshima, over open water (same fractions, y up).
MAP_ROUTE = ((0.42, 0.47), (0.39, 0.505), (0.36, 0.53), (0.33, 0.55))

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
        if self.kind == LETTER:
            arcade.draw_texture_rect(letter_paper(width, height),
                                     arcade.LRBT(left, right, bottom, top),
                                     pixelated=True)
        else:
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
        if self.kind != LETTER:
            arcade.draw_lrbt_rectangle_outline(left + 10, right - 10, bottom + 10,
                                               top - 10, (180, 150, 120, 150), 2)

        if not self.unfolded:
            return
        alpha = int(255 * min(1.0, (self.age - self.OPEN_SECONDS) / 0.25 + 0.0))
        if self.kind == LETTER:
            self._draw_letter(left, right, bottom, top, alpha)
            return
        self._draw_title(cx, top, alpha)
        if self.kind == MAP:
            self._draw_map(cx, cy, width, height, alpha)
        else:
            self._draw_menu(cx, cy, width, height, alpha)
        self._draw_hint(cx, bottom, alpha)

    @staticmethod
    def _ink(alpha, colour=INK_WARM):
        return (colour[0], colour[1], colour[2], alpha)

    def _draw_title(self, cx, top, alpha):
        _draw_text(self.TITLES[self.kind], cx, top - 62, self._ink(alpha),
                         font_size=30, anchor_x="center", bold=True)
        arcade.draw_line(cx - 220, top - 78, cx + 220, top - 78,
                         (190, 165, 135, alpha), 2)
        arcade.draw_circle_filled(cx, top - 78, 5, (160, 125, 90, alpha))

    def _draw_hint(self, cx, bottom, alpha, font=None):
        if not self.can_dismiss:
            return
        if self.age % 1.0 > 0.65:
            return
        _draw_text("E / Enter / Click to close", cx, bottom + 26,
                         self._ink(alpha, (120, 95, 75)), font_size=16,
                         anchor_x="center", bold=True,
                         font_name=font or game_font())

    # -- the letter -----------------------------------------------------------
    LETTER_INK = (58, 36, 26)
    LETTER_ACCENT = (150, 52, 44)

    def _draw_letter(self, left, right, bottom, top, alpha):
        """Pixel-art paper (letter_art.py) with the message set in the game's
        pixel font: title, greeting, body, and a signed closing."""
        font = game_font()
        cx = (left + right) / 2
        ink = self._ink(alpha, self.LETTER_INK)
        accent = self._ink(alpha, self.LETTER_ACCENT)

        _draw_text(self.TITLES[LETTER], cx, top - 82, accent, font_size=32,
                         anchor_x="center", font_name=font)
        rule_y = top - 104
        for side in (-1, 1):
            arcade.draw_line(cx + side * 26, rule_y, cx + side * 190, rule_y,
                             self._ink(alpha, (196, 158, 110)), 3)
            arcade.draw_circle_filled(cx + side * 204, rule_y, 4,
                                      self._ink(alpha, (214, 120, 146)))
        arcade.draw_polygon_filled([(cx, rule_y + 10), (cx + 10, rule_y),
                                    (cx, rule_y - 10), (cx - 10, rule_y)], accent)

        greeting, _, body = LETTER_TEXT.partition(", ")
        body = body[:1].upper() + body[1:]
        _draw_text(greeting + ",", left + 110, top - 184, ink, font_size=32,
                         font_name=font)
        y = top - 254
        for line in textwrap.wrap(body, 32):
            _draw_text(line, left + 150, y, ink, font_size=30, font_name=font)
            y -= 60

        _draw_text("With love,", right - 130, bottom + 158,
                         self._ink(alpha, (120, 82, 60)), font_size=24,
                         anchor_x="right", font_name=font)
        _draw_text("Mama & Papa", right - 130, bottom + 104, accent,
                         font_size=34, anchor_x="right", font_name=font)
        self._draw_pixel_heart(right - 104, bottom + 122, accent)
        self._draw_hint(cx, bottom, alpha, font)

    @staticmethod
    def _draw_pixel_heart(x, y, colour, cell=4):
        """A 7x6 pixel heart, left edge at x, vertically centred on y."""
        rows = (".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X...")
        for r, row in enumerate(rows):
            for c, mark in enumerate(row):
                if mark == "X":
                    px, py = x + c * cell, y + (2.5 - r) * cell
                    arcade.draw_lrbt_rectangle_filled(px, px + cell, py, py + cell, colour)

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
        _draw_text(label, x, y - h / 2 - 34, self._ink(alpha), font_size=20,
                         anchor_x="center", bold=True)
        if note:
            _draw_text(note, x, y - h / 2 - 60,
                             self._ink(alpha, (150, 60, 50)), font_size=15,
                             anchor_x="center", bold=True)

    _map_art = None         # cached texture; False once a load has failed

    @classmethod
    def _map_texture(cls):
        """The painted map, loaded on first use. None if the file is missing,
        in which case the procedural map below is drawn instead."""
        if cls._map_art is None:
            try:
                cls._map_art = arcade.load_texture(ARCHIPELAGO_MAP)
            except (FileNotFoundError, OSError) as error:
                print(f"Archipelago map art unavailable ({error}); drawing the plain map.")
                cls._map_art = False
        return cls._map_art or None

    def _draw_map(self, cx, cy, width, height, alpha):
        inner_w, inner_h = width - 120, height - 190
        left, bottom = cx - inner_w / 2, cy - inner_h / 2 - 20
        texture = self._map_texture()
        if texture is not None:
            self._draw_map_art(texture, left, bottom, inner_w, inner_h, alpha)
            return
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
        _draw_text("You are here", home[0], home[1] + 100,
                         self._ink(alpha, (150, 60, 50)), font_size=15,
                         anchor_x="center", bold=True)

    MAP_LABELS = {          # island -> (name, note or None, highlighted)
        "home": ("Shotei Sushiya (Home)", None, False),
        "fishing": ("Momoshima Fishing Island", "NEXT DESTINATION", True),
        "farming": ("Farming Island", "Later", False),
    }

    def _draw_map_art(self, texture, left, bottom, inner_w, inner_h, alpha):
        """The painted archipelago, with the route, pin and labels drawn over
        it from MAP_ISLANDS so they always line up with the artwork."""
        arcade.draw_texture_rect(texture, arcade.LBWH(left, bottom, inner_w, inner_h),
                                 alpha=alpha)
        arcade.draw_lrbt_rectangle_outline(left, left + inner_w, bottom,
                                           bottom + inner_h, (90, 60, 40, alpha), 5)

        def place(name):
            fx, fy, fw, fh, label_y = MAP_ISLANDS[name]
            return (left + fx * inner_w, bottom + fy * inner_h,
                    fw * inner_w, fh * inner_h, bottom + label_y * inner_h)

        home = place("home")
        for fx, fy in MAP_ROUTE:
            px, py = left + fx * inner_w, bottom + fy * inner_h
            arcade.draw_circle_filled(px, py, 6, (250, 236, 200, alpha))
            arcade.draw_circle_filled(px, py, 4, (170, 50, 46, alpha))

        glow = 0.5 + 0.5 * math.sin(self.age * 4.0)
        for name, (label, note, highlight) in self.MAP_LABELS.items():
            x, y, w, h, label_y = place(name)
            self._draw_plaque(x, label_y, label, note, alpha,
                              glow=glow if highlight else None)

        # "You are here" pin over the restaurant.
        px, py = home[0] + 10, home[1] + home[3] * 0.18
        arcade.draw_triangle_filled(px - 12, py + 26, px + 12, py + 26, px, py,
                                    (190, 50, 46, alpha))
        arcade.draw_circle_filled(px, py + 34, 12, (190, 50, 46, alpha))
        arcade.draw_circle_filled(px, py + 34, 5, (250, 236, 200, alpha))
        self._draw_plaque(px, py + 70, "You are here", None, alpha, small=True)

    def _draw_plaque(self, x, y, label, note, alpha, small=False, glow=None):
        """A parchment label, readable over painted art. `glow` (0..1) adds a
        pulsing gold frame to mark the next destination."""
        size = 15 if small else 18
        text = arcade.Text(label, x, y, self._ink(alpha), font_size=size,
                           anchor_x="center", anchor_y="center", bold=True,
                           font_name=game_font())
        half_w = text.content_width / 2 + 14
        lines = 2 if note else 1
        half_h = (size + 10) * lines / 2 + 2
        top = y + (size + 10) / 2 + 2
        if glow is not None:
            grow = 4 + 4 * glow
            arcade.draw_lrbt_rectangle_outline(
                x - half_w - grow, x + half_w + grow, top - half_h * 2 - grow,
                top + grow, (247, 214, 138, int(alpha * (0.55 + 0.45 * glow))), 4)
        arcade.draw_lrbt_rectangle_filled(x - half_w, x + half_w, top - half_h * 2, top,
                                          (*PARCHMENT_BG[:3], int(alpha * 0.92)))
        arcade.draw_lrbt_rectangle_outline(x - half_w, x + half_w, top - half_h * 2, top,
                                           (120, 85, 55, alpha), 2)
        text.draw()
        if note:
            _draw_text(note, x, y - size - 8, self._ink(alpha, (150, 60, 50)),
                             font_size=13, anchor_x="center", anchor_y="center", bold=True)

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
            _draw_text(heading, left, y, self._ink(alpha, (150, 60, 50)),
                             font_size=22, bold=True)
            y -= 14
            arcade.draw_line(left, y, right, y, (190, 165, 135, alpha), 2)
            y -= 40
            for label, count in rows:
                done = count > 0
                panel.draw_rounded(left + 8, y - 4, left + 40, y + 28, 8,
                                   (*panel.TIMBER, alpha))
                panel.draw_rounded(left + 11, y - 1, left + 37, y + 25, 6,
                                   (*((214, 240, 196) if done else panel.PAPER), alpha))
                if done:
                    arcade.draw_line(left + 15, y + 12, left + 22, y + 4,
                                     (58, 140, 70, alpha), 5)
                    arcade.draw_line(left + 22, y + 4, left + 35, y + 22,
                                     (58, 140, 70, alpha), 5)
                _draw_text(label, left + 60, y + 1, self._ink(alpha), font_size=22)
                pill = (214, 240, 196) if done else (240, 228, 204)
                panel.draw_rounded(right - 62, y - 6, right, y + 28, 17, (*pill, alpha))
                _draw_text(f"\u00d7 {count}", right - 31, y + 11, self._ink(alpha),
                           font_size=19, anchor_x="center", anchor_y="center")
                y -= 46
            y -= 22
