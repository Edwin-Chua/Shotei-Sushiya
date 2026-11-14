"""The fried rice's rules: adding the ingredients in order, and scoring the
toss. The toss's timing lives in rhythm.py.

Pure Python, no arcade import, so they can be tested on their own.
"""

# -- adding the ingredients -------------------------------------------------------
# What goes in, in order. The vegetables go in last, in any order.
GROUPS = ("oil", "egg", "rice", "vegetables")
GROUP_OF = {"oil": "oil", "egg": "egg", "rice": "rice",
            "carrot": "vegetables", "onion": "vegetables", "corn": "vegetables"}
ITEMS = tuple(GROUP_OF)


class AddOrder:
    """The ingredients added so far and the mistakes made."""

    def __init__(self):
        self.added = []
        self.mistakes = 0

    @property
    def wanted(self):
        """The group to add next, or None once everything is in."""
        for group in GROUPS:
            if any(GROUP_OF[item] == group and item not in self.added for item in ITEMS):
                return group
        return None

    @property
    def done(self):
        return self.wanted is None

    def drop(self, item):
        """Drop an ingredient in the pan. True if it was the right one now;
        a wrong one bounces back and counts as a mistake."""
        if item not in self.added and GROUP_OF[item] == self.wanted:
            self.added.append(item)
            return True
        self.mistakes += 1
        return False

    def score(self):
        """No mistakes is 3 stars, one is 2, more is 1."""
        return 3 if self.mistakes == 0 else 2 if self.mistakes == 1 else 1


# -- the toss -------------------------------------------------------------------------
# How golden each beat turns the rice, by its value (Perfect 3 to Miss 0); a
# whole toss of Perfects makes it fully golden.
GOLDEN_SHARE = {3: 1.0, 2: 0.8, 1: 0.6, 0: 0.0}


def golden(results, beats):
    """How golden the rice is, 0-1, from the beats judged so far."""
    return sum(GOLDEN_SHARE[value] for value in results if value is not None) / beats


def toss_stars(results):
    """The toss's stars from the mean beat value: 2.6 or more is 3 stars,
    1.8 or more is 2."""
    values = [value or 0 for value in results]
    mean = sum(values) / len(values) if values else 0.0
    if mean >= 2.6 - 1e-9:
        return 3
    return 2 if mean >= 1.8 - 1e-9 else 1

