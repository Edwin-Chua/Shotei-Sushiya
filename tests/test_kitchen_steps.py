"""The station rules: the kama's water, heat and rest, the hangiri's split,
vinegar and fan, the counter's slicing and moulding, the gyudon's sear, egg
and tilt, and the fried rice's adding and toss scoring."""

import math
import random
import unittest

from game.locations.kitchen.stations import counter_rules as c
from game.locations.kitchen.stations import fried_rice_rules as f
from game.locations.kitchen.stations import gyudon_rules as g
from game.locations.kitchen.stations import hangiri_rules as h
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


def fan_strokes(fan, count, gap, first="left"):
    """`count` strokes, alternating keys, `gap` seconds apart."""
    key = first
    for index in range(count):
        if index:
            fan.update(gap)
        fan.stroke(key)
        key = "right" if key == "left" else "left"


class SplitTest(unittest.TestCase):
    def test_spill_only_above_the_threshold(self):
        self.assertFalse(h.is_spill(1600))
        self.assertTrue(h.is_spill(1601))

    def test_full_container_refuses(self):
        split = h.SplitCounter()
        self.assertEqual([split.drop("hangiri") for _ in range(4)], [True, True, True, False])
        self.assertEqual(split.counts["hangiri"], 3)
        self.assertFalse(split.done)
        split.drop("ohitsu")
        split.drop("ohitsu")
        self.assertFalse(split.drop("ohitsu"))
        self.assertTrue(split.done)

    def test_score_by_spills(self):
        stars = []
        split = h.SplitCounter()
        for _ in range(4):
            stars.append(split.score())
            split.spill()
        self.assertEqual(stars, [3, 2, 2, 1])


class VinegarTest(unittest.TestCase):
    def test_scores_at_the_edges(self):
        self.assertEqual(h.vinegar_stars(45), 3)
        self.assertEqual(h.vinegar_stars(60), 3)
        self.assertEqual(h.vinegar_stars(44.9), 2)
        self.assertEqual(h.vinegar_stars(35), 2)
        self.assertEqual(h.vinegar_stars(34.9), 1)
        self.assertEqual(h.vinegar_stars(70), 2)
        self.assertEqual(h.vinegar_stars(70.1), 1)

    def test_pouring_rises_and_stops_at_full(self):
        gauge = h.VinegarGauge()
        gauge.update(1.0)
        self.assertEqual(gauge.level, 0.0)
        gauge.pouring = True
        gauge.update(1.5)
        self.assertAlmostEqual(gauge.level, 45.0)
        gauge.update(10.0)
        self.assertTrue(gauge.full)
        self.assertEqual(gauge.score(), 1)


class FanTest(unittest.TestCase):
    def test_temperature_after_strokes(self):
        fan = h.FanCooling()
        fan_strokes(fan, 10, 0.3)
        self.assertAlmostEqual(fan.temp, 70 - 10 * 1.6)
        self.assertEqual((fan.strokes, fan.gaps, fan.steady), (10, 9, 9))

    def test_the_same_key_twice_does_not_count(self):
        fan = h.FanCooling()
        self.assertEqual(fan.stroke("left"), "stroke")
        fan.update(0.3)
        self.assertIsNone(fan.stroke("left"))
        self.assertEqual(fan.strokes, 1)
        self.assertEqual(fan.stroke("right"), "steady")

    def test_frantic_strokes_cool_faster_and_are_not_steady(self):
        fan = h.FanCooling()
        fan.stroke("left")
        fan.update(0.1)
        self.assertEqual(fan.stroke("right"), "frantic")
        self.assertAlmostEqual(fan.temp, 70 - 1.6 - 3.2)
        self.assertEqual((fan.frantic, fan.gloss), (1, 0.0))

    def test_never_colder_than_the_room(self):
        fan = h.FanCooling()
        fan_strokes(fan, 40, 0.1)
        self.assertEqual(fan.temp, h.ROOM_TEMP)

    def test_steady_fanning_into_the_band_gets_three(self):
        fan = h.FanCooling()
        fan_strokes(fan, 22, 0.35)          # 70 - 22 * 1.6 = 34.8
        self.assertTrue(fan.in_band)
        self.assertEqual(fan.gloss, 1.0)
        self.assertEqual(fan.score(), 3)

    def test_in_band_but_uneven_gets_two(self):
        fan = h.FanCooling()
        fan_strokes(fan, 22, 0.6)           # too slow to count as steady
        self.assertTrue(fan.in_band)
        self.assertEqual(fan.score(), 2)

    def test_near_the_band_gets_two_and_far_gets_one(self):
        for temp, stars in ((27.0, 2), (26.9, 1), (41.0, 2), (41.1, 1), (70.0, 1)):
            fan = h.FanCooling()
            fan.temp = temp
            self.assertEqual(fan.score(), stars, temp)

    def test_ends_on_its_own(self):
        fan = h.FanCooling()
        fan.update(15.0)
        self.assertTrue(fan.done)
        self.assertIsNone(fan.stroke("left"))

    def test_step_stars_round_half_up(self):
        self.assertEqual(h.season_stars(3, 2), 3)
        self.assertEqual(h.season_stars(2, 1), 2)
        self.assertEqual(h.season_stars(3, 1), 2)
        self.assertEqual(h.season_stars(1, 1), 1)


