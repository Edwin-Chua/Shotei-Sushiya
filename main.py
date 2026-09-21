"""
Shōtei Sushiya - application entry point.

Initializes the fixed 1280x720 game window and shows the title screen.
Per docs/project_structure.md §3: "Application entry point (initializes
window & TitleScene)".

Display setup:
  - Launches in a clean 1280x720 window with fixed borders (resizable=False).
    The cursor cannot drag window borders to resize or stretch.
  - Press F11 or Alt+Enter at any time to toggle Fullscreen mode.
  - All scenes are drawn against the 1920x1080 canvas (SCREEN_WIDTH x SCREEN_HEIGHT).
    AuraTableWindow scales the canvas into the window/fullscreen display via
    Camera2D and transparently maps incoming mouse events directly into canvas
    coordinates via dispatch_event so all views receive exact canvas coordinates.
"""

import arcade

from core.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    SCREEN_TITLE,
)
from core.render import make_canvas_camera, sync_canvas_camera, screen_to_canvas
from scenes.main_menu import TitleScene


class AuraTableWindow(arcade.Window):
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


def main():
    window = AuraTableWindow()
    window.show_view(TitleScene())
    arcade.run()


if __name__ == "__main__":
    main()
