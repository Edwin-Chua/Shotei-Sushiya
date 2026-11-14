"""A small event bus for the kitchen.

Stations announce what happens ("a step finished", "the beef burnt") and
anything else that cares - the parents, the HUD, the lighting, the sound -
listens. A station never needs to know who is listening, so new reactions
can be added without touching the station code.

Pure Python, no arcade import.
"""

import traceback

STAGE_CHANGED = "stage_changed"
STATION_OPENED = "station_opened"
STATION_CLOSED = "station_closed"
STEP_STARTED = "step_started"
STEP_FINISHED = "step_finished"
PERFECT = "perfect"
BOILED_OVER = "boiled_over"
LID_BAIT = "lid_bait"
LID_LIFTED_EARLY = "lid_lifted_early"
RICE_COOKED = "rice_cooked"
RICE_READY = "rice_ready"
BEEF_CHARRED = "beef_charred"
SAUCE_POURED = "sauce_poured"
RHYTHM_STARTED = "rhythm_started"
RHYTHM_FINISHED = "rhythm_finished"
DISH_COMPLETED = "dish_completed"
TIME_OF_DAY_CHANGED = "time_of_day_changed"
LANTERNS_LIT = "lanterns_lit"
FEAST_STARTED = "feast_started"
DISH_TASTED = "dish_tasted"
FEAST_FINISHED = "feast_finished"


class KitchenEvents:
    """Listeners per event name, called in the order they subscribed."""

    def __init__(self):
        self._listeners = {}

    def subscribe(self, name, callback):
        """Call `callback(**data)` every time `name` is emitted."""
        self._listeners.setdefault(name, []).append(callback)

    def unsubscribe(self, name, callback):
        listeners = self._listeners.get(name, [])
        if callback in listeners:
            listeners.remove(callback)

    def emit(self, name, **data):
        """Tell every listener of `name`.

        A listener that raises is reported and skipped, so one broken
        reaction cannot stop the game or the listeners after it. The list is
        copied first, so a listener may unsubscribe itself while running."""
        for callback in list(self._listeners.get(name, ())):
            try:
                callback(**data)
            except Exception:
                print(f"kitchen event '{name}': a listener failed")
                traceback.print_exc()
