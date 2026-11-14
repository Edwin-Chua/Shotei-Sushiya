"""Stations and their steps.

A station is one visit to a close-up panel - the kama, the cutting counter -
made of a few steps played one after another. Each step is a small minigame
that ends with 1-3 stars.

A visit runs through these phases:

    entering  the camera zooms in and the panel pops up; no input yet
    running   the current step is being played
    result    the step's stars are shown, then the next step starts
    summary   every step's stars, once the last step is done
    exiting   the panel goes and the camera zooms back out
    closed    done; the scene drops the panel

This module is the timing and bookkeeping only, with no drawing and no
arcade import, so it can be tested on its own. panel.py draws a station;
each step draws its own contents.
"""

from game.locations.kitchen import events as ev
from game.locations.kitchen.scoring import StepResult

ENTERING = "entering"
RUNNING = "running"
RESULT = "result"
SUMMARY = "summary"
EXITING = "exiting"
CLOSED = "closed"


def ease_in_out(t):
    """Slow-fast-slow, for camera moves."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


class StepContext:
    """What a step can reach while it is being played."""

    def __init__(self, station_id, area, events, state):
        self.station_id = station_id
        self.area = area        # the panel's inner rectangle: left, bottom, right, top
        self.events = events
        self.state = state
        self.fx = None          # the effects layer, once the scene has one
        # Heat shimmer the step wants this frame:
        # (left, bottom, width, height, strength) in canvas px.
        self.heat = []

    def at(self, fraction_x, fraction_y):
        """A point given as fractions of the panel area (0,0 bottom-left)."""
        left, bottom, right, top = self.area
        return (left + (right - left) * fraction_x,
                bottom + (top - bottom) * fraction_y)

    def inside(self, x, y):
        left, bottom, right, top = self.area
        return left <= x <= right and bottom <= y <= top


class Step:
    """One minigame inside a station.

    Subclasses set the class attributes, override the on_* hooks they need,
    and call finish() when the player is done. `demo` describes the ghost
    hand shown for the first couple of seconds:
        ("key", "SPACE")                 a key cap that keeps getting pressed
        ("click", (fx, fy))              a tap at a point in the panel
        ("drag", [(fx, fy), ...])        a drag along a path
        ("hold", (fx, fy))               a press held down at a point
    with points as fractions of the panel area."""

    id = "step"
    title = "Step"
    instruction = ""
    demo = None

    def __init__(self):
        self.context = None
        self.result = None
        self.elapsed = 0.0
        self.touched = False    # any input yet - hides the ghost demo

    @property
    def finished(self):
        return self.result is not None

    def start(self, context):
        self.context = context
        self.result = None
        self.elapsed = 0.0
        self.touched = False
        self.on_start()

    def update(self, dt):
        self.elapsed += dt
        if not self.finished:
            self.on_update(dt)

    def finish(self, stars, perfect=None, **details):
        """End the step with 1-3 stars. Only the first call counts."""
        if self.finished:
            return
        if perfect is None:
            perfect = stars >= 3
        self.result = StepResult(self.context.station_id, self.id, stars,
                                 perfect, details)
        self.silence()

    def force_perfect(self):
        """The presenter's skip: three stars, marked so it can be told apart."""
        self.finish(3, perfect=True, presenter=True)

    # -- hooks for subclasses -------------------------------------------------
    def on_start(self):
        pass

    def on_update(self, dt):
        pass

    def draw(self):
        pass

    def silence(self):
        """Stop any looping sound. Called when the step ends and while the
        game is paused; a step that is still running starts it again on its
        next update."""
        pass

    def on_key_press(self, key, modifiers):
        pass

    def on_key_release(self, key, modifiers):
        pass

    def on_mouse_press(self, x, y, button, modifiers):
        pass

    def on_mouse_release(self, x, y, button, modifiers):
        pass

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        pass

    def on_mouse_motion(self, x, y, dx, dy):
        pass

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        pass


