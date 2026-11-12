"""
Fixed-canvas (1920x1080) rendering with fixed window and Fullscreen toggle support.

All game art, sprites, buttons, and collision masks are written against
the fixed canvas size (game.app.constants.SCREEN_WIDTH x SCREEN_HEIGHT = 1920x1080).

A single Camera2D scales the 1920x1080 canvas into the 1280x720 window or
fullscreen display. In windowed mode, window borders are fixed (resizable=False)
so the cursor cannot drag or stretch the borders. Fullscreen can be toggled
on-demand with F11 / Alt+Enter.
"""

import arcade
from game.app.constants import SCREEN_WIDTH, SCREEN_HEIGHT


def make_canvas_camera(window):
    """Create a Camera2D pinned to the fixed canvas (1920x1080)."""
    camera = arcade.Camera2D(window=window)
    camera.position = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
    camera.projection = arcade.LRBT(
        -SCREEN_WIDTH / 2, SCREEN_WIDTH / 2,
        -SCREEN_HEIGHT / 2, SCREEN_HEIGHT / 2,
    )
    sync_canvas_camera(camera, window)
    return camera


def sync_canvas_camera(camera, window):
    """Fit the 16:9 canvas into the window or fullscreen display."""
    camera.match_window(projection=False, aspect=SCREEN_WIDTH / SCREEN_HEIGHT)
    camera.scissor = camera.viewport


def screen_to_canvas(camera, window, x, y):
    """Convert a mouse position from window coordinates into canvas coordinates."""
    pt = camera.unproject((x, y))
    return pt[0], pt[1]
