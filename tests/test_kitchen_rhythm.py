"""The fried rice's beat clock: beat times, the judging windows, misses,
the combo, and pausing (no drift)."""

import unittest

from game.locations.kitchen.rhythm import BeatClock


def run(clock, seconds, step=1 / 60):
    for _ in range(round(seconds / step)):
        clock.advance(step)


class BeatTimesTest(unittest.TestCase):
    def test_count_in_then_toss_beats_at_100_bpm(self):
        clock = BeatClock()
        self.assertEqual(len(clock.times), 16)
        self.assertAlmostEqual(clock.interval, 0.6)
        self.assertAlmostEqual(clock.times[0], 1.2)             # the lead
        self.assertAlmostEqual(clock.toss_time(0), 1.2 + 4 * 0.6)
        self.assertAlmostEqual(clock.toss_time(11), 1.2 + 15 * 0.6)

    def test_each_beat_is_due_once_count_in_first(self):
        clock = BeatClock()
        self.assertEqual(clock.beats_due(), [])
        clock.advance(clock.times[1] + 0.01)
        self.assertEqual(clock.beats_due(), [(0, False), (1, False)])
        self.assertEqual(clock.beats_due(), [])
        clock.advance(clock.toss_time(0) - clock.time)
        self.assertEqual(clock.beats_due(), [(2, False), (3, False), (4, True)])


class WindowTest(unittest.TestCase):
    def judge(self, off):
        clock = BeatClock()
        beat = clock.toss_time(3)
        clock.advance(beat + off)
        return clock.judge(beat + off)

    def test_each_window_edge(self):
        for off, stars in ((0.0, 3), (0.06, 3), (-0.06, 3), (0.061, 2), (0.12, 2), (-0.12, 2),
                           (0.121, 1), (0.20, 1), (-0.20, 1)):
            self.assertEqual(self.judge(off), (3, stars), off)

    def test_too_far_off_is_ignored(self):
        self.assertIsNone(self.judge(0.21))
        self.assertIsNone(self.judge(-0.25))

    def test_a_beat_is_judged_only_once(self):
        clock = BeatClock()
        beat = clock.toss_time(0)
        clock.advance(beat)
        self.assertEqual(clock.judge(beat), (0, 3))
        self.assertIsNone(clock.judge(beat + 0.01))
        self.assertEqual(clock.results[0], 3)


class MissTest(unittest.TestCase):
    def test_a_beat_left_alone_is_missed_once(self):
        clock = BeatClock()
        clock.advance(clock.toss_time(0) + 0.19)
        self.assertEqual(clock.missed(), [])
        clock.advance(0.02)
        self.assertEqual(clock.missed(), [0])
        self.assertEqual(clock.missed(), [])
        self.assertEqual(clock.results[0], 0)

    def test_a_miss_breaks_the_combo(self):
        clock = BeatClock()
        for index in (0, 1):
            clock.advance(clock.toss_time(index) - clock.time)
            clock.judge(clock.time)
        self.assertEqual(clock.combo, 2)
        clock.advance(clock.toss_time(2) + 0.3 - clock.time)
        self.assertEqual(clock.missed(), [2])
        self.assertEqual((clock.combo, clock.max_combo), (0, 2))
        clock.advance(clock.toss_time(3) - clock.time)
        clock.judge(clock.time)
        self.assertEqual((clock.combo, clock.max_combo), (1, 2))

    def test_a_press_counts_earlier_beats_it_passed_as_missed(self):
        clock = BeatClock()
        clock.advance(clock.toss_time(1))
        self.assertEqual(clock.judge(clock.time), (1, 3))
        self.assertEqual(clock.results[:2], [0, 3])
        self.assertEqual(clock.missed(), [0])

    def test_full_combo_only_with_every_beat_hit(self):
        clock = BeatClock()
        for index in range(clock.beats):
            clock.advance(clock.toss_time(index) + 0.1 - clock.time)
            clock.judge(clock.time)
        self.assertTrue(clock.finished and clock.full_combo)
        self.assertEqual(clock.max_combo, 12)
        other = BeatClock()
        run(other, 12.0)
        other.missed()
        self.assertTrue(other.finished)
        self.assertFalse(other.full_combo)


class PauseTest(unittest.TestCase):
    def test_not_advancing_stops_the_beat(self):
        clock = BeatClock()
        clock.advance(clock.toss_time(0) - 0.1)
        clock.beats_due()
        for _ in range(100):            # paused: the game stops calling advance
            self.assertEqual(clock.beats_due(), [])
            self.assertEqual(clock.missed(), [])
        clock.advance(0.1)
        self.assertEqual(clock.beats_due(), [(4, True)])
        self.assertEqual(clock.judge(clock.time), (0, 3))

    def test_uneven_frames_land_on_the_same_beats(self):
        steady, uneven = BeatClock(), BeatClock()
        run(steady, 6.0)
        for dt in (0.016, 0.05, 0.001, 0.2, 0.033) * 30:
            if uneven.time + dt > 6.0:
                break
            uneven.advance(dt)
        uneven.advance(steady.time - uneven.time)
        self.assertEqual([b for b, _ in steady.beats_due()], [b for b, _ in uneven.beats_due()])


if __name__ == "__main__":
    unittest.main()
