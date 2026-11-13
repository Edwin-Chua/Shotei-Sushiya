"""The particle sprites, drawn pixel by pixel.

Each particle is a 16x16 cell of pixel art: steam puffs, smoke, sparks,
droplets, rice grains, petals, a heart, glints, a dice cube, foam bubbles
and a dust mote. tools/make_kitchen_fx_textures.py saves them as
assets/effects/kitchen/particles.png. The game loads that sheet, or draws the
cells here if the sheet is missing.

Pure Python, no arcade or Pillow, so the tool runs anywhere.
"""

CELL = 16
CLEAR = (0, 0, 0, 0)

# Colours. Mostly white or grey: the game tints each particle when it spawns
# (white steam, black smoke, orange sparks...), so one drawing serves many.
WHITE = (250, 248, 242, 255)
CREAM_SOFT = (246, 240, 228, 150)
GREY = (196, 190, 184, 255)
GREY_SOFT = (176, 170, 164, 140)
OUTLINE = (120, 110, 100, 255)
YELLOW = (255, 236, 150, 255)
ORANGE = (255, 170, 70, 255)
PINK = (250, 178, 196, 255)
PINK_DARK = (214, 120, 150, 255)
RED = (226, 66, 84, 255)
RED_DARK = (150, 34, 52, 255)


def _blank():
    return [[CLEAR] * CELL for _ in range(CELL)]


def _put(cell, x, y, colour):
    if 0 <= x < CELL and 0 <= y < CELL:
        cell[y][x] = colour


def _disc(cell, cx, cy, radius, colour, rim=None):
    """A filled circle; `rim` colours its outermost ring for a soft edge."""
    for y in range(CELL):
        for x in range(CELL):
            d = (x - cx) ** 2 + (y - cy) ** 2
            if d <= radius * radius:
                edge = d > (radius - 1) ** 2
                _put(cell, x, y, rim if (rim and edge) else colour)


def _puff(radius, colour, rim, lumps):
    """A cloud: a few overlapping discs around the middle, with a soft rim
    only around the outside of the whole cloud."""
    inside = set()
    for dx, dy, scale in lumps:
        cx, cy, r = 7.5 + dx * radius, 7.5 + dy * radius, radius * scale
        inside |= {(x, y) for y in range(CELL) for x in range(CELL)
                   if (x - cx) ** 2 + (y - cy) ** 2 <= r * r}
    cell = _blank()
    for x, y in inside:
        edge = any((x + dx, y + dy) not in inside
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        _put(cell, x, y, rim if edge else colour)
    return cell


def _shape(rows, palette):
    """A small drawing given as text rows, centred in the cell."""
    cell = _blank()
    top = (CELL - len(rows)) // 2
    left = (CELL - len(rows[0])) // 2
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key != ".":
                _put(cell, left + x, top + y, palette[key])
    return cell


STEAM_LUMPS = ((0, 0, 1.0), (-0.45, 0.25, 0.7), (0.45, 0.2, 0.75), (0.1, -0.4, 0.65))
SMOKE_LUMPS = ((0, 0, 1.0), (-0.5, -0.1, 0.8), (0.5, 0.15, 0.7), (-0.1, 0.5, 0.7))


def _cells():
    cells = {}
    for index, radius in enumerate((2.5, 3.5, 4.5, 5.5)):
        cells[f"steam_{index}"] = _puff(radius, WHITE, CREAM_SOFT, STEAM_LUMPS)
        cells[f"smoke_{index}"] = _puff(radius, GREY, GREY_SOFT, SMOKE_LUMPS)
    spark = {"y": YELLOW, "o": ORANGE, "w": WHITE}
    cells["spark_0"] = _shape([".y.", "ywy", ".y."], spark)
    cells["spark_1"] = _shape(["..o..", "..y..", "oywyo", "..y..", "..o.."], spark)
    cells["spark_2"] = _shape(["y...y", ".y.y.", "..w..", ".y.y.", "y...y"], spark)
    drop = {"w": WHITE, "s": CREAM_SOFT}
    cells["droplet_0"] = _shape([".w.", "www", "www", ".s."], drop)
    cells["droplet_1"] = _shape([".w.", "wsw", ".s."], drop)
    grain = {"w": WHITE, "o": OUTLINE}
    cells["grain_0"] = _shape([".oo.", "owwo", ".oo."], grain)
    cells["grain_1"] = _shape([".o.", "owo", "owo", ".o."], grain)
    petal = {"p": PINK, "d": PINK_DARK}
    cells["petal_0"] = _shape([".pp.", "pppd", ".pd."], petal)
    cells["petal_1"] = _shape(["pp.", "ppd", ".dd"], petal)
    cells["heart_0"] = _shape([".rr.rr.", "rwrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...d..."],
                              {"r": RED, "w": WHITE, "d": RED_DARK})
    glint = {"w": WHITE, "y": YELLOW}
    cells["glint_0"] = _shape(["...w...", "...w...", "..ywy..", "wwwwwww", "..ywy..",
                               "...w...", "...w..."], glint)
    cells["glint_1"] = _shape(["..w..", "..w..", "wwwww", "..w..", "..w.."], glint)
    cells["cube_0"] = _shape(["www", "wwg", "wgg"], {"w": WHITE, "g": GREY})
    foam = {"w": WHITE, "s": CREAM_SOFT}
    cells["foam_0"] = _shape([".ww.", "w..w", "w..w", ".ww."], foam)
    cells["foam_1"] = _shape([".w.", "wsw", ".w."], foam)
    cells["mote_0"] = _shape(["ww", "ws"], {"w": WHITE, "s": CREAM_SOFT})
    return cells


CELLS = _cells()
NAMES = tuple(CELLS)
COLUMNS = 8


def sheet_size():
    rows = (len(NAMES) + COLUMNS - 1) // COLUMNS
    return COLUMNS * CELL, rows * CELL


def cell_origin(name):
    """Top-left pixel of a cell in the sheet."""
    index = NAMES.index(name)
    return (index % COLUMNS) * CELL, (index // COLUMNS) * CELL


def sheet_rows():
    """The whole sheet as rows of RGBA tuples."""
    width, height = sheet_size()
    rows = [[CLEAR] * width for _ in range(height)]
    for name, cell in CELLS.items():
        left, top = cell_origin(name)
        for y in range(CELL):
            rows[top + y][left:left + CELL] = cell[y]
    return rows
