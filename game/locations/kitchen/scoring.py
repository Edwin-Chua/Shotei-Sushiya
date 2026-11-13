"""How well a cooking step went.

Pure Python, no arcade import.
"""

from dataclasses import dataclass, field

# What each star count is called when it pops up on screen.
GRADES = {1: "Good", 2: "Great", 3: "Perfect"}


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
