"""Pure geometry for the kitchen.

No arcade import, so tests and tools can use it without a window.

Two y conventions meet in the kitchen, as everywhere else in the project:

  y UP    Arcade's own coordinates, for anything the game moves: the
          player's feet, spawn points, stand spots.
  y DOWN  rows of a picture, for anything read off the painting: the floor
          outline, furniture footprints, depth pieces.

Both are canvas pixels on the fixed 1920x1080 canvas. `flip()` converts
between them. Nothing else in the kitchen should subtract from SCREEN_HEIGHT
by hand.
"""

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH


def flip(y):
    """y UP <-> y DOWN. Its own inverse."""
    return SCREEN_HEIGHT - y


def flip_points(points):
    """A list of points with every y flipped."""
    return [(x, flip(y)) for x, y in points]


def cover_transform(reference_size):
    """(zoom, offset_x, offset_y) for a picture of `reference_size` covering
    the canvas.

    Uses exactly the arithmetic of Backdrop._outline_mask, so a point
    converted here lands on the pixel the backdrop rasterises it to."""
    width, height = reference_size
    zoom = max(SCREEN_WIDTH / width, SCREEN_HEIGHT / height)
    offset_x = (round(width * zoom) - SCREEN_WIDTH) // 2
    offset_y = (round(height * zoom) - SCREEN_HEIGHT) // 2
    return zoom, offset_x, offset_y


def image_to_canvas(points, reference_size):
    """Picture pixels (y DOWN) to canvas pixels (y DOWN)."""
    zoom, offset_x, offset_y = cover_transform(reference_size)
    return [(round(x * zoom) - offset_x, round(y * zoom) - offset_y)
            for x, y in points]


def point_in_polygon(x, y, polygon):
    """Even-odd ray cast. The point and `polygon` must use the same y
    convention."""
    inside = False
    count = len(polygon)
    for index in range(count):
        x0, y0 = polygon[index]
        x1, y1 = polygon[(index + 1) % count]
        if (y0 > y) != (y1 > y):
            crossing = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if x < crossing:
                inside = not inside
    return inside


def line_y_at(line, x):
    """The y of a polyline at `x`, held level beyond either end.

    `line` must be sorted by x. Used for depth: a piece of furniture hides
    the player when his feet are above its front line at his own x."""
    if x <= line[0][0]:
        return line[0][1]
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        if x <= x1:
            if x1 == x0:
                return max(y0, y1)
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return line[-1][1]


def foot_box(x, y, half_width, ahead, behind):
    """The five points (y UP) a pair of boots is tested at: the centre and
    four corners.

    `ahead` points towards the viewer and `behind` away from him. It is the
    same box the restaurant and farm use."""
    return ((x, y),
            (x - half_width, y - ahead), (x + half_width, y - ahead),
            (x - half_width, y + behind), (x + half_width, y + behind))