class StationPanel:
    """One visit to a station: its steps, played in order, and their results.

    Subclasses set `title` and `backdrop` and return their steps from
    make_steps()."""

    title = "Station"
    backdrop = "closeup_rice"   # image name in the kitchen art manifest
    completes = True            # False: closing does not finish the station, so it can be replayed

    ZOOM_SECONDS = 0.45         # camera zooming in
    POP_SECONDS = 0.25          # panel popping up after the zoom
    RESULT_SECONDS = 1.0        # each step's stars on screen
    SUMMARY_SECONDS = 1.5       # the visit's stars on screen
    EXIT_SECONDS = 0.35         # panel going and camera zooming out
    DEMO_SECONDS = 2.0          # ghost hand at the start of each step

    def __init__(self, station_id, events, state, area, on_complete=None):
        self.station_id = station_id
        self.events = events
        self.on_complete = on_complete
        self.context = StepContext(station_id, area, events, state)
        self.steps = list(self.make_steps())
        self.results = []
        self.index = 0
        self.phase = ENTERING
        self.timer = 0.0
        events.emit(ev.STATION_OPENED, station=station_id)

    def make_steps(self):
        return []

    # -- what the view and the scene ask -------------------------------------
    @property
    def current(self):
        return self.steps[self.index] if self.index < len(self.steps) else None

    @property
    def closed(self):
        return self.phase == CLOSED

    @property
    def accepts_input(self):
        return self.phase == RUNNING

    @property
    def zoom_amount(self):
        """How far the camera is zoomed in, 0 to 1."""
        if self.phase == ENTERING:
            return ease_in_out(self.timer / self.ZOOM_SECONDS)
        if self.phase == EXITING:
            return 1.0 - ease_in_out(self.timer / self.EXIT_SECONDS)
        return 0.0 if self.phase == CLOSED else 1.0

    @property
    def panel_amount(self):
        """How far the panel has popped up, 0 to 1. It goes before the camera
        has finished zooming back out."""
        if self.phase == ENTERING:
            return min(max((self.timer - self.ZOOM_SECONDS) / self.POP_SECONDS, 0.0), 1.0)
        if self.phase == EXITING:
            return max(0.0, 1.0 - self.timer / (self.EXIT_SECONDS * 0.6))
        return 0.0 if self.phase == CLOSED else 1.0

    @property
    def demo_alpha(self):
        """How visible the ghost demo is, 0 to 1. It fades in, holds, fades
        out at the end of DEMO_SECONDS, and goes at once on the first input."""
        step = self.current
        if self.phase != RUNNING or step is None or step.demo is None or step.touched:
            return 0.0
        t = step.elapsed
        if t >= self.DEMO_SECONDS:
            return 0.0
        return min(1.0, t / 0.2, (self.DEMO_SECONDS - t) / 0.3)

    # -- the clock -------------------------------------------------------------
    def update(self, dt):
        self.timer += dt
        if self.phase == ENTERING:
            if self.timer >= self.ZOOM_SECONDS + self.POP_SECONDS:
                self._next_step()
        elif self.phase == RUNNING:
            step = self.current
            step.update(dt)
            if step.finished:
                self._step_done(step)
        elif self.phase == RESULT:
            if self.timer >= self.RESULT_SECONDS:
                self.index += 1
                self._next_step()
        elif self.phase == SUMMARY:
            if self.timer >= self.SUMMARY_SECONDS:
                self._set_phase(EXITING)
        elif self.phase == EXITING:
            if self.timer >= self.EXIT_SECONDS:
                self._close()

    def _set_phase(self, phase):
        self.phase = phase
        self.timer = 0.0

    def _next_step(self):
        step = self.current
        if step is None:
            self._set_phase(SUMMARY)
            return
        step.start(self.context)
        self._set_phase(RUNNING)
        self.events.emit(ev.STEP_STARTED, station=self.station_id, step=step.id)

    def _step_done(self, step):
        result = step.result
        self.results.append(result)
        self._set_phase(RESULT)
        self.events.emit(ev.STEP_FINISHED, station=self.station_id, step=step.id,
                         result=result)
        if result.perfect:
            self.events.emit(ev.PERFECT, station=self.station_id, step=step.id,
                             kind="step")

    def _close(self):
        self._set_phase(CLOSED)
        self.events.emit(ev.STATION_CLOSED, station=self.station_id,
                         results=list(self.results))
        if self.on_complete is not None:
            self.on_complete(list(self.results))

    def silence(self):
        for step in self.steps:
            step.silence()

    def force_perfect(self):
        """The presenter's skip. While a step is running it ends with three
        stars; during any timed beat it jumps to the end of that beat."""
        if self.phase == RUNNING:
            self.current.force_perfect()
        elif self.phase in (ENTERING, RESULT, SUMMARY):
            self.timer = 1e9

    # -- input: everything goes to the running step, nothing to anyone else --
    def _route(self, hook, *args):
        if self.accepts_input:
            step = self.current
            step.touched = True
            getattr(step, hook)(*args)
        return True

    def on_key_press(self, key, modifiers):
        return self._route("on_key_press", key, modifiers)

    def on_key_release(self, key, modifiers):
        if self.accepts_input:
            self.current.on_key_release(key, modifiers)
        return True

    def on_mouse_press(self, x, y, button, modifiers):
        return self._route("on_mouse_press", x, y, button, modifiers)

    def on_mouse_release(self, x, y, button, modifiers):
        return self._route("on_mouse_release", x, y, button, modifiers)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        return self._route("on_mouse_drag", x, y, dx, dy, buttons, modifiers)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.accepts_input:
            self.current.on_mouse_motion(x, y, dx, dy)
        return True

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        return self._route("on_mouse_scroll", x, y, scroll_x, scroll_y)
