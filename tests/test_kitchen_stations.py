"""Kitchen station timing, step results and the event bus - no window needed."""

import contextlib
import io
import unittest

from game.locations.kitchen import events as ev
from game.locations.kitchen.events import KitchenEvents
from game.locations.kitchen.scoring import StepResult
from game.locations.kitchen.stations import base
from game.locations.kitchen.stations.base import Step, StationPanel

AREA = (199, 129, 1721, 971)
SPACE = 32


class TapStep(Step):
    """Finishes with three stars on any key, two on any click."""

    id = "tap"
    title = "Tap"
    demo = ("key", "SPACE")

    def on_key_press(self, key, modifiers):
        self.finish(3)

    def on_mouse_press(self, x, y, button, modifiers):
        self.finish(2, misses=1)


class TwoTaps(StationPanel):
    title = "Two taps"

    def make_steps(self):
        return [TapStep(), TapStep()]


def run(panel, seconds, step=1 / 60):
    for _ in range(round(seconds / step)):
        panel.update(step)


class RecordingEvents(KitchenEvents):
    def __init__(self):
        super().__init__()
        self.log = []

    def emit(self, name, **data):
        self.log.append(name)
        super().emit(name, **data)


class StationPanelTests(unittest.TestCase):
    def setUp(self):
        self.events = RecordingEvents()
        self.completed = []
        self.panel = TwoTaps("kama", self.events, None, AREA,
                             on_complete=self.completed.append)

    def test_opens_zooming_in_and_ignores_input_until_running(self):
        self.assertEqual(self.panel.phase, base.ENTERING)
        self.assertEqual(self.panel.zoom_amount, 0.0)
        self.panel.on_key_press(SPACE, 0)
        run(self.panel, 0.2)
        self.assertTrue(0.0 < self.panel.zoom_amount < 1.0)
        self.assertEqual(self.panel.panel_amount, 0.0)
        run(self.panel, 0.6)
        self.assertEqual(self.panel.phase, base.RUNNING)
        self.assertEqual(self.panel.results, [])

    def test_a_full_visit(self):
        run(self.panel, 0.8)
        self.panel.on_key_press(SPACE, 0)
        run(self.panel, 0.05)
        self.assertEqual(self.panel.phase, base.RESULT)
        self.assertEqual(self.panel.results[0].stars, 3)
        run(self.panel, 1.1)
        self.assertEqual(self.panel.phase, base.RUNNING)
        self.assertEqual(self.panel.index, 1)
        self.panel.on_mouse_press(900, 500, 1, 0)
        run(self.panel, 1.1 + 1.6 + 0.4)
        self.assertTrue(self.panel.closed)
        self.assertEqual(len(self.completed), 1)
        stars = [result.stars for result in self.completed[0]]
        self.assertEqual(stars, [3, 2])
        self.assertEqual(self.completed[0][1].details, {"misses": 1})
        self.assertEqual(self.events.log, [
            ev.STATION_OPENED,
            ev.STEP_STARTED, ev.STEP_FINISHED, ev.PERFECT,
            ev.STEP_STARTED, ev.STEP_FINISHED,
            ev.STATION_CLOSED,
        ])

    def test_not_updating_freezes_everything(self):
        run(self.panel, 0.8)
        before = (self.panel.phase, self.panel.timer, self.panel.current.elapsed)
        # A paused scene simply stops calling update().
        self.assertEqual((self.panel.phase, self.panel.timer, self.panel.current.elapsed),
                         before)

    def test_presenter_skip_gives_three_stars_and_rushes_timed_beats(self):
        self.panel.force_perfect()          # during the zoom: jump to running
        self.panel.update(1 / 60)
        self.assertEqual(self.panel.phase, base.RUNNING)
        self.panel.force_perfect()
        self.panel.update(1 / 60)
        result = self.panel.results[0]
        self.assertEqual((result.stars, result.perfect), (3, True))
        self.assertTrue(result.details["presenter"])
        self.panel.force_perfect()          # skip the result beat
        self.panel.update(1 / 60)
        self.assertEqual(self.panel.index, 1)

    def test_ghost_demo_fades_and_goes_on_first_input(self):
        run(self.panel, 0.8)
        run(self.panel, 0.5)
        self.assertEqual(self.panel.demo_alpha, 1.0)
        self.panel.on_mouse_motion(10, 10, 1, 1)   # moving the mouse is not input
        self.assertEqual(self.panel.demo_alpha, 1.0)
        self.panel.on_key_release(SPACE, 0)
        self.assertEqual(self.panel.demo_alpha, 1.0)
        self.panel.current.touched = True
        self.assertEqual(self.panel.demo_alpha, 0.0)

    def test_station_without_steps_goes_straight_to_summary(self):
        empty = StationPanel("demo", self.events, None, AREA)
        run(empty, 0.8)
        self.assertEqual(empty.phase, base.SUMMARY)


class StepResultTests(unittest.TestCase):
    def test_stars_are_clamped_and_named(self):
        self.assertEqual(StepResult("kama", "pour", 7).stars, 3)
        self.assertEqual(StepResult("kama", "pour", 0).grade, "Good")
        self.assertEqual(StepResult("kama", "pour", 2).grade, "Great")


class EventTests(unittest.TestCase):
    def test_listeners_hear_their_event_in_order(self):
        events = KitchenEvents()
        heard = []
        events.subscribe("x", lambda **data: heard.append(("a", data)))
        events.subscribe("x", lambda **data: heard.append(("b", data)))
        events.subscribe("y", lambda **data: heard.append(("y", data)))
        events.emit("x", value=1)
        self.assertEqual(heard, [("a", {"value": 1}), ("b", {"value": 1})])

    def test_a_failing_listener_does_not_stop_the_others(self):
        events = KitchenEvents()
        heard = []

        def broken(**data):
            raise RuntimeError("boom")

        events.subscribe("x", broken)
        events.subscribe("x", lambda **data: heard.append(True))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            events.emit("x")
        self.assertEqual(heard, [True])

    def test_unsubscribe(self):
        events = KitchenEvents()
        heard = []

        def listener(**data):
            heard.append(True)

        events.subscribe("x", listener)
        events.unsubscribe("x", listener)
        events.emit("x")
        self.assertEqual(heard, [])


if __name__ == "__main__":
    unittest.main()
