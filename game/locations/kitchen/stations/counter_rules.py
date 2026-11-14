"""The rules of slicing, kept apart from the drawing so they can be tested.

    CutLine            one line to cut along
    evaluate_swipe     how well a stroke followed a line
    match_line         which line a stroke was meant for
    make_fillet_lines  the cuts that turn a whole fish into a block
    make_lines         the lines across a block, into slices
    SliceScore         the grades, the misses, the stars and the Knife Master badge
    ApproachRing       a ring closing on a rice ball: press as it touches
    MouldScore         the six presses of the moulding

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
# Where a whole fish (head on the left) is cut into a block, as shares of its
# length: behind the head, before the tail, and how far those cuts lean.
HEAD_CUT = 0.24
TAIL_CUT = 0.84
FILLET_LEAN = 10.0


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

    @property
    def upright(self):
        """More up-and-down than across: a cut that splits a piece in two
        side by side."""
        return abs(self.end[1] - self.start[1]) > abs(self.end[0] - self.start[0])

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


def make_fillet_lines(fish):
    """The cuts that turn a whole fish (left, bottom, right, top; head on the
    left) into a block: off with the head, off with the tail, then one long
    cut along its back between them. The first two stand nearly upright and
    run OVERHANG px past the fish; the last lies flat."""
    left, bottom, right, top = fish
    middle_y = (bottom + top) / 2
    reach = (top - bottom) / 2 + OVERHANG
    lean = math.tan(math.radians(FILLET_LEAN)) * reach
    lines = []
    for share, sign in ((HEAD_CUT, 1), (TAIL_CUT, -1)):
        x = left + (right - left) * share
        lines.append(CutLine((x - sign * lean, middle_y - reach), (x + sign * lean, middle_y + reach)))
    start = left + (right - left) * (HEAD_CUT + 0.04)
    end = left + (right - left) * (TAIL_CUT - 0.04)
    lines.append(CutLine((start, middle_y), (end, middle_y)))
    return lines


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


# -- moulding -------------------------------------------------------------------
RING_SECONDS = (1.2, 1.0, 0.85)     # how long each piece's rings take to close
# Seconds off the beat for each grade, best first: (limit, stars).
PRESS_WINDOWS = ((0.06, 3), (0.13, 2))
LATE_LIMIT = 0.2                    # no press this long after the beat: it scores Good


class ApproachRing:
    """A ring closing onto a rice ball from `start`; it touches the ball
    `seconds` later. Times are on the step's own clock."""

    def __init__(self, seconds, start=0.0):
        self.seconds = seconds
        self.start = start
        self.beat = start + seconds

    def closed(self, now):
        """How far the ring has closed, 0 at the start, 1 on the beat."""
        return (now - self.start) / self.seconds

    def judge(self, press_time):
        """Stars for a press at `press_time`: early or late alike."""
        off = abs(press_time - self.beat)
        for limit, stars in PRESS_WINDOWS:
            if off <= limit + 1e-9:     # a press right on the edge counts
                return stars
        return 1

    def expired(self, now):
        """No press came in time: the ring scores Good on its own."""
        return now > self.beat + LATE_LIMIT


class MouldScore:
    """Two presses for each of the three pieces."""

    def __init__(self):
        self.presses = []

    def press(self, stars):
        self.presses.append(stars)

    def stars(self):
        if not self.presses:
            return 1
        return round_half_up(sum(self.presses) / len(self.presses))
