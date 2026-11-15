"""The gyudon's rules: searing the beef, cracking the egg and tipping the
pan into the bowl.

Pure Python, no arcade import, so they can be tested on their own.
"""

from game.locations.kitchen.scoring import round_half_up

# -- searing the beef -------------------------------------------------------------
BROWN_RATE = 0.22           # doneness gained each second, until the flip
# Doneness at the flip: (lowest, highest, stars), best first. The gold zone
# gets three stars; just either side of it, two.
FLIP_WINDOWS = ((0.70, 0.88, 3), (0.55, 0.95, 2))
CHAR_AT = 1.0               # left this long, a slice chars and flips itself
SECOND_SIDE_SECONDS = 2.0   # the other side cooking after the flip

# The colour a slice's picture is multiplied by: raw, browned by BROWNED_AT,
# and charred.
RAW = (255, 255, 255)
BROWNED = (150, 95, 70)
CHARRED = (60, 40, 35)
BROWNED_AT = 0.85


def _mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def flip_stars(doneness):
    """Stars for a flip at this doneness."""
    for low, high, stars in FLIP_WINDOWS:
        if low - 1e-9 <= doneness <= high + 1e-9:   # a flip right on the edge counts
            return stars
    return 1


def browning(doneness):
    """The tint of a side cooked to this doneness: browner up to BROWNED_AT,
    then darker towards charred."""
    if doneness <= BROWNED_AT:
        return _mix(RAW, BROWNED, max(0.0, doneness) / BROWNED_AT)
    return _mix(BROWNED, CHARRED, min(1.0, (doneness - BROWNED_AT) / (CHAR_AT - BROWNED_AT)))


class BeefSlice:
    """One slice of beef in the pan, from the moment it lands."""

    def __init__(self):
        self.doneness = 0.0     # the side on the pan: 0 raw, 1 charred
        self.flipped = False
        self.charred = False
        self.stars = 0          # the flip's stars, once flipped
        self.since_flip = 0.0

    def update(self, dt):
        """Cook for dt seconds. True the moment the slice chars: it flips
        itself and scores Good."""
        if self.flipped:
            self.since_flip += dt
            return False
        self.doneness = min(CHAR_AT, self.doneness + BROWN_RATE * dt)
        if self.doneness >= CHAR_AT - 1e-9:
            self.charred = True
            self._turn(1)
            return True
        return False

    def flip(self):
        """Flip it now. Returns its stars, or None if it was flipped already."""
        if self.flipped:
            return None
        return self._turn(flip_stars(self.doneness))

    def _turn(self, stars):
        self.flipped, self.stars, self.since_flip = True, stars, 0.0
        return stars

    @property
    def done(self):
        """Both sides cooked: the second side has had its time."""
        return self.flipped and self.since_flip >= SECOND_SIDE_SECONDS - 1e-9


def sear_stars(slices):
    """The sear's stars: the flips' stars averaged, halves rounding up."""
    flips = [piece.stars for piece in slices if piece.flipped]
    return round_half_up(sum(flips) / len(flips)) if flips else 1


# -- cracking the egg ----------------------------------------------------------------
NEEDLE_PERIOD = 1.1         # seconds for the needle to sweep there and back
# How far off the middle of the bar (which runs from -1 to 1) the needle may
# be: (limit, stars), best first.
NEEDLE_WINDOWS = ((0.08, 3), (0.20, 2))


class Needle:
    """A needle sweeping across a bar at a steady speed: from the left end
    (-1) to the right end (1) and back, starting at `start`. Times are on
    the step's own clock."""

    def __init__(self, period=NEEDLE_PERIOD, start=0.0):
        self.period = period
        self.start = start

    def offset(self, now):
        """Where the needle is at `now`, -1 to 1."""
        phase = ((now - self.start) / self.period) % 1.0
        return 4 * phase - 1 if phase < 0.5 else 3 - 4 * phase

    def judge(self, now):
        """Stars for a press at `now`."""
        off = abs(self.offset(now))
        for limit, stars in NEEDLE_WINDOWS:
            if off <= limit + 1e-9:
                return stars
        return 1


# -- tipping the pan into the bowl -----------------------------------------------------
TILT_SECONDS = 1.6          # held over the bowl, the pan tips from level to full
# The tilt when the pan is let go: (lowest, highest, stars), best first.
TILT_WINDOWS = ((0.55, 0.75, 3), (0.40, 0.90, 2))
SPLASH_ABOVE = 0.90         # tipped further than this, the sauce splashes


class Tilt:
    """How far the pan is tipped: 0 level, 1 right over."""

    def __init__(self):
        self.amount = 0.0
        self.held = False       # over the bowl with the mouse held

    def update(self, dt):
        """Tip further while held; level out again, twice as fast, when not."""
        change = dt / TILT_SECONDS
        if self.held:
            self.amount = min(1.0, self.amount + change)
        else:
            self.amount = max(0.0, self.amount - 2 * change)

    def judge(self):
        """Stars for letting go at this tilt."""
        for low, high, stars in TILT_WINDOWS:
            if low - 1e-9 <= self.amount <= high + 1e-9:
                return stars
        return 1

    @property
    def splash(self):
        return self.amount > SPLASH_ABOVE
