"""The rules of slicing, kept apart from the drawing so they can be tested.

    CutLine         one line across a fish block
    evaluate_swipe  how well a stroke followed a line
    match_line      which line a stroke was meant for
    make_lines      the lines across a block
    SliceScore      the grades, the misses, the stars and the Knife Master badge

Pure Python, no arcade import.
"""

import math
from dataclasses import dataclass

from game.locations.kitchen.scoring import round_half_up

MIN_COVERAGE = 0.8      # share of the line a stroke must run along
# Mean px off the line for each grade, best first: (limit, stars, name).
GRADES = ((8.0, 3, "Perfect"), (18.0, 2, "Great"), (30.0, 1, "Good"))
OVERHANG = 12           # px the lines run past the block's top and bottom
TILT = (12.0, 18.0)     # degrees from upright
SAMPLE_STEP = 4.0       # px between the points a stroke is measured at


@dataclass
class CutLine:
    start: tuple
    end: tuple
    cut: bool = False

    @property
    def length(self):
        return math.dist(self.start, self.end)

    @property
    def middle(self):
        return ((self.start[0] + self.end[0]) / 2, (self.start[1] + self.end[1]) / 2)

    def along(self, point):
        """(how far along the line, 0 at its start and 1 at its end; px off
        the line) for a point."""
        (x0, y0), (x1, y1) = self.start, self.end
        length = self.length or 1.0
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        dx, dy = point[0] - x0, point[1] - y0
        return (dx * ux + dy * uy) / length, abs(dx * uy - dy * ux)

    def distance(self, point):
        """px from a point to the nearest point of the line."""
        t, off = self.along(point)
        if 0.0 <= t <= 1.0:
            return off
        return min(math.dist(point, self.start), math.dist(point, self.end))


def resample(points, step=SAMPLE_STEP):
    """The stroke as points `step` px apart along it, so a slow stretch of
    the stroke does not count for more than a quick one."""
    if len(points) < 2:
        return list(points)
    out = [points[0]]
    need = step
    for a, b in zip(points, points[1:]):
        segment = math.dist(a, b)
        done = 0.0
        while segment - done >= need:
            done += need
            t = done / segment
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            need = step
        need -= segment - done
    out.append(points[-1])
    return out


def stroke_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def evaluate_swipe(points, line):
    """How a stroke went along a line: (stars, grade, coverage, mean px off).

    Coverage is how much of the line the stroke spans, in either direction;
    it must reach MIN_COVERAGE. Then the stroke's mean distance from the line
    sets the grade. 0 stars is a miss."""
    path = resample(points)
    if len(path) < 2:
        return 0, "Miss", 0.0, math.inf
    measured = [line.along(point) for point in path]
    spans = [t for t, _off in measured]
    coverage = max(0.0, min(max(spans), 1.0) - max(min(spans), 0.0))
    off = sum(distance for _t, distance in measured) / len(measured)
    if coverage >= MIN_COVERAGE:
        for limit, stars, name in GRADES:
            if off <= limit:
                return stars, name, coverage, off
    return 0, "Miss", coverage, off


def match_line(points, lines):
    """The line a stroke was meant for: of `lines`, the nearest to the point
    halfway along the stroke. None if there is no line or no stroke."""
    path = resample(points, 2.0)
    if not lines or len(path) < 2:
        return None
    middle = path[len(path) // 2]
    return min(lines, key=lambda line: line.distance(middle))


def make_lines(block, count, rng):
    """`count` lines across a block (left, bottom, right, top): evenly spaced
    from 20 % to 80 % of its length, tilted 12-18 degrees from upright, one
    way then the other, and running OVERHANG px past its top and bottom."""
    left, bottom, right, top = block
    middle_y = (bottom + top) / 2
    reach = (top - bottom) / 2 + OVERHANG
    lines = []
    for index in range(count):
        share = 0.2 + 0.6 * index / (count - 1) if count > 1 else 0.5
        x = left + (right - left) * share
        lean = math.tan(math.radians(rng.uniform(*TILT))) * reach
        if index % 2:
            lean = -lean
        lines.append(CutLine((x - lean, middle_y - reach), (x + lean, middle_y + reach)))
    return lines


class SliceScore:
    """Every line's grade, and the strokes that missed."""

    def __init__(self):
        self.grades = []
        self.misses = 0

    def cut(self, stars):
        self.grades.append(stars)

    def miss(self):
        self.misses += 1

    def stars(self):
        """The grades averaged, one star off for three or more misses."""
        if not self.grades:
            return 1
        stars = round_half_up(sum(self.grades) / len(self.grades))
        if self.misses >= 3:
            stars -= 1
        return max(1, stars)

    @property
    def knife_master(self):
        """Every line Perfect, and not a single miss."""
        return bool(self.grades) and all(g == 3 for g in self.grades) and self.misses == 0