# An upright line from (100, 0) to (100, 200).
UPRIGHT = c.CutLine((100.0, 0.0), (100.0, 200.0))


def stroke(x_at, y_from=-10, y_to=210, step=5):
    """A stroke down the page with x given by x_at(y)."""
    return [(x_at(y), y) for y in range(y_from, y_to + 1, step)]


class SwipeTest(unittest.TestCase):
    def test_straight_along_the_line_is_perfect(self):
        stars, grade, coverage, off = c.evaluate_swipe(stroke(lambda y: 103), UPRIGHT)
        self.assertEqual((stars, grade), (3, "Perfect"))
        self.assertEqual(coverage, 1.0)
        self.assertAlmostEqual(off, 3.0)

    def test_wobbly_strokes_grade_lower(self):
        great = c.evaluate_swipe(stroke(lambda y: 100 + 18 * math.sin(y / 20)), UPRIGHT)
        good = c.evaluate_swipe(stroke(lambda y: 100 + 35 * math.sin(y / 20)), UPRIGHT)
        self.assertEqual(great[1], "Great")
        self.assertEqual(good[1], "Good")

    def test_far_off_the_line_misses(self):
        self.assertEqual(c.evaluate_swipe(stroke(lambda y: 140), UPRIGHT)[1], "Miss")

    def test_short_swipe_misses(self):
        stars, grade, coverage, _off = c.evaluate_swipe(stroke(lambda y: 100, 40, 180), UPRIGHT)
        self.assertEqual(grade, "Miss")
        self.assertAlmostEqual(coverage, 0.7)

    def test_direction_does_not_matter(self):
        down = c.evaluate_swipe(stroke(lambda y: 104), UPRIGHT)
        up = c.evaluate_swipe(list(reversed(stroke(lambda y: 104))), UPRIGHT)
        self.assertEqual(down[:2], up[:2])
        self.assertAlmostEqual(down[3], up[3])

    def test_slow_and_fast_parts_weigh_the_same(self):
        # Most of the points crowd one end, close to the line; spread evenly,
        # the far half still pulls the mean away.
        crowded = [(101, y / 10) for y in range(0, 1000)] + [(120, 120), (120, 210)]
        self.assertGreater(c.evaluate_swipe(crowded, UPRIGHT)[3], 8.0)

    def test_matches_the_nearest_line(self):
        lines = [c.CutLine((x, 0.0), (x, 200.0)) for x in (60.0, 100.0, 140.0)]
        self.assertIs(c.match_line(stroke(lambda y: 135), lines), lines[2])
        self.assertIs(c.match_line(stroke(lambda y: 90), lines), lines[1])
        self.assertIsNone(c.match_line([(5, 5)], lines))
        self.assertIsNone(c.match_line(stroke(lambda y: 90), []))


