"""Walking through a door: a circle closes on the player, the next scene is
built (waiting for any background load first), and a circle opens on the
player inside. About a second in total; the dark moment is brief.
"""

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.shared.audio import get_click_sound, stop_music
from game.shared.iris import draw_iris, ease, full_radius

CLOSE = 0.45            # seconds for the circle to close
IRIS_OPEN = 0.45        # seconds for it to open on the other side


class DoorTransition(arcade.View):
    def __init__(self, state, build, snapshot=None, leaving_from=None, loading=None):
        super().__init__()
        self.state = state
        self.build = build
        self.snapshot = snapshot
        self.leaving_from = leaving_from or (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self.loading = loading
        self.t = 0.0
        self.done = False

    def on_show_view(self):
        arcade.set_background_color((0, 0, 0))
        get_click_sound().play()

    def on_update(self, dt):
        if self.done:
            return
        self.t += min(dt, 1 / 30)       # a slow frame never skips the close
        if self.t < CLOSE:
            return
        if self.loading is not None and self.loading.is_alive():
            return                       # hold on black until it has loaded
        self.done = True
        stop_music()                     # the next scene starts its own track
        scene = self.build(self.state)
        self.window.show_view(scene)
        character = getattr(scene, "character", None)
        x, y = character.feet if character is not None else (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 45)
        if hasattr(self.window, "iris_open"):
            self.window.iris_open(x, y + 45, IRIS_OPEN)

    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            if self.snapshot is not None and self.t < CLOSE:
                arcade.draw_texture_rect(self.snapshot,
                                         arcade.LRBT(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT))
                x, y = self.leaving_from
                draw_iris(x, y, (1.0 - ease(self.t / CLOSE)) * full_radius(x, y))
            else:
                arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0))
