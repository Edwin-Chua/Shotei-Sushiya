"""Kitchen scoring, cooking order and pantry - no window needed."""

import unittest

from game.app.session import GameState
from game.locations.kitchen import progress as pr
from game.locations.kitchen import scoring
from game.locations.kitchen.scoring import StepResult


def results(station, *stars, step="step"):
    return [StepResult(station, f"{step}{i}", s) for i, s in enumerate(stars)]


class ScoringTests(unittest.TestCase):
    def test_round_half_up(self):
        self.assertEqual(scoring.round_half_up(2.5), 3)
        self.assertEqual(scoring.round_half_up(1.49), 1)

    def test_rice_counts_towards_every_dish(self):
        all_results = {
            "kama": results("kama", 3, 3, 3),
            "hangiri": results("hangiri", 3, 3),
            "counter": results("counter", 1, 2),        # (3 + 1 + 2) / 3 = 2
            "stove_gyudon": results("stove_gyudon", 1, 1, 1),   # 6 / 4 = 1.5 -> 2
        }
        self.assertEqual(scoring.rice_quality(all_results), 3)
        self.assertEqual(scoring.dish_stars("nigiri", all_results), 2)
        self.assertEqual(scoring.dish_stars("gyudon", all_results), 2)
        self.assertEqual(scoring.dish_stars("fried_rice", all_results), 0)
        self.assertEqual(scoring.happiness(all_results), 4)

    def test_rank_boundaries(self):
        self.assertEqual(scoring.feast_rank(9)[0], "legendary")
        self.assertEqual(scoring.feast_rank(8)[0], "delicious")
        self.assertEqual(scoring.feast_rank(7)[0], "delicious")
        self.assertEqual(scoring.feast_rank(6)[0], "hearty")
        self.assertEqual(scoring.feast_rank(5)[0], "hearty")
        self.assertEqual(scoring.feast_rank(4)[0], "humble")

    def test_badges(self):
        all_results = {
            "kama": [StepResult("kama", "kama_heat", 3), StepResult("kama", "kama_rest", 3)],
            "counter": [StepResult("counter", "counter_slice", 3, perfect=False)],
            "stove_gyudon": [StepResult("stove_gyudon", "gyudon_egg", 3, perfect=True)],
        }
        self.assertEqual(scoring.badges(all_results), ["choro_choro_pappa", "sunny_side_up"])
        all_results["kama"][1] = StepResult("kama", "kama_rest", 1)    # peeked
        self.assertEqual(scoring.badges(all_results), ["sunny_side_up"])


class ProgressTests(unittest.TestCase):
    def test_rice_first_then_dishes_in_any_order_then_serving(self):
        progress = pr.KitchenProgress()
        self.assertEqual(progress.available_stations(), ["kama"])
        progress.complete_station("kama", results("kama", 3))
        self.assertEqual(progress.available_stations(), ["hangiri"])
        progress.complete_station("hangiri", results("hangiri", 3))
        self.assertEqual(progress.stage, pr.DISHES)
        self.assertTrue(progress.rice_ready)
        self.assertEqual(progress.rice_portions(), (True, 2))
        progress.complete_station("stove_fried", results("stove_fried", 2))
        self.assertEqual(progress.available_stations(), ["counter", "stove_gyudon"])
        self.assertEqual(progress.objective(), "Cook the dishes: Nigiri, Gyudon")
        self.assertEqual(progress.rice_portions(), (True, 1))
        progress.complete_station("counter", results("counter", 2))
        progress.complete_station("stove_gyudon", results("stove_gyudon", 2))
        self.assertEqual(progress.stage, pr.SERVE)
        self.assertEqual(progress.available_stations(), [])
        self.assertEqual(progress.objective(), "Pick up the feast at the pass")

    def test_cooking_starts_with_the_first_station(self):
        progress = pr.KitchenProgress()
        self.assertFalse(progress.cooking_started)
        progress.complete_station("kama", results("kama", 3))
        self.assertTrue(progress.cooking_started)

    def test_serving_asks_for_the_tray_first(self):
        progress = pr.KitchenProgress(stage=pr.SERVE)
        self.assertEqual(progress.objective(), "Pick up the feast at the pass")
        progress.tray_taken = True
        self.assertEqual(progress.objective(), "Serve the feast at the table")
        progress.start_feast()
        progress.show_scorecard()
        self.assertEqual(progress.stage, pr.SCORECARD)

    def test_a_skipped_evening_earns_every_badge(self):
        everything = {station: [StepResult(station, step, 3, True) for step in steps]
                      for station, steps in pr.STATION_STEPS.items()}
        self.assertEqual(scoring.badges(everything), list(scoring.BADGES))
        self.assertEqual(scoring.happiness(everything), 9)
        self.assertEqual(scoring.feast_rank(9), ("legendary", "Legendary Feast"))

    def test_a_dish_station_does_nothing_before_the_rice(self):
        progress = pr.KitchenProgress()
        self.assertNotIn("counter", progress.available_stations())


class PantryTests(unittest.TestCase):
    def test_top_up_fills_the_real_inventory(self):
        state = GameState()
        state.inventory.eggs = 1
        added = pr.Pantry(state).top_up()
        inv = state.inventory
        self.assertEqual(inv.eggs, 2)
        self.assertEqual((inv.salmon, inv.red_tuna, inv.white_tuna), (1, 1, 1))
        self.assertEqual((inv.carrot, inv.onion, inv.corn), (1, 1, 1))
        self.assertEqual(added["eggs"], 1)
        self.assertEqual(pr.Pantry(state).top_up(), {})

    def test_slicing_turns_the_fish_into_sashimi(self):
        state = GameState()
        pantry = pr.Pantry(state)
        pantry.top_up()
        inv = state.inventory
        inv.sushi_fish = 5                  # the combined count is the islands' own
        pantry.consume("slice")             # one of each fish into slices
        self.assertEqual((inv.salmon, inv.red_tuna, inv.white_tuna, inv.sashimi_slices),
                         (0, 0, 0, 3))
        self.assertEqual((inv.dish_nigiri_sushi, inv.sushi_fish), (0, 5))
        pantry.consume("counter")       # the moulding makes the slices into nigiri
        self.assertEqual((inv.sashimi_slices, inv.dish_nigiri_sushi), (0, 1))

    def test_a_full_evening_uses_everything_and_makes_three_dishes(self):
        state = GameState()
        pantry = pr.Pantry(state)
        pantry.top_up()
        for station in ("kama", "hangiri", "slice", "counter", "stove_gyudon", "stove_fried"):
            pantry.consume(station)
        inv = state.inventory
        self.assertEqual((inv.processed_rice, inv.beef, inv.eggs), (0, 0, 0))
        self.assertEqual((inv.salmon, inv.red_tuna, inv.white_tuna) + (inv.carrot, inv.onion, inv.corn), (0,) * 6)
        self.assertTrue(inv.hangiri_cooled_rice)
        self.assertEqual((inv.dish_nigiri_sushi, inv.dish_gyudon, inv.dish_fried_rice), (1, 1, 1))
        pantry.reset_for_replay()
        self.assertEqual((inv.dish_nigiri_sushi, inv.eggs, inv.hangiri_cooled_rice), (0, 2, False))


if __name__ == "__main__":
    unittest.main()