class LinesTest(unittest.TestCase):
    def test_spacing_tilt_and_overhang(self):
        lines = c.make_lines((0, 0, 400, 100), 3, random.Random(1))
        middles = [line.middle[0] for line in lines]
        self.assertEqual([round(x) for x in middles], [80, 200, 320])
        for index, line in enumerate(lines):
            self.assertAlmostEqual(line.start[1], -c.OVERHANG)
            self.assertAlmostEqual(line.end[1], 100 + c.OVERHANG)
            dx, dy = line.end[0] - line.start[0], line.end[1] - line.start[1]
            tilt = math.degrees(math.atan2(dx, dy))
            self.assertTrue(12 <= abs(tilt) <= 18, tilt)
            self.assertEqual(tilt > 0, index % 2 == 0)      # leaning one way, then the other


class FilletTest(unittest.TestCase):
    def test_head_tail_then_along_the_back(self):
        head, tail, back = c.make_fillet_lines((0, 0, 500, 160))
        self.assertTrue(head.upright and tail.upright and not back.upright)
        self.assertAlmostEqual(head.middle[0], 500 * c.HEAD_CUT)
        self.assertAlmostEqual(tail.middle[0], 500 * c.TAIL_CUT)
        self.assertEqual((back.start[1], back.end[1]), (80, 80))
        self.assertTrue(head.middle[0] < back.start[0] < back.end[0] < tail.middle[0])
        self.assertAlmostEqual(head.start[1], -c.OVERHANG)

    def test_a_swipe_along_the_back_is_judged_like_any_cut(self):
        back = c.make_fillet_lines((0, 0, 500, 160))[2]
        straight = [(x, 82) for x in range(130, 400, 5)]
        self.assertEqual(c.evaluate_swipe(straight, back)[1], "Perfect")


class RingTest(unittest.TestCase):
    def test_windows_either_side_of_the_beat(self):
        ring = c.ApproachRing(1.0, start=2.0)
        self.assertEqual(ring.beat, 3.0)
        for off, stars in ((0.0, 3), (0.06, 3), (-0.06, 3), (0.061, 2), (-0.13, 2),
                           (0.131, 1), (-0.5, 1)):
            self.assertEqual(ring.judge(3.0 + off), stars, off)

    def test_times_out_into_good(self):
        ring = c.ApproachRing(0.85)
        self.assertFalse(ring.expired(0.85 + c.LATE_LIMIT))
        self.assertTrue(ring.expired(0.85 + c.LATE_LIMIT + 0.01))

    def test_each_piece_closes_faster(self):
        self.assertEqual(c.RING_SECONDS, (1.2, 1.0, 0.85))
        ring = c.ApproachRing(c.RING_SECONDS[1], start=1.0)
        self.assertAlmostEqual(ring.closed(1.5), 0.5)
        self.assertAlmostEqual(ring.closed(2.0), 1.0)

    def test_mould_stars_are_the_mean_of_six_presses(self):
        score = c.MouldScore()
        for stars in (3, 3, 2, 2, 3, 2):     # 2.5 rounds up
            score.press(stars)
        self.assertEqual(score.stars(), 3)
        low = c.MouldScore()
        for stars in (1, 1, 2, 1, 1, 2):     # 1.33
            low.press(stars)
        self.assertEqual(low.stars(), 1)


class SliceScoreTest(unittest.TestCase):
    def test_mean_rounds_half_up(self):
        score = c.SliceScore()
        for stars in (3, 2, 3, 2):
            score.cut(stars)
        self.assertEqual(score.stars(), 3)

    def test_three_misses_cost_a_star(self):
        score = c.SliceScore()
        for stars in (3, 3, 3):
            score.cut(stars)
        score.miss()
        score.miss()
        self.assertEqual(score.stars(), 3)
        score.miss()
        self.assertEqual(score.stars(), 2)

    def test_never_below_one(self):
        score = c.SliceScore()
        score.cut(1)
        for _ in range(5):
            score.miss()
        self.assertEqual(score.stars(), 1)

    def test_knife_master(self):
        score = c.SliceScore()
        for _ in range(10):
            score.cut(3)
        self.assertTrue(score.knife_master)
        score.miss()
        self.assertFalse(score.knife_master)
        other = c.SliceScore()
        other.cut(3)
        other.cut(2)
        self.assertFalse(other.knife_master)
        self.assertFalse(c.SliceScore().knife_master)


