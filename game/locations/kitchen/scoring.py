"""Stars, dish scores, the feast rank and the hidden badges.

Pure Python, no arcade import. Results are kept per station, as
{station id: [StepResult, ...]}.
"""

import math
from dataclasses import dataclass, field

# What each star count is called when it pops up on screen.
GRADES = {1: "Good", 2: "Great", 3: "Perfect"}

RICE_STATIONS = ("kama", "hangiri")
DISH_STATIONS = {"nigiri": "counter", "gyudon": "stove_gyudon", "fried_rice": "stove_fried"}
DISHES = tuple(DISH_STATIONS)

# Lowest happiness for each rank, best first. Happiness is the three dishes'
# stars added up, so it runs from 3 to 9.
RANKS = (
    (9, "legendary", "Legendary Feast"),
    (7, "delicious", "Delicious Feast"),
    (5, "hearty", "Hearty Dinner"),
    (0, "humble", "Humble Supper"),
)


@dataclass
class StepResult:
    """One finished step: which station and step, 1-3 stars, and anything
    the step wants to remember about how it went (misses, a burnt slice)."""

    station: str
    step: str
    stars: int
    perfect: bool = False
    details: dict = field(default_factory=dict)

    def __post_init__(self):
        self.stars = max(1, min(3, int(self.stars)))

    @property
    def grade(self):
        return GRADES[self.stars]


def round_half_up(value):
    """2.5 -> 3, not 2: halves round in the player's favour."""
    return int(math.floor(value + 0.5))


def _average(values):
    return round_half_up(sum(values) / len(values)) if values else 0


def rice_quality(results):
    """The rice steps' stars, averaged. 0 if the rice is not cooked yet."""
    return _average([r.stars for station in RICE_STATIONS for r in results.get(station, [])])


def dish_stars(dish, results):
    """A dish's own steps averaged together with the rice it was made with.
    0 while the dish is not made."""
    own = [r.stars for r in results.get(DISH_STATIONS[dish], [])]
    if not own:
        return 0
    rice = rice_quality(results)
    return _average(own + ([rice] if rice else []))


def happiness(results):
    return sum(dish_stars(dish, results) for dish in DISHES)


def feast_rank(score):
    """(key, display name) for a happiness score."""
    for lowest, key, name in RANKS:
        if score >= lowest:
            return key, name
    return RANKS[-1][1:]


# Badge key -> (display name, hint shown while it is still locked, rule).
# Each rule reads the step results by step id. A step marks itself perfect
# when it meets its badge's condition.
BADGES = {
    "choro_choro_pappa": ("Choro-Choro Pappa", "Follow the rhyme... and resist peeking.",
                          lambda steps: _stars(steps, "kama_heat") == 3
                          and _stars(steps, "kama_rest") == 3),
    "knife_master": ("Knife Master", "One clean pull per line.",
                     lambda steps: _perfect(steps, "counter_slice")),
    "sunny_side_up": ("Sunny Side Up", "Crack it right in the middle.",
                      lambda steps: _perfect(steps, "gyudon_egg")),
    "golden_touch": ("Golden Touch", "Never miss a beat.",
                     lambda steps: _perfect(steps, "fried_toss")),
}


def _stars(steps, step_id):
    result = steps.get(step_id)
    return result.stars if result else 0


def _perfect(steps, step_id):
    result = steps.get(step_id)
    return bool(result and result.perfect)


def badges(results):
    """The keys of every badge earned, in BADGES order."""
    steps = {r.step: r for station_results in results.values() for r in station_results}
    return [key for key, (_name, _hint, rule) in BADGES.items() if rule(steps)]
