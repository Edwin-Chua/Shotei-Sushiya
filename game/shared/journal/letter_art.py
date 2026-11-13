"""Pixel-art letter paper for the family letter, built once with Pillow.

The sheet is painted at 1/PIXEL resolution and upscaled with nearest-
neighbour sampling, so its grain, deckled edge, sakura sprig, postage stamp
and wax seal read as chunky pixels that match the game's artwork. Nothing is
loaded from disk; the texture is made on first use (it needs no GL context
to build, but the caller only asks for it while drawing).
"""

import math

import arcade
import numpy as np
from PIL import Image

PIXEL = 3                     # one art pixel = PIXEL canvas pixels

PAPER = (248, 239, 216)
PAPER_EDGE = (224, 200, 156)
BORDER = (196, 158, 110)
BRANCH = (110, 72, 50)
BLOSSOM = (242, 168, 186)
BLOSSOM_DARK = (214, 120, 146)
BLOSSOM_EYE = (250, 214, 120)
SEAL = (176, 38, 40)
SEAL_RIM = (118, 22, 28)
SEAL_EMBLEM = (128, 24, 30)
SEAL_SHINE = (220, 92, 80)
POSTMARK = (96, 84, 100)

_textures = {}


def letter_paper(width, height, keepsakes=True):
    """The cached paper texture for a width x height sheet. `keepsakes` adds
    the postage stamp and wax seal (the family letter); without them it is
    plain decorated paper (the archipelago map)."""
    key = (width, height, keepsakes)
    if key not in _textures:
        _textures[key] = arcade.Texture(_paint(width, height, keepsakes),
                                        hash=f"letter-paper-{key}")
    return _textures[key]


def _seal_centre_low(w, h):
    return 40, h - 36


def _paint(width, height, keepsakes=True):
    w, h = width // PIXEL, height // PIXEL
    rng = np.random.default_rng(11)
    yy, xx = np.mgrid[0:h, 0:w]

    # Warm paper: a soft vignette towards the edges plus fine grain.
    dx, dy = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    age = np.clip(np.maximum(abs(dx), abs(dy)) ** 8 * 0.8 + (dx ** 2 + dy ** 2) * 0.1, 0, 1)
    rgb = np.array(PAPER, float) + (np.array(PAPER_EDGE, float) - PAPER) * age[..., None]
    rgb += rng.normal(0, 2.6, (h, w))[..., None]
    for _ in range(70):                                   # paper fibres
        fx, fy = int(rng.integers(4, w - 12)), int(rng.integers(4, h - 4))
        rgb[fy, fx:fx + int(rng.integers(3, 8))] -= 7
    rgb = np.round(rgb / 3) * 3                           # banded, pixel-art tones

    alpha = np.full((h, w), 255, np.uint8)
    for x in range(w):                                    # deckled top/bottom
        alpha[:int(rng.integers(0, 3)), x] = 0
        alpha[h - int(rng.integers(0, 3)):, x] = 0
    for y in range(h):                                    # deckled sides
        alpha[y, :int(rng.integers(0, 3))] = 0
        alpha[y, w - int(rng.integers(0, 3)):] = 0

    img = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
    _border(img, 7)
    _sprig(img, 9, 10)
    if keepsakes:
        _stamp(img, w - 44, 9)
        _seal(img, *_seal_centre_low(w, h))
    image = Image.fromarray(img)
    return image.resize((w * PIXEL, h * PIXEL), Image.Resampling.NEAREST)


def _put(img, x, y, colour, mix=1.0):
    h, w = img.shape[:2]
    if 0 <= x < w and 0 <= y < h and img[y, x, 3]:
        old = img[y, x, :3].astype(float)
        img[y, x, :3] = np.round(old + (np.array(colour) - old) * mix)


def _border(img, inset):
    """A dashed inner rule with little corner knots."""
    h, w = img.shape[:2]
    l, t, r, b = inset, inset, w - 1 - inset, h - 1 - inset
    for x in range(l, r + 1):
        if x % 5 < 3:
            _put(img, x, t, BORDER)
            _put(img, x, b, BORDER)
    for y in range(t, b + 1):
        if y % 5 < 3:
            _put(img, l, y, BORDER)
            _put(img, r, y, BORDER)
    for cx, cy in ((l, t), (r, t), (l, b), (r, b)):
        for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            _put(img, cx + ox, cy + oy, BLOSSOM_DARK)


def _blossom(img, x, y):
    for ox, oy in ((0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, 1)):
        _put(img, x + ox, y + oy, BLOSSOM)
    _put(img, x + 1, y - 1, BLOSSOM_DARK)
    _put(img, x - 1, y + 1, BLOSSOM_DARK)
    _put(img, x, y, BLOSSOM_EYE)