def cook(piece, seconds, step=1 / 60):
    for _ in range(round(seconds / step)):
        piece.update(step)


def flipped_at(doneness):
    piece = g.BeefSlice()
    piece.doneness = doneness
    piece.flip()
    return piece


class SearTest(unittest.TestCase):
    def test_flip_windows_at_the_edges(self):
        for doneness, stars in ((0.70, 3), (0.79, 3), (0.88, 3), (0.69, 2), (0.55, 2),
                                (0.89, 2), (0.95, 2), (0.54, 1), (0.96, 1), (0.1, 1)):
            self.assertEqual(g.flip_stars(doneness), stars, doneness)

    def test_browns_at_its_rate_and_flips_once(self):
        piece = g.BeefSlice()
        cook(piece, 3.6)            # 0.22 a second
        self.assertAlmostEqual(piece.doneness, 0.792, places=3)
        self.assertEqual(piece.flip(), 3)
        self.assertIsNone(piece.flip())
        self.assertFalse(piece.charred)

    def test_left_too_long_it_chars_and_flips_itself(self):
        piece = g.BeefSlice()
        charred_at = None
        for frame in range(1, 400):
            if piece.update(1 / 60):
                charred_at = frame / 60
                break
        self.assertAlmostEqual(charred_at, 1 / g.BROWN_RATE, delta=0.02)
        self.assertTrue(piece.charred and piece.flipped)
        self.assertEqual(piece.stars, 1)
        self.assertIsNone(piece.flip())
        self.assertFalse(piece.update(1 / 60))      # it chars only once

    def test_the_second_side_takes_two_seconds(self):
        piece = g.BeefSlice()
        cook(piece, 3.5)
        piece.flip()
        cook(piece, 1.9)
        self.assertFalse(piece.done)
        cook(piece, 0.2)
        self.assertTrue(piece.done)
        self.assertAlmostEqual(piece.doneness, 0.77, places=3)     # the seared side stops browning

    def test_sear_stars_are_the_mean_of_the_flips(self):
        def stars(*doneness):
            return g.sear_stars([flipped_at(d) for d in doneness])
        self.assertEqual(stars(0.8, 0.8, 0.8), 3)
        self.assertEqual(stars(0.8, 0.8, 0.6), 3)      # 8 / 3 = 2.67
        self.assertEqual(stars(0.8, 0.6, 0.3), 2)
        self.assertEqual(stars(0.9, 0.3, 0.3), 1)      # 4 / 3 = 1.33
        charred = g.BeefSlice()
        cook(charred, 5.0)
        self.assertEqual(g.sear_stars([flipped_at(0.8), flipped_at(0.8), charred]), 2)  # 7 / 3

    def test_browning_runs_from_raw_to_brown_to_charred(self):
        self.assertEqual(g.browning(0.0), g.RAW)
        self.assertEqual(g.browning(g.BROWNED_AT), g.BROWNED)
        self.assertEqual(g.browning(1.0), g.CHARRED)
        halfway = g.browning(g.BROWNED_AT / 2)
        for raw, middle, brown in zip(g.RAW, halfway, g.BROWNED):
            self.assertTrue(brown < middle < raw)


