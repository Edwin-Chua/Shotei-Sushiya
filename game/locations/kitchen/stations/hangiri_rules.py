"""The rules of the hangiri visit, kept apart from the drawing so they can be
tested.

Three small models:
    SplitCounter   scooping the cooked rice into the hangiri and the ohitsu
    VinegarGauge   seasoning the sushi rice
    FanCooling     fanning it down to skin-warm, in a steady rhythm

Pure Python, no arcade import.
"""

from game.locations.kitchen.scoring import round_half_up

# -- splitting -----------------------------------------------------------------
# Scoops for each container: sushi rice in the hangiri, plain rice in the ohitsu.
TARGETS = {"hangiri": 3, "ohitsu": 2}
SPILL_SPEED = 1600.0    # px/s: carry the paddle faster than this and the rice falls off


def is_spill(speed):
    return speed > SPILL_SPEED


class SplitCounter:
    def __init__(self):
        self.counts = {name: 0 for name in TARGETS}
        self.spills = 0

    def full(self, container):
        return self.counts[container] >= TARGETS[container]

    def drop(self, container):
        """One scoop into a container. A full one refuses it: False, and
        nothing changes."""
        if self.full(container):
            return False
        self.counts[container] += 1
        return True

    def spill(self):
        self.spills += 1

    @property
    def done(self):
        return all(self.full(name) for name in TARGETS)

    def score(self):
        if self.spills == 0:
            return 3
        return 2 if self.spills <= 2 else 1


# -- vinegar -------------------------------------------------------------------
VINEGAR_RATE = 30.0         # gauge % per second while pouring
VINEGAR_ZONE = (45.0, 60.0)
VINEGAR_NEAR = 10.0         # this close to the zone still earns 2 stars


def vinegar_stars(level):
    low, high = VINEGAR_ZONE
    if low <= level <= high:
        return 3
    if low - VINEGAR_NEAR <= level <= high + VINEGAR_NEAR:
        return 2
    return 1


class VinegarGauge:
    """The vinegar poured, 0-100. It stops rising when the gauge is full."""

    def __init__(self):
        self.level = 0.0
        self.pouring = False

    @property
    def full(self):
        return self.level >= 100.0

    def update(self, dt):
        if self.pouring:
            self.level = min(100.0, self.level + VINEGAR_RATE * dt)

    def score(self):
        return vinegar_stars(self.level)


# -- fanning -------------------------------------------------------------------
START_TEMP = 70.0       # deg C, fresh from the kama
ROOM_TEMP = 20.0        # it never cools below the room
STROKE_COOL = 1.6
FRANTIC_COOL = 3.2
FRANTIC_GAP = 0.18      # strokes closer together than this are frantic
STEADY_GAP = (0.25, 0.5)
BAND = (30.0, 38.0)     # hitohada: skin-warm
NEAR_BAND = 3.0         # this close to the band still earns 2 stars
STEADY_SHARE = 0.7      # steady strokes needed for 3 stars
FAN_SECONDS = 15.0      # the fanning ends on its own after this


class FanCooling:
    """The rice cooling under the fan.

    A stroke counts only with the other key from the one before, so the fan
    really has to swing back and forth. Frantic strokes cool twice as fast
    but dry the rice; steady ones keep it glossy."""

    def __init__(self):
        self.temp = START_TEMP
        self.time = 0.0
        self.last_key = None
        self.last_time = None
        self.strokes = 0
        self.gaps = 0           # strokes after the first, which have a gap to time
        self.steady = 0
        self.frantic = 0

    def update(self, dt):
        self.time = min(FAN_SECONDS, self.time + dt)

    @property
    def done(self):
        return self.time >= FAN_SECONDS

    def stroke(self, key):
        """A stroke of the fan with `key` ("left" or "right"). Returns
        "steady", "frantic" or "stroke", or None if it did not count."""
        if key == self.last_key or self.done:
            return None
        kind, cool = "stroke", STROKE_COOL
        if self.last_time is not None:
            gap = self.time - self.last_time
            self.gaps += 1
            if gap < FRANTIC_GAP:
                kind, cool = "frantic", FRANTIC_COOL
                self.frantic += 1
            elif STEADY_GAP[0] <= gap <= STEADY_GAP[1]:
                kind = "steady"
                self.steady += 1
        self.last_key, self.last_time = key, self.time
        self.strokes += 1
        self.temp = max(ROOM_TEMP, self.temp - cool)
        return kind

    @property
    def gloss(self):
        """The share of strokes that kept a steady rhythm, 0-1."""
        return self.steady / self.gaps if self.gaps else 0.0

    @property
    def in_band(self):
        return BAND[0] <= self.temp <= BAND[1]

    def score(self):
        if self.in_band and self.gloss >= STEADY_SHARE:
            return 3
        if BAND[0] - NEAR_BAND <= self.temp <= BAND[1] + NEAR_BAND:
            return 2
        return 1


def season_stars(vinegar, fan):
    """The season step's stars: the vinegar and the fan, averaged."""
    return round_half_up((vinegar + fan) / 2)
