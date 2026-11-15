"""The camera the kitchen is drawn through.

Most of the time it is the plain canvas view. When a station opens it zooms
in on that station's prop, and it zooms back out when the panel closes. A
second one, never zoomed, carries panels and banners so they can shake.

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
        self.zoom_in = self.ZOOM_IN   # how close "fully zoomed" is (the feast is gentler)
        self.offset = (0.0, 0.0)  # extra nudge, e.g. for screen shake
        self._view = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2, 1.0)

    def _sync(self, render_target):
        if render_target is None:
            # Follow the canvas camera's place in the window every frame, so
            # a fullscreen toggle never leaves the kitchen in the old spot.
            canvas = self.window.canvas_camera
            self.camera.viewport = canvas.viewport
            self.camera.scissor = canvas.scissor
        else:
            # Drawing into an off-screen image the size of the canvas.
            self.camera.viewport = arcade.LBWH(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
            self.camera.scissor = None
        self.camera.render_target = render_target

        zoom = 1.0 + (self.zoom_in - 1.0) * self.amount
        centre_x, centre_y = SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2
        x = centre_x + (self.target[0] - centre_x) * self.amount
        y = centre_y + (self.target[1] - centre_y) * self.amount
        # Keep the zoomed view inside the painting, so no black edge shows.
        half_width = SCREEN_WIDTH / 2 / zoom
        half_height = SCREEN_HEIGHT / 2 / zoom
        x = min(max(x, half_width), SCREEN_WIDTH - half_width) + self.offset[0]
        y = min(max(y, half_height), SCREEN_HEIGHT - half_height) + self.offset[1]
        self.camera.position = (x, y)
        self.camera.zoom = zoom
        self._view = (x, y, zoom)

    def activate(self, render_target=None):
        """Use as `with camera.activate():`. Pass a framebuffer to draw into
        it instead of the window."""
        self._sync(render_target)
        return self.camera.activate()

    def to_screen(self, x, y):
        """Where a room position lands on the canvas, and how much bigger
        things look there, as of the last activate()."""
        view_x, view_y, zoom = self._view
        return ((x - view_x) * zoom + SCREEN_WIDTH / 2,
                (y - view_y) * zoom + SCREEN_HEIGHT / 2, zoom)
