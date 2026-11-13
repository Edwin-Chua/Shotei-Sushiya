"""The camera the kitchen floor is drawn through.

Most of the time it is the plain canvas view. When a station opens it zooms
in on that station's prop, and it zooms back out when the panel closes.

It is a separate Camera2D rather than the window's own canvas camera,
because the window uses that one to turn mouse positions into canvas
coordinates. Zooming it would move every click.
"""

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH


class WorldCamera:
    ZOOM_IN = 1.8   # how close a station's close-up gets

    def __init__(self, window):
        self.window = window
        self.camera = arcade.Camera2D(window=window)
        self.camera.projection = arcade.LRBT(-SCREEN_WIDTH / 2, SCREEN_WIDTH / 2,
                                             -SCREEN_HEIGHT / 2, SCREEN_HEIGHT / 2)
        self.target = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self.amount = 0.0         # 0 = whole room, 1 = fully zoomed on target
        self.offset = (0.0, 0.0)  # extra nudge, e.g. for screen shake

    def _sync(self):
        # Follow the canvas camera's place in the window every frame, so a
        # fullscreen toggle never leaves the kitchen drawn in the old spot.
        canvas = self.window.canvas_camera
        self.camera.viewport = canvas.viewport
        self.camera.scissor = canvas.scissor

        zoom = 1.0 + (self.ZOOM_IN - 1.0) * self.amount
        centre_x, centre_y = SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2
        x = centre_x + (self.target[0] - centre_x) * self.amount
        y = centre_y + (self.target[1] - centre_y) * self.amount
        # Keep the zoomed view inside the painting, so no black edge shows.
        half_width = SCREEN_WIDTH / 2 / zoom
        half_height = SCREEN_HEIGHT / 2 / zoom
        x = min(max(x, half_width), SCREEN_WIDTH - half_width)
        y = min(max(y, half_height), SCREEN_HEIGHT - half_height)
        self.camera.position = (x + self.offset[0], y + self.offset[1])
        self.camera.zoom = zoom

    def activate(self):
        """Use as `with world_camera.activate():`."""
        self._sync()
        return self.camera.activate()
