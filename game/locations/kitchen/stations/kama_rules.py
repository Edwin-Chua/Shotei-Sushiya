"""The rules of the kama, kept apart from the drawing so they can be tested.

Three small models, one per step:
    WaterGauge      pouring water up to one knuckle above the rice
    HeatRhyme       following "choro-choro, pappa" on the gas knob
    RestTemptation  leaving the lid on while the rice rests

Pure Python, no arcade import.
"""

# -- pouring -------------------------------------------------------------------
POUR_RATE = 25.0        # gauge % per second while pouring
WATER_TARGET = 62.0     # the knuckle mark
WATER_PERFECT = 3.0     # within this of the mark: 3 stars
WATER_GREAT = 8.0       # within this: 2 stars


def water_stars(level):
    off = abs(level - WATER_TARGET)
    if off <= WATER_PERFECT:
        return 3
    if off <= WATER_GREAT:
        return 2
    return 1


class WaterGauge:
    """The water level, 0-100. It rises while pouring and stops itself when
    the pot is full."""

    def __init__(self):
        self.level = 0.0
        self.pouring = False

    @property
    def full(self):
        return self.level >= 100.0

    def update(self, dt):
        if self.pouring:
            self.level = min(100.0, self.level + POUR_RATE * dt)
            if self.full:
                self.pouring = False

    def score(self):
        return water_stars(self.level)


# -- heating -------------------------------------------------------------------
# The rhyme as a timeline: (start s, end s, lowest flame, highest flame,
# romaji, English).
RHYME = (
    (0.0, 6.0, 0.15, 0.40, "Hajime choro-choro", "Start with a gentle flame"),
    (6.0, 15.0, 0.70, 0.95, "Naka pappa", "Then let it roar"),
    (15.0, 20.0, 0.00, 0.05, "Akago naitemo futa toruna",
     "Even if the baby cries, never lift the lid"),
)
RHYME_SECONDS = RHYME[-1][1]
GENTLE, ROAR, OFF = 0, 1, 2

BOIL_LAG = 0.6              # how quickly the pot follows the flame
BOIL_OVER_SECONDS = 2.0     # this long too hot and the pot boils over
ROAR_TOO_HIGH = 0.95        # flame above this in the roar phase is too much
GENTLE_TOO_HOT = 0.6        # boil above this in the gentle phase is too much


def heat_stars(fraction, boiled_over=False):
    """Stars for the share of the time the flame was in its band. Boiling
    over costs the third star."""
    if fraction >= 0.80:
        stars = 3
    elif fraction >= 0.55:
        stars = 2
    else:
        stars = 1
    return min(stars, 2) if boiled_over else stars


class HeatRhyme:
    """Twenty seconds of following the rhyme on the gas knob.

    `boil` follows the flame slowly (a first-order lag), so the pot takes a
    while to come up to the boil and a while to calm down. Everything the
    pot does - steam, lid rattle, heat haze, the boil sound - reads `boil`."""

    def __init__(self):
        self.time = 0.0
        self.flame = 0.0
        self.boil = 0.0
        self.in_band = 0.0          # seconds the flame spent in its band
        self.too_high = 0.0         # seconds over the top in the roar phase
        self.too_hot = 0.0          # seconds boiling hard in the gentle phase
        self.boiled_over = False

    @property
    def done(self):
        return self.time >= RHYME_SECONDS

    @property
    def phase(self):
        for index, (start, end, *_rest) in enumerate(RHYME):
            if self.time < end:
                return index
        return OFF

    @property
    def band(self):
        return RHYME[self.phase][2:4]

    @property
    def line(self):
        """The rhyme line for now: (romaji, English)."""
        return RHYME[self.phase][4:6]

    def update(self, dt, flame):
        """Move on by dt with the knob at `flame`. True on the frame the pot
        boils over."""
        if self.done:
            return False
        dt = min(dt, RHYME_SECONDS - self.time)
        self.flame = min(max(flame, 0.0), 1.0)
        self.boil += (self.flame - self.boil) * BOIL_LAG * dt
        low, high = self.band
        if low <= self.flame <= high:
            self.in_band += dt
        if self.phase == ROAR and self.flame > ROAR_TOO_HIGH:
            self.too_high += dt
        if self.phase == GENTLE and self.boil > GENTLE_TOO_HOT:
            self.too_hot += dt
        self.time += dt
        if not self.boiled_over and (self.too_high >= BOIL_OVER_SECONDS
                                     or self.too_hot >= BOIL_OVER_SECONDS):
            self.boiled_over = True
            return True
        return False

    @property
    def fraction(self):
        return self.in_band / RHYME_SECONDS

    def score(self):
        return heat_stars(self.fraction, self.boiled_over)


# -- resting -------------------------------------------------------------------
REST_SECONDS = 8.0
BAIT_TIMES = (2.5, 5.5)     # when the lid rattles and someone tempts you
PROMPT_SECONDS = 1.5        # how long "[E] Lift lid?" flashes after each


class RestTemptation:
    """Eight seconds of not lifting the lid."""

    def __init__(self):
        self.time = 0.0
        self.lifted = False

    @property
    def done(self):
        return self.lifted or self.time >= REST_SECONDS

    @property
    def left(self):
        return max(0.0, REST_SECONDS - self.time)

    def update(self, dt):
        """Move on by dt. Returns the baits (1 or 2) that fall in this step."""
        if self.done:
            return []
        before = self.time
        self.time = min(REST_SECONDS, self.time + dt)
        return [number for number, at in enumerate(BAIT_TIMES, start=1)
                if before < at <= self.time]

    def lift(self):
        if not self.done:
            self.lifted = True

    @property
    def tempting(self):
        """Whether "[E] Lift lid?" is showing right now."""
        return any(at <= self.time < at + PROMPT_SECONDS for at in BAIT_TIMES)

    def score(self):
        return 1 if self.lifted else 3
