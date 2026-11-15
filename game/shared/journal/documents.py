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

    def __init__(self, kind, state, on_travel=None):
        """`on_travel(island_key)`: for the map only - turns it into a travel
        map where the player picks an island to sail to (opened at a dock)."""
        if kind not in KINDS:
            raise ValueError(f"unknown document kind: {kind!r}")
        self.kind = kind
        self.state = state
        self.age = 0.0
        self.centre = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 20)
        self.on_travel = on_travel if kind == MAP else None
        self.hovered = None          # island key under the mouse / keyboard
        self.notice = ""             # a short message, e.g. "not open yet"
        self.notice_until = 0.0
        if self.travel:              # start on the first island you can sail to
            from game.app.travel import is_open
            self.hovered = next((k for k in self._destinations() if is_open(k)), None)

    # -- travel map -------------------------------------------------------------
    @property
    def travel(self):
        return self.on_travel is not None

    @property
    def here(self):
        return getattr(self.state, "island", "home")

    def _map_rect(self):
        width, height = self.SIZES[MAP]
        cx, cy = self.centre
        inner_w, inner_h = width - 120, height - 190
        return cx - inner_w / 2, cy - inner_h / 2 - 20, inner_w, inner_h

    def _island_box(self, key):
        left, bottom, inner_w, inner_h = self._map_rect()
        fx, fy, fw, fh, _ = MAP_ISLANDS[key]
        return left + fx * inner_w, bottom + fy * inner_h, fw * inner_w, fh * inner_h

    def island_at(self, x, y):
        """The island under (x, y) on the map, or None (an ellipse test)."""
        for key in MAP_ISLANDS:
            ix, iy, w, h = self._island_box(key)
            if ((x - ix) / (w / 2)) ** 2 + ((y - iy) / (h / 2)) ** 2 <= 1.0:
                return key
        return None

    def _destinations(self):
        return [key for key in MAP_ISLANDS if key != self.here]

    def _choose(self, key):
        from game.app.travel import ISLANDS, is_open
        if key is None or key == self.here:
            return
        if not is_open(key):
            self.notice = f"{ISLANDS[key].name} is not open yet."
            self.notice_until = self.age + 2.0
            return
        self.on_travel(key)

    def on_mouse_motion(self, x, y):
        if self.travel and self.unfolded:
            key = self.island_at(x, y)
            self.hovered = key if key != self.here else None

    def on_mouse_press(self, x, y, button):
        """Left-click an island to sail there. True if the click was used."""
        if not (self.travel and self.unfolded and button == arcade.MOUSE_BUTTON_LEFT):
            return False
        key = self.island_at(x, y)
        if key is None or key == self.here:
            return False
        self._choose(key)
        return True

    def on_key_press(self, key):
        """A/D or arrows pick an island, ENTER sails. True if the key was used."""
        if not (self.travel and self.unfolded):
            return False
        options = self._destinations()
        if key in (arcade.key.LEFT, arcade.key.A, arcade.key.RIGHT, arcade.key.D,
                   arcade.key.UP, arcade.key.W, arcade.key.DOWN, arcade.key.S):
            step = -1 if key in (arcade.key.LEFT, arcade.key.A, arcade.key.UP, arcade.key.W) else 1
            index = options.index(self.hovered) if self.hovered in options else (-1 if step > 0 else 0)
            self.hovered = options[(index + step) % len(options)]
            return True
        if key in (arcade.key.ENTER, arcade.key.RETURN):
            self._choose(self.hovered)
            return True
        return False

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
        if self.kind in (LETTER, MAP):
            arcade.draw_texture_rect(letter_paper(width, height, self.kind == LETTER),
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
        if self.kind not in (LETTER, MAP):
            arcade.draw_lrbt_rectangle_outline(left + 10, right - 10, bottom + 10,
                                               top - 10, (180, 150, 120, 150), 2)

        if not self.unfolded:
            return
        alpha = int(255 * min(1.0, (self.age - self.OPEN_SECONDS) / 0.25 + 0.0))
        if self.kind == LETTER:
            self._draw_letter(left, right, bottom, top, alpha)
            return
        if self.kind == MAP:
            self._draw_fancy_title(MAP, cx, top - 64, top - 86, alpha)
            self._draw_map(cx, cy, width, height, alpha)
            self._draw_hint(cx, bottom, alpha)
            return
        self._draw_title(cx, top, alpha)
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
        if self.travel:
            if self.notice and self.age < self.notice_until:
                _draw_text(self.notice, cx, bottom + 26, self._ink(alpha, (170, 50, 46)),
                           font_size=18, anchor_x="center")
            else:
                _draw_text("Click an island to set sail  -  A/D + Enter  -  Esc to close",
                           cx, bottom + 26, self._ink(alpha, (120, 95, 75)),
                           font_size=17, anchor_x="center")
            return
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

    def _draw_fancy_title(self, kind, cx, title_y, rule_y, alpha):
        """The letter-paper heading: red title over a rule with a diamond."""
        accent = self._ink(alpha, self.LETTER_ACCENT)
        _draw_text(self.TITLES[kind], cx, title_y, accent, font_size=32, anchor_x="center")
        for side in (-1, 1):
            arcade.draw_line(cx + side * 26, rule_y, cx + side * 190, rule_y,
                             self._ink(alpha, (196, 158, 110)), 3)
            arcade.draw_circle_filled(cx + side * 204, rule_y, 4,
                                      self._ink(alpha, (214, 120, 146)))
        arcade.draw_polygon_filled([(cx, rule_y + 10), (cx + 10, rule_y),
                                    (cx, rule_y - 10), (cx - 10, rule_y)], accent)

    def _draw_letter(self, left, right, bottom, top, alpha):
        """Pixel-art paper (letter_art.py) with the message set in the game's
        pixel font: title, greeting, body, and a signed closing."""
        font = game_font()
        cx = (left + right) / 2
        ink = self._ink(alpha, self.LETTER_INK)
        accent = self._ink(alpha, self.LETTER_ACCENT)

        self._draw_fancy_title(LETTER, cx, top - 82, top - 104, alpha)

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
    _map_art = None         # cached texture

    @classmethod
    def _map_texture(cls):
        """The painted map (assets/backgrounds/archipelago_map.png), loaded on
        first use - loading needs a GL context, so never at import time."""
        if cls._map_art is None:
            cls._map_art = arcade.load_texture(ARCHIPELAGO_MAP)
        return cls._map_art

    def _draw_map(self, cx, cy, width, height, alpha):
        inner_w, inner_h = width - 120, height - 190
        left, bottom = cx - inner_w / 2, cy - inner_h / 2 - 20
        self._draw_map_art(self._map_texture(), left, bottom, inner_w, inner_h, alpha)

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
        # A timber frame with a cream inner line and small corner brackets.
        right, top = left + inner_w, bottom + inner_h
        arcade.draw_lrbt_rectangle_outline(left - 4, right + 4, bottom - 4, top + 4,
                                           (92, 58, 36, alpha), 8)
        arcade.draw_lrbt_rectangle_outline(left + 3, right - 3, bottom + 3, top - 3,
                                           (255, 246, 226, int(alpha * 0.55)), 2)
        for x, y, sx, sy in ((left, bottom, 1, 1), (right, bottom, -1, 1),
                             (left, top, 1, -1), (right, top, -1, -1)):
            arcade.draw_line(x - sx * 8, y - sy * 8, x + sx * 26, y - sy * 8,
                             (214, 170, 96, alpha), 4)
            arcade.draw_line(x - sx * 8, y - sy * 8, x - sx * 8, y + sy * 26,
                             (214, 170, 96, alpha), 4)

        def place(name):
            fx, fy, fw, fh, label_y = MAP_ISLANDS[name]
            return (left + fx * inner_w, bottom + fy * inner_h,
                    fw * inner_w, fh * inner_h, bottom + label_y * inner_h)

        here = place(self.here if self.here in MAP_ISLANDS else "home")

        glow = 0.5 + 0.5 * math.sin(self.age * 4.0)
        if self.travel and self.hovered:
            x, y, w, h, _ = place(self.hovered)
            grow = 10 + 8 * glow
            for extra, width_px in ((grow + 8, 10), (grow, 5)):
                arcade.draw_ellipse_outline(x, y, w + extra * 2, h + extra * 2,
                                            (255, 214, 120, int(alpha * (0.35 if width_px > 6 else 0.95))),
                                            width_px, num_segments=96)
        for name, (label, note, highlight) in self.MAP_LABELS.items():
            x, y, w, h, label_y = place(name)
            if self.travel:
                note, highlight = self._travel_note(name), name == self.hovered
            else:                        # the simple map: names and the pin only
                note, highlight = None, False
            self._draw_plaque(x, label_y, label, note, alpha,
                              glow=glow if highlight else None)

        # "You are here" pin over the island the player is on.
        px, py = here[0] + 10, here[1] + here[3] * 0.18
        self._draw_pin(px, py, alpha)
        self._draw_plaque(px, py + 70, "You are here", None, alpha, small=True)

    @staticmethod
    def _pin_polygon(px, py, r=13.0, h=32.0, num_arc_pts=24):
        """A mathematically tangent teardrop pin: sharp tip at (px, py),
        straight sides tangent to a circular head of radius r at (px, py + h)."""
        cy = py + h
        phi = math.acos(min(max(r / h, 0.0), 1.0))
        start_angle = -math.pi / 2 + phi
        end_angle = 3 * math.pi / 2 - phi
        pts = [(px, py)]
        for i in range(num_arc_pts + 1):
            ang = start_angle + (end_angle - start_angle) * (i / num_arc_pts)
            pts.append((px + r * math.cos(ang), cy + r * math.sin(ang)))
        return pts

    def _draw_pin(self, px, py, alpha):
        """A polished map pin with crisp black outline, drop shadow, and 3D shine."""
        cy = py + 32.0
        # 1. Soft contact drop shadow anchored under the pin's tip on the map
        arcade.draw_ellipse_filled(px + 1, py - 2, 16, 6,
                                   (15, 20, 28, int(alpha * 0.45)))
        arcade.draw_ellipse_filled(px, py - 1, 10, 4,
                                   (10, 15, 20, int(alpha * 0.35)))

        # 2. Teardrop red body
        pts = self._pin_polygon(px, py, r=13.0, h=32.0)
        arcade.draw_polygon_filled(pts, (220, 48, 44, alpha))

        # 3. Soft specular glint on the upper-left of the red head
        arcade.draw_circle_filled(px - 4, cy + 4, 3.0,
                                  (255, 255, 255, int(alpha * 0.75)))
        arcade.draw_circle_filled(px - 6, cy + 2, 1.8,
                                  (255, 255, 255, int(alpha * 0.50)))

        # 4. Crisp black outline around the teardrop silhouette
        arcade.draw_polygon_outline(pts, (18, 18, 20, alpha), line_width=2.5)

        # 5. Central eyelet hole with black ring
        arcade.draw_circle_filled(px, cy, 5.0, (255, 252, 245, alpha))
        arcade.draw_circle_outline(px, cy, 5.0, (18, 18, 20, alpha), border_width=1.8)
        arcade.draw_circle_filled(px, cy, 1.5, (30, 24, 20, int(alpha * 0.55)))

    def _travel_note(self, key):
        from game.app.travel import is_open
        if key == self.here:
            return None
        return "Click to sail" if is_open(key) else "Coming soon"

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
                # Still ticked once it has been handed to Captain Hook for
                # the boat ticket, rather than unticking itself at the trade.
                ("Mythical Fish (Captain's trade)",
                 inv.mythical_fish + (1 if self.state.captain_unlocked else 0)),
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