class NeedleTest(unittest.TestCase):
    def test_sweeps_end_to_end_at_a_steady_speed(self):
        needle = g.Needle(start=1.0)
        period = g.NEEDLE_PERIOD
        for share, offset in ((0, -1), (0.125, -0.5), (0.25, 0), (0.5, 1), (0.75, 0), (1, -1)):
            self.assertAlmostEqual(needle.offset(1.0 + share * period), offset, places=6)

    def test_windows_round_the_middle(self):
        needle = g.Needle()
        speed = 4 / g.NEEDLE_PERIOD         # bar units a second

        def at(off):
            return g.NEEDLE_PERIOD / 4 + off / speed

        for off, stars in ((0.0, 3), (0.08, 3), (-0.08, 3), (0.09, 2), (0.20, 2), (-0.20, 2),
                           (0.21, 1), (-0.5, 1)):
            self.assertEqual(needle.judge(at(off)), stars, off)
        self.assertEqual(needle.judge(0.0), 1)      # at the end of the bar


class TiltTest(unittest.TestCase):
    def test_tips_while_held_and_levels_out_when_not(self):
        tilt = g.Tilt()
        tilt.held = True
        cook(tilt, 0.8)
        self.assertAlmostEqual(tilt.amount, 0.5, places=3)
        cook(tilt, 2.0)
        self.assertEqual(tilt.amount, 1.0)
        tilt.held = False
        cook(tilt, 0.4)
        self.assertAlmostEqual(tilt.amount, 0.5, places=3)     # twice as fast back
        cook(tilt, 1.0)
        self.assertEqual(tilt.amount, 0.0)

    def test_windows_at_the_edges(self):
        tilt = g.Tilt()
        for amount, stars in ((0.55, 3), (0.65, 3), (0.75, 3), (0.54, 2), (0.40, 2), (0.76, 2),
                              (0.90, 2), (0.39, 1), (0.91, 1), (0.0, 1), (1.0, 1)):
            tilt.amount = amount
            self.assertEqual(tilt.judge(), stars, amount)

    def test_splashes_only_past_ninety_percent(self):
        tilt = g.Tilt()
        tilt.amount = 0.90
        self.assertFalse(tilt.splash)
        tilt.amount = 0.901
        self.assertTrue(tilt.splash)


class AddOrderTest(unittest.TestCase):
    def test_oil_egg_rice_then_vegetables_in_any_order(self):
        order = f.AddOrder()
        for item in ("oil", "egg", "rice", "corn", "carrot", "onion"):
            self.assertTrue(order.drop(item), item)
        self.assertTrue(order.done)
        self.assertEqual((order.mistakes, order.score()), (0, 3))

    def test_a_wrong_item_bounces_back_and_counts(self):
        order = f.AddOrder()
        self.assertFalse(order.drop("rice"))        # the oil comes first
        self.assertEqual(order.added, [])
        self.assertTrue(order.drop("oil"))
        self.assertFalse(order.drop("oil"))         # it is in already
        self.assertEqual(order.wanted, "egg")
        self.assertEqual((order.mistakes, order.score()), (2, 1))

    def test_score_by_mistakes(self):
        order = f.AddOrder()
        order.drop("carrot")
        self.assertEqual(order.score(), 2)
        order.drop("egg")
        self.assertEqual(order.score(), 1)


class TossScoreTest(unittest.TestCase):
    def test_stars_from_the_mean_beat_value(self):
        self.assertEqual(f.toss_stars([3] * 12), 3)
        self.assertEqual(f.toss_stars([3] * 7 + [2] * 5), 2)          # 31 / 12 = 2.58
        self.assertEqual(f.toss_stars([3] * 8 + [2] * 4), 3)          # 2.67
        self.assertEqual(f.toss_stars([3] * 4 + [2] * 4 + [1] * 2 + [0] * 2), 2)    # 1.83
        self.assertEqual(f.toss_stars([2] * 6 + [1] * 6), 1)          # 1.5
        self.assertEqual(f.toss_stars([0] * 12), 1)

    def test_golden_progress(self):
        self.assertEqual(f.golden([3] * 12, 12), 1.0)
        self.assertAlmostEqual(f.golden([2] * 6 + [None] * 6, 12), 0.4)
        self.assertAlmostEqual(f.golden([1, 0, None], 12), 0.05)


if __name__ == "__main__":
    unittest.main()
