"""Application window, fullscreen and canvas input coordinates."""

import time

import arcade

from game.app.constants import (SCREEN_HEIGHT, SCREEN_TITLE, SCREEN_WIDTH, WINDOW_HEIGHT,
                                WINDOW_WIDTH)
from game.app.render import make_canvas_camera, sync_canvas_camera, screen_to_canvas


class GameWindow(arcade.Window):
    """The fixed 1280x720 game window (non-resizable borders). Supports F11
    and Alt+Enter to toggle Fullscreen mode, and maps all mouse events to the
    1920x1080 virtual canvas before dispatching to views."""

    def __init__(self):
        super().__init__(
            WINDOW_WIDTH,
            WINDOW_HEIGHT,
            SCREEN_TITLE,
            resizable=False,
            center_window=True,
        )
        self.canvas_camera = make_canvas_camera(self)
        self._fade = None          # (start time, seconds) of a fade-in from black
        self._iris = None          # (start time, seconds, x, y) of an opening iris

    def iris_open(self, x, y, seconds=0.5):
        """Open the view from black in a growing circle centred on (x, y)
        (canvas coordinates) - an entrance from the player."""
        self._iris = (None, float(seconds), x, y)    # clock starts on the first frame

    def fade_in(self, seconds=0.6):
        """Fade whatever view is showing in from black. Drawn by the window
        after the view, so no scene has to know about it."""
        self._fade = (time.perf_counter(), float(seconds))

    def on_draw(self):
        result = super().on_draw()
        if self._iris is not None:
            from game.shared.iris import draw_iris, ease, full_radius
            start, seconds, x, y = self._iris
            if start is None:
                start = time.perf_counter()
                self._iris = (start, seconds, x, y)
            t = (time.perf_counter() - start) / seconds
            if t >= 1.0:
                self._iris = None
            else:
                with self.canvas_camera.activate():
                    draw_iris(x, y, ease(t) * full_radius(x, y))
        if self._fade is not None:
            start, seconds = self._fade
            t = (time.perf_counter() - start) / seconds
            if t >= 1.0:
                self._fade = None
            else:
                with self.canvas_camera.activate():
                    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                                      (0, 0, 0, int(255 * (1.0 - t))))
        return result

    def toggle_fullscreen(self):
        """Switch between fixed 1280x720 window and fullscreen display."""
        self.set_fullscreen(not self.fullscreen)
        sync_canvas_camera(self.canvas_camera, self)

    def _to_canvas(self, x, y):
        return screen_to_canvas(self.canvas_camera, self, x, y)

    def dispatch_event(self, *args):
        # Intercept mouse events and translate window coordinates (1280x720)
        # to virtual canvas coordinates (1920x1080). This guarantees that
        # every view on the handler stack receives pixel-exact canvas coordinates.
        if len(args) >= 3 and args[0] in (
            "on_mouse_motion",
            "on_mouse_press",
            "on_mouse_release",
            "on_mouse_drag",
            "on_mouse_scroll",
        ):
            cx, cy = self._to_canvas(args[1], args[2])
            args = (args[0], cx, cy) + args[3:]
        return super().dispatch_event(*args)

    def on_key_press(self, key, modifiers):
        # Toggle Fullscreen on F11 or Alt+Enter
        if key == arcade.key.F11 or (
            key in (arcade.key.ENTER, arcade.key.RETURN)
            and (modifiers & arcade.key.MOD_ALT)
        ):
            self.toggle_fullscreen()
            return
        super().on_key_press(key, modifiers)
