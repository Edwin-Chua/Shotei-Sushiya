"""Where the evening has got to, and what is left in the pantry.

The cooking order: rice first (kama, then hangiri), then the three dishes in
any order, then serving, the feast and the scorecard.

Pure Python, no arcade import.
"""

from game.locations.kitchen import scoring

INTRO = "intro"
RICE_KAMA = "rice_kama"
RICE_HANGIRI = "rice_hangiri"
DISHES = "dishes"
SERVE = "serve"
FEAST = "feast"
SCORECARD = "scorecard"

DISH_OF_STATION = {station: dish for dish, station in scoring.DISH_STATIONS.items()}
DISH_NAMES = {"nigiri": "Nigiri Sushi", "gyudon": "Gyudon", "fried_rice": "Golden Fried Rice"}
SHORT_NAMES = {"nigiri": "Nigiri", "gyudon": "Gyudon", "fried_rice": "Fried Rice"}

# Enough of each ingredient for one full feast: the same kinds and amounts
# as the ingredient checklist (game/shared/journal/documents.py). The kitchen
# counts the fish and the vegetables by kind, not by the combined
# sushi_fish and vegetables counts.
PANTRY_MINIMUMS = {
    "processed_rice": 1,
    "salmon": 1,
    "red_tuna": 1,
    "white_tuna": 1,
    "beef": 1,
    "eggs": 2,
    "carrot": 1,
    "onion": 1,
    "corn": 1,
}
# What each station uses up, and the dish it puts in the inventory. "slice"
# is the counter's first step: it turns one of each fish into sashimi slices,
# which the rest of the counter visit then makes into the nigiri.
USES = {
    "kama": {"processed_rice": 1},
    "slice": {"salmon": 1, "red_tuna": 1, "white_tuna": 1},
    "stove_gyudon": {"beef": 1, "eggs": 1},
    "stove_fried": {"eggs": 1, "carrot": 1, "onion": 1, "corn": 1},
}
MAKES = {"counter": "dish_nigiri_sushi", "stove_gyudon": "dish_gyudon",
         "stove_fried": "dish_fried_rice"}
# Every station's steps, by id: the presenter's shortcuts record a result
# for each, so the badges can be earned on a skipped evening too.
STATION_STEPS = {
    "kama": ("kama_pour", "kama_heat", "kama_rest"),
    "hangiri": ("hangiri_split", "hangiri_season"),
    "counter": ("counter_slice", "counter_mould"),
    "stove_gyudon": ("gyudon_sear", "gyudon_egg", "gyudon_slide"),
    "stove_fried": ("fried_add", "fried_toss"),
}


class KitchenProgress:
    """The stage of the evening and every station's results."""

    def __init__(self, stage=RICE_KAMA):
        self.stage = stage
        self.results = {}       # station id -> [StepResult]
        self.tray_taken = False     # the feast picked up from the pass

    # -- stations ------------------------------------------------------------
    def available_stations(self):
        if self.stage == RICE_KAMA:
            return ["kama"]
        if self.stage == RICE_HANGIRI:
            return ["hangiri"]
        if self.stage == DISHES:
            return [s for s in DISH_OF_STATION if s not in self.results]
        return []

    def is_done(self, station):
        return station in self.results

    @property
    def cooking_started(self):
        """Whether any station has been finished: from then on the kitchen's
        door stays shut until the meal is over."""
        return bool(self.results)

    def complete_station(self, station, results):
        """Record a finished visit and move the evening on. Returns the stage."""
        self.results[station] = list(results)
        if self.stage == RICE_KAMA and station == "kama":
            self.stage = RICE_HANGIRI
        elif self.stage == RICE_HANGIRI and station == "hangiri":
            self.stage = DISHES
        elif self.stage == DISHES and all(s in self.results for s in DISH_OF_STATION):
            self.stage = SERVE
        return self.stage

    def start_feast(self):
        if self.stage == SERVE:
            self.stage = FEAST

    def show_scorecard(self):
        if self.stage == FEAST:
            self.stage = SCORECARD

    # -- what the HUD shows ----------------------------------------------------
    @property
    def rice_ready(self):
        return "hangiri" in self.results

    def rice_portions(self):
        """(sushi rice left, plain rice portions left)."""
        if not self.rice_ready:
            return False, 0
        plain = 2 - sum(1 for s in ("stove_gyudon", "stove_fried") if s in self.results)
        return "counter" not in self.results, plain

    def dish_done(self, dish):
        return scoring.DISH_STATIONS[dish] in self.results

    def dish_stars(self, dish):
        return scoring.dish_stars(dish, self.results)

    def objective(self):
        if self.stage == RICE_KAMA:
            return "Cook the rice in the kama (Rice Station)"
        if self.stage == RICE_HANGIRI:
            return "Season and cool the rice (Rice Station)"
        if self.stage == DISHES:
            left = [SHORT_NAMES[d] for d in scoring.DISHES if not self.dish_done(d)]
            return "Cook the dishes: " + ", ".join(left)
        if self.stage == SERVE:
            if self.tray_taken:
                return "Serve the feast at the table"
            return "Pick up the feast at the pass"
        return ""


class Pantry:
    """The ingredients, kept in the shared GameState's inventory."""

    def __init__(self, state):
        self.inventory = state.inventory

    def top_up(self):
        """Raise every ingredient to its minimum. Returns {field: amount added}.

        The game itself never calls this (the ingredients come from the
        islands); the developer launcher and the tests do."""
        added = {}
        for field, minimum in PANTRY_MINIMUMS.items():
            have = getattr(self.inventory, field)
            if have < minimum:
                setattr(self.inventory, field, minimum)
                added[field] = minimum - have
        return added

    def consume(self, station):
        """Use up a station's ingredients and add the dish it made."""
        for field, amount in USES.get(station, {}).items():
            setattr(self.inventory, field, max(0, getattr(self.inventory, field) - amount))
        if station == "hangiri":
            self.inventory.hangiri_cooled_rice = True
        if station == "slice":
            self.inventory.sashimi_slices = 3
        if station == "counter":
            self.inventory.sashimi_slices = 0
        if station in MAKES:
            field = MAKES[station]
            setattr(self.inventory, field, getattr(self.inventory, field) + 1)

    def reset_for_replay(self):
        """Clear the cooked dishes and refill the pantry for another go.

        Not used by the game, which is played once through; kept for
        developers."""
        for field in MAKES.values():
            setattr(self.inventory, field, 0)
        self.inventory.hangiri_cooled_rice = False
        self.inventory.sashimi_slices = 0
        return self.top_up()
