"""A practice station with two tiny steps, for the kitchen checks.

It is no longer at any spot in the game: tools/check_kitchen.py puts it at
a station spot to test the station framework (zoom, steps, stars, summary)
on its own, apart from any real cooking station.
"""

import math

import arcade

from game.locations.kitchen.fx import presets
from game.locations.kitchen.panel import CREAM, GOLD, GRADE_COLOURS, INK, draw_label
from game.locations.kitchen.scoring import GRADES
from game.locations.kitchen.stations.base import StationPanel, Step


class PressSpaceStep(Step):
    id = "press_space"
    title = "Press Space"
    instruction = "Press SPACE"
    demo = ("key", "SPACE")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            fx = self.context.fx
            if fx is not None:
                x, y = self.context.at(0.5, 0.55)
                fx.screen.burst(presets.SPARKS, x, y, count=24)
                fx.shake_screen(5)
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
            stars = 3
        elif distance <= self.GREAT_RADIUS:
            stars = 2
        else:
            stars = 1
        fx = self.context.fx
        if fx is not None:
            fx.screen.burst(presets.GLINTS if stars == 3 else presets.FOAM, x, y, count=10)
            fx.pop(f"{GRADES[stars]}!", x, y + 60, GRADE_COLOURS[stars])
        self.finish(stars)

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

    @property
    def backdrop(self):
        return BACKDROPS.get(self.station_id, "closeup_rice")

    def make_steps(self):
        return [PressSpaceStep(), ClickTargetStep()]
