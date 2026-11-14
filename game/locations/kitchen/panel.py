"""How a station panel looks.

The wooden frame, the close-up backdrop, the header and instruction bands,
the ghost hand that shows what to do, and the star beats between steps.
stations/base.py decides what is happening; this file only draws it, and
plays a ding as each star lands.
"""

import math
import os

import arcade
from PIL import Image

from game.app.constants import CLICK_SFX, CLICK_SFX_VOLUME, PIXEL_FONT, PIXEL_FONT_NAME
from game.locations.kitchen import art, sounds
from game.locations.kitchen.stations.base import RESULT, RUNNING, SUMMARY
from game.shared.audio import SoundEffect, get_click_sound

# The frame, and the area inside it the steps play in (left, bottom, right, top).
PANEL_BOX = (180, 110, 1740, 990)
BORDER = 19
PANEL_AREA = (PANEL_BOX[0] + BORDER, PANEL_BOX[1] + BORDER,
              PANEL_BOX[2] - BORDER, PANEL_BOX[3] - BORDER)
HEADER_HEIGHT = 64
FOOTER_HEIGHT = 56

CREAM = (250, 238, 210)
GOLD = (247, 205, 70)
AQUA = (120, 220, 230)
INK = (60, 36, 18)
BAND = (24, 16, 12, 205)
GRADE_COLOURS = {3: GOLD, 2: AQUA, 1: CREAM}

STAR_INTERVAL = 0.15              # between stars landing in a result beat
DING_SPEEDS = (1.0, 1.12, 1.26)   # each star a little higher than the last
DING_LOUDNESS = 1.5               # star_ding.wav against the click; it is a quiet file

# The ghost hand, pointing up. # outline, w fill. Its fingertip is the top
# of column 5.5.
HAND = (
    ".....##.....",
    "....#ww#....",
    "....#ww#....",
    "....#ww#....",
    "....#ww####.",
    "..###ww#ww##",
    ".#ww#wwwwww#",
    ".#wwwwwwwww#",
    ".#wwwwwwwww#",
    ".#wwwwwwwww#",
    "..#wwwwwwww#",
    "..#wwwwwww#.",
    "...#wwwwww#.",
    "...########.",
)
HAND_SCALE = 4
HAND_TIP = 5.5


# -- small drawing helpers ------------------------------------------------------
_font_loaded = None


def pixel_font():
    """The pixel typeface, loaded once. None means arcade's default font."""
    global _font_loaded
    if _font_loaded is None:
        _font_loaded = False
        if os.path.isfile(PIXEL_FONT):
            try:
                arcade.load_font(PIXEL_FONT)
                _font_loaded = True
            except Exception as unloadable:
                print(f"cannot load {os.path.basename(PIXEL_FONT)} ({unloadable}) "
                      "- using the default font.")
    return PIXEL_FONT_NAME if _font_loaded else None


def draw_label(label, x, y, colour, size, anchor_x="center", anchor_y="center", bold=True):
    """Text in the pixel typeface when it is available."""
    font = pixel_font()
    extra = {"font_name": font} if font else {}
    arcade.draw_text(label, x, y, colour, size, anchor_x=anchor_x, anchor_y=anchor_y,
                     bold=bold, **extra)


def draw_star(x, y, radius, fill, alpha=255, outline=INK):
    """A five-point star with a dark outline."""
    points = []
    for index in range(10):
        angle = math.pi / 2 + index * math.pi / 5
        reach = radius if index % 2 == 0 else radius * 0.45
        points.append((x + math.cos(angle) * reach, y + math.sin(angle) * reach))
    arcade.draw_polygon_filled(points, (*fill[:3], alpha))
    arcade.draw_polygon_outline(points, (*outline[:3], alpha), max(2.0, radius * 0.12))


def ease_out_back(t):
    """Overshoots a little then settles: a pop."""
    t = min(max(t, 0.0), 1.0) - 1.0
    return 1.0 + 2.70158 * t ** 3 + 1.70158 * t ** 2


def _scaled(box, scale):
    left, bottom, right, top = box
    cx, cy = (left + right) / 2, (bottom + top) / 2
    half_w, half_h = (right - left) / 2 * scale, (top - bottom) / 2 * scale
    return (cx - half_w, cy - half_h, cx + half_w, cy + half_h)


def _lrbt(box):
    left, bottom, right, top = box
    return arcade.LRBT(left, right, bottom, top)


