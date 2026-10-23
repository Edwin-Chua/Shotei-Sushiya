"""Application window, fullscreen and canvas input coordinates."""

import arcade

from game.app.constants import WINDOW_WIDTH, WINDOW_HEIGHT, SCREEN_TITLE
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
