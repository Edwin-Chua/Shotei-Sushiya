"""A practice station with two tiny steps.

It stands in at every station spot until the real cooking stations exist,
so the whole open-play-score-close cycle can be tried, as often as you like.
"""

import math

import arcade

from game.locations.kitchen.panel import CREAM, GOLD, INK, draw_label
from game.locations.kitchen.stations.base import StationPanel, Step


class PressSpaceStep(Step):
    id = "press_space"
    title = "Press Space"
    instruction = "Press SPACE"
    demo = ("key", "SPACE")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            self.finish(3)

    def draw(self):
        x, y = self.context.at(0.5, 0.55)
        pulse = 1.0 + 0.05 * math.sin(self.elapsed * 6.0)
        draw_label("SPACE", x, y, CREAM, int(54 * pulse))


class ClickTargetStep(Step):
    """Click the target: the closer to its middle, the more stars."""

    id = "click_target"
    title = "Click the target"
    instruction = "Click the middle of the target"
    demo = ("click", (0.62, 0.45))
    TARGET = (0.62, 0.45)
    PERFECT_RADIUS = 30
    GREAT_RADIUS = 90

    def on_mouse_press(self, x, y, button, modifiers):
        if not self.context.inside(x, y):
            return
        target_x, target_y = self.context.at(*self.TARGET)
        distance = math.hypot(x - target_x, y - target_y)
        if distance <= self.PERFECT_RADIUS:
            self.finish(3)
        elif distance <= self.GREAT_RADIUS:
            self.finish(2)
        else:
            self.finish(1)

    def draw(self):
        x, y = self.context.at(*self.TARGET)
        arcade.draw_circle_filled(x, y, self.GREAT_RADIUS, (*CREAM, 90))
        arcade.draw_circle_outline(x, y, self.GREAT_RADIUS, INK, 4)
        arcade.draw_circle_filled(x, y, self.PERFECT_RADIUS, (*GOLD, 220))
        arcade.draw_circle_outline(x, y, self.PERFECT_RADIUS, INK, 4)


# Which close-up each spot shows.
BACKDROPS = {
    "kama": "closeup_rice",
    "hangiri": "closeup_rice",
    "counter": "closeup_counter",
    "stove_gyudon": "closeup_stove",
    "stove_fried": "closeup_stove",
}


class PracticeStation(StationPanel):
    title = "Practice"
    replayable = True

    @property
    def backdrop(self):
        return BACKDROPS.get(self.station_id, "closeup_rice")

    def make_steps(self):
        return [PressSpaceStep(), ClickTargetStep()]
