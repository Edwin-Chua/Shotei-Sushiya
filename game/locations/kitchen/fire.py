"""A tiny fire simulation for the gas flames. Pure Python, no arcade.

It is the classic "Doom fire" cellular automaton. The bottom row is the
fuel. Every step, each cell takes the heat of the cell below it, a little
cooler and nudged one cell sideways at random, so heat rises, fades and
breaks up into flickering tongues. More fuel makes taller flames.

The grid is tiny (80 x 22 cells); fx/fire.py draws each cell as a chunky
block of pixels.
"""

import random

LEVELS = 24     # heat runs from 0 (nothing) to LEVELS - 1 (hottest)
FADE_ROWS = 4   # the top rows fade out, so a stray wisp never ends in a hard edge

# Heat -> colour, as (lowest heat, (r, g, b, a)). A handful of colours, so it
# reads as pixel art rather than a smooth gradient.
FIRE_BANDS = (
    (0, (0, 0, 0, 0)),
    (1, (140, 36, 18, 170)),
    (4, (214, 72, 24, 230)),
    (8, (250, 140, 36, 255)),
    (13, (255, 210, 80, 255)),
    (18, (255, 244, 190, 255)),
)
# The bottom two rows burn blue, like a gas flame. Bottom row first.
GAS_BLUE = ((70, 120, 245, 255), (140, 190, 255, 255))


def fire_colour(heat):
    colour = FIRE_BANDS[0][1]
    for lowest, band_colour in FIRE_BANDS:
        if heat >= lowest:
            colour = band_colour
    return colour


def jet_cells(width, left, right, gap=3):
    """Which cells along the bottom burn: a row of burner jets between left
    and right, with every `gap`-th cell left dark so separate tongues form."""
    return [left <= x < right and x % gap != gap - 1 for x in range(width)]


class FireGrid:
    def __init__(self, width=80, height=22, burns=None, seed=None):
        self.width, self.height = width, height
        self.burns = burns if burns is not None else [True] * width
        self.heat = [[0] * width for _ in range(height)]     # row 0 is the top
        self.strength = 0.0     # 0 = no gas, 1 = full flame
        self._random = random.Random(seed)
        self._blue = [bytes(colour) for colour in GAS_BLUE]
        # Colour bytes for each heat, one table per row: the top rows fainter.
        self._rows = []
        for y in range(height):
            fade = min(1.0, (y + 1) / (FADE_ROWS + 1))
            self._rows.append([bytes((*fire_colour(heat)[:3], round(fire_colour(heat)[3] * fade)))
                               for heat in range(LEVELS)])

    def step(self):
        """Move the fire on by one tick."""
        rnd = self._random.random
        width = self.width
        fuel = round((LEVELS - 1) * min(max(self.strength, 0.0), 1.0))
        self.heat[-1] = [max(0, fuel - int(rnd() * 3)) if fuel and burns else 0
                         for burns in self.burns]
        for y in range(self.height - 2, -1, -1):
            below = self.heat[y + 1]
            row = [0] * width
            for x, value in enumerate(below):
                if value:
                    target = min(width - 1, max(0, x + int(rnd() * 3) - 1))
                    row[target] = max(0, value - int(rnd() * 4))
            self.heat[y] = row

    def flame_height(self, cells=1):
        """How many rows from the bottom up have at least `cells` burning
        cells. With cells=1 a single stray wisp counts; a few more measures
        the body of the flame."""
        for y, row in enumerate(self.heat):
            if sum(1 for value in row if value) >= cells:
                return self.height - y
        return 0

    def rgba(self):
        """The grid as RGBA bytes, top row first, ready for an image."""
        out = bytearray()
        bottom = self.height - 1
        for y, row in enumerate(self.heat):
            blue = self._blue[bottom - y] if y >= bottom - 1 else None
            colours = self._rows[y]
            for value in row:
                out += blue if (blue is not None and value) else colours[value]
        return bytes(out)