class PanelView:
    """Draws whichever station panel is open."""

    def __init__(self):
        self._frame_art = None
        self._frame_failed = False
        self._hand = None
        self._dings = None
        self._ding_loudness = 1.0
        self._ding_result = None
        self._ding_count = 0

    # -- per frame -------------------------------------------------------------
    def update(self, panel):
        """Ding once for each star as it lands in a result beat."""
        if panel.phase != RESULT or not panel.results:
            return
        result = panel.results[-1]
        if result is not self._ding_result:
            self._ding_result, self._ding_count = result, 0
        landed = min(result.stars, int(panel.timer / STAR_INTERVAL) + 1)
        while self._ding_count < landed:
            self._ding(self._ding_count)
            self._ding_count += 1

    def draw(self, panel):
        amount = panel.panel_amount
        if amount <= 0.0:
            return
        scale = 0.92 + 0.08 * amount
        area = _scaled(panel.context.area, scale)
        self._draw_frame(_scaled(PANEL_BOX, scale))
        left, bottom, right, top = panel.context.area
        backdrop = art.panel_backdrop(panel.backdrop, right - left, top - bottom)
        arcade.draw_texture_rect(backdrop, _lrbt(area), pixelated=True)
        if amount < 1.0:
            return      # still popping up or going away: frame and backdrop only

        step = panel.current
        if panel.phase in (RUNNING, RESULT) and step is not None:
            step.draw()
        self._draw_header(panel)
        self._draw_instruction(panel)
        if panel.phase == RUNNING:
            self._draw_ghost(panel)
        elif panel.phase == RESULT:
            self._draw_result(panel)
        elif panel.phase == SUMMARY:
            self._draw_summary(panel)

    # -- the frame ---------------------------------------------------------------
    def _draw_frame(self, box):
        """The About screen's wood-and-brass frame, or a plain one if its art
        cannot be built."""
        if self._frame_art is None and not self._frame_failed:
            try:
                from game.screens.showcase import ShowcaseArt
                self._frame_art = ShowcaseArt()
            except Exception as missing:
                print(f"panel frame art unavailable ({missing}) - drawing a plain frame.")
                self._frame_failed = True
        if self._frame_art is not None:
            self._frame_art.frame(box, paper=False, border=BORDER)
            return
        left, bottom, right, top = box
        arcade.draw_lrbt_rectangle_filled(left + 8, right + 8, bottom - 10, top - 10,
                                          (27, 19, 17, 150))
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (84, 54, 36))
        arcade.draw_lrbt_rectangle_outline(left + BORDER, right - BORDER, bottom + BORDER,
                                           top - BORDER, (176, 124, 70), 2)

    # -- header and instruction --------------------------------------------------
    def _draw_header(self, panel):
        left, bottom, right, top = panel.context.area
        middle = top - HEADER_HEIGHT / 2
        arcade.draw_lrbt_rectangle_filled(left, right, top - HEADER_HEIGHT, top, BAND)
        draw_label(panel.title, left + 24, middle, CREAM, 24, anchor_x="left")
        step = panel.current
        if step is not None and panel.phase in (RUNNING, RESULT):
            draw_label(step.title, (left + right) / 2, middle, GOLD, 24)
        # One dot per step: filled once done, ringed while being played.
        count = len(panel.steps)
        for index in range(count):
            x = right - 30 - (count - 1 - index) * 30
            if index < len(panel.results):
                arcade.draw_circle_filled(x, middle, 9, GOLD)
            else:
                arcade.draw_circle_outline(x, middle, 9, CREAM, 2)
            if index == panel.index and panel.phase in (RUNNING, RESULT):
                arcade.draw_circle_outline(x, middle, 14, GOLD, 2)

    def _draw_instruction(self, panel):
        left, bottom, right, top = panel.context.area
        if panel.phase == RUNNING and panel.current is not None:
            line = panel.current.instruction
        elif panel.phase == SUMMARY:
            line = "Station done!"
        else:
            return
        if not line:
            return
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, bottom + FOOTER_HEIGHT, BAND)
        draw_label(line, (left + right) / 2, bottom + FOOTER_HEIGHT / 2, CREAM, 22)

    # -- the ghost hand ------------------------------------------------------------
    def _hand_texture(self):
        if self._hand is None:
            image = Image.new("RGBA", (len(HAND[0]), len(HAND)), (0, 0, 0, 0))
            pixels = image.load()
            for y, row in enumerate(HAND):
                for x, cell in enumerate(row):
                    if cell == "#":
                        pixels[x, y] = (46, 30, 22, 255)
                    elif cell == "w":
                        pixels[x, y] = (252, 246, 232, 255)
            image = image.resize((image.width * HAND_SCALE, image.height * HAND_SCALE),
                                 Image.NEAREST)
            self._hand = arcade.Texture(image, hash="kitchen-ghost-hand")
        return self._hand

    def _draw_hand(self, x, y, alpha, pressed=False):
        """The hand with its fingertip on (x, y)."""
        texture = self._hand_texture()
        sink = 6 if pressed else 0
        left = x - HAND_TIP * HAND_SCALE
        top = y - sink
        arcade.draw_texture_rect(texture, arcade.LRBT(left, left + texture.width,
                                                      top - texture.height, top),
                                 alpha=alpha, pixelated=True)

    def _draw_ghost(self, panel):
        visible = panel.demo_alpha
        if visible <= 0.0:
            return
        step = panel.current
        kind, target = step.demo
        context = panel.context
        alpha = int(255 * visible)
        t = step.elapsed
        if kind == "key":
            self._draw_key_cap(context, target, t, alpha)
        elif kind == "click":
            x, y = context.at(*target)
            cycle = t % 1.2
            approach = min(cycle / 0.6, 1.0)
            approach = approach * approach * (3 - 2 * approach)
            if cycle >= 0.6:
                spread = (cycle - 0.6) / 0.6
                arcade.draw_circle_outline(x, y, 10 + 50 * spread,
                                           (*CREAM, int(alpha * (1 - spread))), 3)
            self._draw_hand(x + 80 * (1 - approach), y - 80 * (1 - approach), alpha,
                            pressed=0.6 <= cycle < 0.8)
        elif kind == "drag":
            points = [context.at(*point) for point in target]
            progress = min((t % 1.5) / 1.2, 1.0)
            x, y = _along(points, progress)
            for dot in range(12):
                dx, dy = _along(points, progress * dot / 12)
                arcade.draw_circle_filled(dx, dy, 4, (*CREAM, alpha // 2))
            self._draw_hand(x, y, alpha, pressed=True)
        elif kind == "hold":
            x, y = context.at(*target)
            fill = min((t % 1.4) / 1.0, 1.0)
            arcade.draw_circle_outline(x, y, 34, (*CREAM, alpha // 2), 5)
            if fill > 0:
                arcade.draw_arc_outline(x, y, 68, 68, (*GOLD, alpha), 90 - 360 * fill, 90, 5)
            self._draw_hand(x, y, alpha, pressed=True)

    def _draw_key_cap(self, context, label, t, alpha):
        x, y = context.at(0.5, 0.18)
        width = 220 if len(label) > 2 else 70
        pressed = (t % 0.8) < 0.25
        sink = 6 if pressed else 0
        arcade.draw_lrbt_rectangle_filled(x - width / 2, x + width / 2, y - 34, y + 22,
                                          (*INK, alpha))
        arcade.draw_lrbt_rectangle_filled(x - width / 2 + 4, x + width / 2 - 4,
                                          y - 26 - sink, y + 18 - sink, (*CREAM, alpha))
        draw_label(label, x, y - 4 - sink, (*INK, alpha), 22)

    # -- result and summary beats -------------------------------------------------
    def _draw_result(self, panel):
        result = panel.results[-1]
        left, bottom, right, top = panel.context.area
        cx, cy = (left + right) / 2, (bottom + top) / 2
        arcade.draw_lrbt_rectangle_filled(cx - 300, cx + 300, cy - 130, cy + 130, BAND)
        arcade.draw_lrbt_rectangle_outline(cx - 300, cx + 300, cy - 130, cy + 130, GOLD, 3)
        for index in range(3):
            landed = (panel.timer - index * STAR_INTERVAL) / 0.12
            if landed <= 0:
                continue
            radius = 40 * (0.4 + 0.6 * ease_out_back(landed))
            x = cx + (index - 1) * 110
            if index < result.stars:
                draw_star(x, cy + 30, radius, GOLD)
            else:
                draw_star(x, cy + 30, radius, CREAM, alpha=70)
        if panel.timer >= 3 * STAR_INTERVAL:
            draw_label(f"{result.grade}!", cx, cy - 75, GRADE_COLOURS[result.stars], 36)

    def _draw_summary(self, panel):
        left, bottom, right, top = panel.context.area
        cx, cy = (left + right) / 2, (bottom + top) / 2
        rows = len(panel.results)
        half = 70 + rows * 30
        arcade.draw_lrbt_rectangle_filled(cx - 360, cx + 360, cy - half, cy + half, BAND)
        arcade.draw_lrbt_rectangle_outline(cx - 360, cx + 360, cy - half, cy + half, GOLD, 3)
        draw_label(panel.title, cx, cy + half - 40, GOLD, 30)
        for row, (step, result) in enumerate(zip(panel.steps, panel.results)):
            y = cy + half - 100 - row * 60
            draw_label(step.title, cx - 320, y, CREAM, 22, anchor_x="left")
            for index in range(3):
                fill, alpha = (GOLD, 255) if index < result.stars else (CREAM, 70)
                draw_star(cx + 170 + index * 50, y, 20, fill, alpha=alpha)

    # -- sound ---------------------------------------------------------------------
    def _ding(self, index):
        """A ding pitched up for each star, following the Sound setting. The
        click stands in until star_ding.wav exists."""
        if self._dings is None:
            own = sounds.find("star_ding")
            self._ding_loudness = DING_LOUDNESS if own else 1.0
            self._dings = [SoundEffect(own or CLICK_SFX, CLICK_SFX_VOLUME, speed=speed)
                           for speed in DING_SPEEDS]
        ding = self._dings[min(index, len(self._dings) - 1)]
        ding.volume = round(get_click_sound().volume * self._ding_loudness)
        ding.play()


def _along(points, fraction):
    """The point `fraction` of the way along a polyline."""
    if len(points) == 1:
        return points[0]
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    remaining = sum(lengths) * min(max(fraction, 0.0), 1.0)
    for (a, b), length in zip(zip(points, points[1:]), lengths):
        if remaining <= length and length > 0:
            t = remaining / length
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        remaining -= length
    return points[-1]
