"""FrontScene: application screen."""

import arcade

from game.app.session import GameState
from game.shared.audio import get_island_music, get_click_sound
from game.shared.widgets.menu import draw_scene_title, draw_footer
from game.screens.background import draw_menu_backdrop


class FrontScene(arcade.View):
    """Base view for front-of-game screens: dims the island painting, runs
    island BGM, activates the 1920x1080 canvas camera, and forwards events
    to the active menu."""

    TITLE = ""
    FOOTER = "W/S or mouse to choose - ENTER to select - F11 for Fullscreen"

    def __init__(self, state: GameState = None):
        super().__init__()
        self.state = state or GameState()
        self.music = get_island_music()
        self.elapsed = 0.0
        self.menu = None

    def on_show_view(self):
        arcade.set_background_color(arcade.color.BLACK)
        self.music.start()
        get_click_sound().load()

    def on_update(self, dt):
        self.elapsed += dt
        self.music.keep_going(dt)

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        if self.TITLE:
            draw_scene_title(self.TITLE)

    def on_draw(self):
        self.clear()
        # Scale 1920x1080 canvas into 1280x720 window or fullscreen
        with self.window.canvas_camera.activate():
            self.draw_behind()
            if self.menu:
                self.menu.draw()
            draw_footer(self.FOOTER)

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