def _sprig(img, x0, y0):
    """A small cherry-blossom branch across the top-left corner."""
    for i in range(34):
        x = x0 + i
        y = y0 + int(round(4 * math.sin(i / 9)))
        _put(img, x, y, BRANCH)
        if i < 20:
            _put(img, x, y + 1, BRANCH)
    for i in range(10):                                   # side twig
        _put(img, x0 + 14 + i, y0 + 4 + i // 2, BRANCH)
    for bx, by in ((x0 + 6, y0 - 2), (x0 + 15, y0 + 2), (x0 + 24, y0 + 10),
                   (x0 + 29, y0 + 1), (x0 + 36, y0 - 1)):
        _blossom(img, bx, by)
    for px, py in ((x0 + 44, y0 + 9), (x0 + 52, y0 + 4), (x0 + 40, y0 + 16)):
        _put(img, px, py, BLOSSOM)                        # drifting petals
        _put(img, px + 1, py, BLOSSOM_DARK)


def _stamp(img, x0, y0):
    """A postage stamp with a tiny island scene, cancelled by a postmark."""
    sw, sh = 30, 36
    for y in range(sh):
        for x in range(sw):
            edge = x in (0, sw - 1) or y in (0, sh - 1)
            if edge and (x + y) % 2:
                continue                                  # perforations
            _put(img, x0 + x, y0 + y, (250, 248, 240))
    for y in range(3, sh - 3):                            # the picture
        for x in range(3, sw - 3):
            if y < 20:
                sky = (150 + y * 3, 204 + y, 228)
                _put(img, x0 + x, y0 + y, sky)
            elif y < 26:
                _put(img, x0 + x, y0 + y, (58, 140, 176))
            else:
                _put(img, x0 + x, y0 + y, (42, 112, 150))
    for y in range(-3, 4):                                # sun
        for x in range(-3, 4):
            if x * x + y * y <= 10:
                _put(img, x0 + 21 + x, y0 + 9 + y, (250, 206, 96))
    for x in range(7, 21):                                # island
        top = 20 - int(4 * math.sin((x - 7) / 14 * math.pi))
        for y in range(top, 21):
            _put(img, x0 + x, y0 + y, (96, 160, 80) if y < 20 else (226, 200, 140))
    for x, y in ((13, 14), (12, 15), (13, 15), (14, 15), (11, 16), (15, 16)):
        _put(img, x0 + x, y0 + y, (176, 52, 44))          # restaurant roof
    for x in (6, 10, 18, 22):
        _put(img, x0 + x, y0 + 23, (220, 238, 240))       # wave flecks
    # Postmark rings and wavy cancel lines, half over the stamp.
    cx, cy = x0 + 2, y0 + 30
    for angle in range(0, 360, 6):
        a = math.radians(angle)
        for radius in (9, 6):
            _put(img, cx + int(round(radius * math.cos(a))),
                 cy + int(round(radius * math.sin(a))), POSTMARK, 0.55)
    for row in (-4, 0, 4):
        for x in range(-12, 0):
            _put(img, cx - 10 + x, cy + row + int(round(math.sin(x / 2.2))), POSTMARK, 0.5)


def _seal(img, cx, cy):
    """A scalloped wax seal with a cherry-blossom emblem and ribbon tails."""
    radius = 14
    for i in range(16):                                   # ribbon tails
        for t in range(4):
            _put(img, cx - 3 - i // 2 + t, cy + 8 + i, (150, 44, 52))
            _put(img, cx + 3 + i // 2 - t, cy + 8 + i, (132, 36, 46))

    def inside(x, y, r_scale=1.0):
        r = math.hypot(x, y)
        theta = math.atan2(y, x)
        edge = radius + 1.1 * math.sin(7 * theta) + 0.6 * math.sin(13 * theta + 1)
        return r <= edge * r_scale, r, theta

    span = range(-radius - 3, radius + 4)
    for y in span:                                        # soft drop shadow
        for x in span:
            if inside(x - 1, y - 2)[0]:
                _put(img, cx + x, cy + y, (150, 120, 90), 0.35)
    for y in span:
        for x in span:
            hit, r, theta = inside(x, y)
            if not hit:
                continue
            colour = SEAL
            if not inside(x, y, 0.84)[0]:
                colour = SEAL_RIM
            elif abs(r - radius * 0.66) < 0.7:
                colour = SEAL_RIM
            petal = radius * 0.5 * abs(math.cos(2.5 * theta)) ** 0.7
            if r < petal:
                colour = SEAL_EMBLEM
            if r < 1.6:
                colour = (224, 170, 90)
            if math.hypot(x + radius * 0.38, y + radius * 0.4) < radius * 0.22:
                colour = SEAL_SHINE
            _put(img, cx + x, cy + y, colour)
