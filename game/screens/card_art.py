"""Pre-painted card artwork for the About page and character select.

Each card is a panel (tilted for the About developer cards, upright for the
character cards) with rounded corners, a border in a deep shade of its
colour, a light-to-rich vertical gradient, a soft spotlight behind the
portrait, a faint seigaiha (Japanese wave) pattern that grows towards the
bottom, and a thin inner frame with corner diamonds. Pillow paints it at
twice the size and scales it down for smooth edges; results are cached.

A card shape is a `geom` tuple: (width, height, slant_top, slant_bottom,
spotlight_y). For a tilted card the top edge sits
`slant_top` px left of the card's left edge, the bottom edge `slant_bottom`
px right of it. spotlight_y is the spotlight's height as a fraction from
the top.
"""

from functools import lru_cache

import arcade
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

TILTED = (335, 488, 25, 48, 0.34)     # About developer cards
UPRIGHT = (460, 600, 0, 0, 0.5)       # character select cards

# Kept for the About page, which positions its tilted cards with these.
CARD_W, CARD_H, SLANT_TOP, SLANT_BOTTOM, _ = TILTED
SS = 2                          # supersampling
PAD = 24                        # room for blurs at the image edge
HALO_MARGIN = 48

CREAM = (255, 246, 226)
HONEY = (255, 214, 120)

_cache = {}


def box_width(geom):
    return geom[0] + geom[2] + geom[3]


def card_texture(accent, active=False, geom=TILTED):
    """The card image for one accent colour (cached)."""
    key = (tuple(accent), active, geom)
    texture = _cache.get(key)
    if texture is None:
        texture = arcade.Texture(_paint(tuple(accent), active, geom),
                                 hash=f"card-{key}")
        _cache[key] = texture
    return texture


def _mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _size(geom):
    return box_width(geom) * SS + PAD * 2, geom[1] * SS + PAD * 2


def _points(geom, inset):
    """The card outline inset by `inset` px (negative grows it)."""
    width, height, slant_top, slant_bottom, _ = geom
    slope = (slant_top + slant_bottom) / height
    k = inset * (1.012 if slope else 1.0)
    top, bottom = inset, height - inset
    return [(slope * top + k, top), (width + slope * top - k, top),
            (width + slope * bottom - k, bottom), (slope * bottom + k, bottom)]


@lru_cache(maxsize=None)
def _shape(geom, inset, radius):
    """Mask of the card inset by `inset` px, corners rounded by `radius`."""
    mask = Image.new("L", _size(geom), 0)
    ImageDraw.Draw(mask).polygon([(PAD + x * SS, PAD + y * SS)
                                  for x, y in _points(geom, inset)], 255)
    if radius:
        mask = mask.filter(ImageFilter.GaussianBlur(radius * SS))
        mask = mask.point(lambda v: 255 if v >= 128 else 0)
    return mask


def _gradient(geom, top, middle, bottom):
    w, h = _size(geom)
    t = np.linspace(0.0, 1.0, h)[:, None]
    top, middle, bottom = (np.array(c, float) for c in (top, middle, bottom))
    upper = top + (middle - top) * np.clip(t / 0.55, 0, 1)
    rows = np.where(t < 0.55, upper,
                    middle + (bottom - middle) * np.clip((t - 0.55) / 0.45, 0, 1))
    rgb = np.repeat(rows[:, None, :], w, axis=1)
    return Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")


@lru_cache(maxsize=None)
def _seigaiha(geom):
    """Overlapping concentric half-circles, as a 0-255 strength mask."""
    w, h = _size(geom)
    layer = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(layer)
    radius = 26 * SS
    ring = 2 * SS
    row = 0
    y = -radius
    while y < h + radius:
        offset = 0 if row % 2 == 0 else radius
        x = -radius + offset
        while x < w + radius:
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=0)
            for scale in (1.0, 0.72, 0.44):
                r = radius * scale
                draw.ellipse((x - r, y - r, x + r, y + r), outline=255, width=ring)
            x += radius * 2
        y += radius // 2
        row += 1
    # Fade: faint near the top (behind faces), stronger at the bottom.
    fade = np.linspace(0.25, 1.0, h)[:, None]
    strength = np.asarray(layer, float) * fade
    return Image.fromarray(strength.astype(np.uint8))


