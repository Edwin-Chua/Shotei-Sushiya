"""FrontScene: application screen."""

import arcade

from game.app.session import GameState
from game.shared.audio import get_island_music, get_click_sound, play_music
from game.shared.widgets.hints import draw_key_hints
from game.screens.background import draw_menu_backdrop


class FrontScene(arcade.View):
    """Base view for front-of-game screens: dims the island painting, runs
    island BGM, activates the 1920x1080 canvas camera, and forwards events
    to the active menu."""

    # Drawn as keycap hints, so it must read "KEY action - KEY action - ...".
    FOOTER = "W/S choose - ENTER select - F11 fullscreen"
    # The scene a Settings or Guide page goes back to when opened from the
    # pause menu; None when it was opened from the title screen.
    return_view = None

    def __init__(self, state: GameState = None):
        super().__init__()
        self.state = state or GameState()
        self.music = get_island_music()
        self.elapsed = 0.0
        self.menu = None

    def on_show_view(self):
        arcade.set_background_color(arcade.color.BLACK)
        # Opened from a scene's pause menu (Settings, Guide): keep that
        # scene's music. Otherwise the menu music takes over.
        if self.return_view is None:
            play_music(self.music)
        get_click_sound().load()

    def on_update(self, dt):
        self.elapsed += dt
        self.music.keep_going(dt)

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)

    def on_draw(self):
        self.clear()
        # Scale 1920x1080 canvas into 1280x720 window or fullscreen
        with self.window.canvas_camera.activate():
            self.draw_behind()
            if self.menu:
                self.menu.draw()
            draw_key_hints(self.FOOTER)

    def taken(self, chosen):
        """Called when a menu button is selected."""

    def on_mouse_motion(self, x, y, dx, dy):
        if self.menu:
            self.menu.on_mouse_motion(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.menu:
            chosen = self.menu.on_mouse_press(x, y)
            if chosen:
                self.taken(chosen)

    def on_key_press(self, key, modifiers):
        if self.menu:
            chosen = self.menu.on_key_press(key)
            if chosen:
                self.taken(chosen)
