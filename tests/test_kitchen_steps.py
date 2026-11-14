"""The kama's rules: water, heat and rest scoring."""

import unittest

from game.locations.kitchen.stations import kama_rules as k


def run_rhyme(flame_at, step=1 / 60):
    """Play the whole rhyme with the flame given by flame_at(time)."""
    rhyme = k.HeatRhyme()
    while not rhyme.done:
        rhyme.update(step, flame_at(rhyme.time))
    return rhyme


def follow_the_band(time):
    for start, end, low, high, *_ in k.RHYME:
        if time < end:
            return (low + high) / 2
    return 0.0


class WaterTest(unittest.TestCase):
    def test_scores_at_the_edges(self):
        self.assertEqual(k.water_stars(62), 3)
        self.assertEqual(k.water_stars(59), 3)
        self.assertEqual(k.water_stars(65), 3)
        self.assertEqual(k.water_stars(54), 2)
        self.assertEqual(k.water_stars(70), 2)
        self.assertEqual(k.water_stars(53.9), 1)
        self.assertEqual(k.water_stars(100), 1)

    def test_pouring_rises_and_stops_when_full(self):
        gauge = k.WaterGauge()
        gauge.pouring = True
        gauge.update(1.0)
        self.assertAlmostEqual(gauge.level, 25.0)
        gauge.update(10.0)
        self.assertEqual(gauge.level, 100.0)
        self.assertFalse(gauge.pouring)
        self.assertEqual(gauge.score(), 1)

    def test_not_pouring_does_nothing(self):
        gauge = k.WaterGauge()
        gauge.update(3.0)
        self.assertEqual(gauge.level, 0.0)


class HeatTest(unittest.TestCase):
    def test_band_fraction_edges(self):
        self.assertEqual(k.heat_stars(0.80), 3)
        self.assertEqual(k.heat_stars(0.79), 2)
        self.assertEqual(k.heat_stars(0.55), 2)
        self.assertEqual(k.heat_stars(0.54), 1)

    def test_boil_over_caps_at_two(self):
        self.assertEqual(k.heat_stars(0.95, boiled_over=True), 2)
        self.assertEqual(k.heat_stars(0.60, boiled_over=True), 2)
        self.assertEqual(k.heat_stars(0.10, boiled_over=True), 1)

    def test_following_the_rhyme_gets_three(self):
        rhyme = run_rhyme(follow_the_band)
        self.assertFalse(rhyme.boiled_over)
        self.assertGreater(rhyme.fraction, 0.95)
        self.assertEqual(rhyme.score(), 3)

    def test_full_flame_in_the_roar_boils_over(self):
        def roar_too_hard(time):
            return 1.0 if 6.0 <= time < 9.0 else follow_the_band(time)
        rhyme = run_rhyme(roar_too_hard)
        self.assertTrue(rhyme.boiled_over)
        self.assertGreaterEqual(rhyme.fraction, 0.80)   # would be three...
        self.assertEqual(rhyme.score(), 2)              # ...but boiled over

    def test_too_hot_while_gentle_boils_over(self):
        rhyme = run_rhyme(lambda time: 1.0 if time < 6.0 else follow_the_band(time))
        self.assertTrue(rhyme.boiled_over)

    def test_boil_lags_behind_the_flame(self):
        rhyme = k.HeatRhyme()
        rhyme.update(1.0, 1.0)
        self.assertAlmostEqual(rhyme.boil, 0.6)
        self.assertLess(rhyme.boil, rhyme.flame)

    def test_lines_follow_the_phases(self):
        rhyme = k.HeatRhyme()
        self.assertEqual(rhyme.line[0], "Hajime choro-choro")
        rhyme.time = 7.0
        self.assertEqual(rhyme.line[0], "Naka pappa")
        rhyme.time = 16.0
        self.assertEqual(rhyme.band, (0.0, 0.05))


class RestTest(unittest.TestCase):
    def test_waiting_gets_three_and_both_baits(self):
        rest = k.RestTemptation()
        baits = []
        while not rest.done:
            baits += rest.update(1 / 60)
        self.assertEqual(baits, [1, 2])
        self.assertEqual(rest.score(), 3)

    def test_lifting_early_gets_one(self):
        rest = k.RestTemptation()
        rest.update(3.0)
        rest.lift()
        self.assertTrue(rest.done)
        self.assertEqual(rest.score(), 1)
        self.assertEqual(rest.update(1.0), [])

    def test_lifting_after_the_rest_changes_nothing(self):
        rest = k.RestTemptation()
        rest.update(9.0)
        rest.lift()
        self.assertEqual(rest.score(), 3)

    def test_prompt_shows_after_each_bait(self):
        rest = k.RestTemptation()
        rest.update(2.6)
        self.assertTrue(rest.tempting)
        rest.update(1.5)
        self.assertFalse(rest.tempting)


if __name__ == "__main__":
    unittest.main()