@lru_cache(maxsize=None)
def _spotlight(geom, strength):
    w, h = _size(geom)
    layer = Image.new("L", (w, h), 0)
    cx, cy = PAD + (box_width(geom) * 0.5) * SS, PAD + (geom[1] * geom[4]) * SS
    r = min(150, geom[0] * 0.45) * SS
    ImageDraw.Draw(layer).ellipse((cx - r, cy - r * 1.1, cx + r, cy + r * 1.1),
                                  fill=int(255 * strength))
    return layer.filter(ImageFilter.GaussianBlur(70 * SS))


def _diamonds(draw, geom, colour, inset, size):
    corners = _points(geom, inset + size * 2.2)
    for x, y in corners:
        x, y = PAD + x * SS, PAD + y * SS
        s = size * SS
        draw.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], fill=colour)


def _paint(accent, active, geom):
    w, h = _size(geom)
    border = _mix(accent, (34, 20, 14), 0.62)
    if active:
        border = _mix(border, HONEY, 0.25)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # Border, then the gradient panel inside it.
    card.paste(Image.new("RGBA", (w, h), (*border, 255)), (0, 0), _shape(geom, 0, 14))
    fill = _gradient(geom, _mix(accent, CREAM, 0.5), _mix(accent, CREAM, 0.12),
                     _mix(accent, (20, 12, 8), 0.28))
    glow = Image.new("RGBA", (w, h), (*CREAM, 0))
    glow.putalpha(_spotlight(geom, 0.75 if active else 0.6))
    fill = Image.alpha_composite(fill, glow)
    pattern = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    pattern.putalpha(_seigaiha(geom).point(lambda v: v * 0.16))
    fill = Image.alpha_composite(fill, pattern)
    card.paste(fill, (0, 0), _shape(geom, 6, 10))

    # Thin inner frame and corner diamonds.
    line_colour = (*HONEY, 255) if active else (*CREAM, 150)
    width = 3.5 if active else 2.0
    frame = ImageChops.subtract(_shape(geom, 15, 7), _shape(geom, 15 + width, 6))
    card.paste(Image.new("RGBA", (w, h), line_colour), (0, 0), frame)
    diamonds = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    _diamonds(ImageDraw.Draw(diamonds), geom, line_colour, 15, 5)
    card = Image.alpha_composite(card, diamonds)

    card = card.crop((PAD, PAD, w - PAD, h - PAD))
    return card.resize((box_width(geom), geom[1]), Image.Resampling.LANCZOS)


def halo_texture(colour, spread, blur, geom=TILTED):
    """A soft blurred copy of the card's outline (for shadows and glows),
    HALO_MARGIN px bigger than the card on every side. Cached."""
    key = ("halo", tuple(colour), spread, blur, geom)
    texture = _cache.get(key)
    if texture is None:
        m = HALO_MARGIN
        bw, height = box_width(geom), geom[1]
        w, h = (bw + 2 * m) * SS, (height + 2 * m) * SS
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).polygon([((x + m) * SS, (y + m) * SS)
                                      for x, y in _points(geom, -spread)], 255)
        mask = mask.filter(ImageFilter.GaussianBlur(blur * SS))
        image = Image.new("RGBA", (w, h), (*colour[:3], 0))
        image.putalpha(mask)
        image = image.resize((bw + 2 * m, height + 2 * m), Image.Resampling.LANCZOS)
        texture = arcade.Texture(image, hash=f"card-halo-{key}")
        _cache[key] = texture
    return texture
