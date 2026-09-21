"""
scenes/character_select.py - who the player walks around as.

Sits between the title screen and the movement sandbox: pick the fisherman
or the fisherwoman, and that choice is written onto GameState.character,
which is what core/player.get_character_art() reads to decide which pose
sheet to cut up.

Deliberately NOT a FrontScene. The front-of-game screens draw the dimmed
island painting behind themselves, and this screen wants nothing behind it
at all - a plain black field, so the two names are the only thing on it.
Everything else about it matches the rest of the front end: the same Menu
widget, the same footer, the island BGM left running, and the click sound
pre-loaded so the first press is not silent.
"""

import arcade

from core.constants import SCREEN_WIDTH, FISHERMEN, DEFAULT_FISHERMAN
from core.state import GameState
from core.audio import get_island_music, get_click_sound
from ui.menu import Menu, draw_readable_text, draw_footer


class CharacterSelectScene(arcade.View):
    """Two names on black. Choosing one drops the player into the sandbox."""

    FOOTER = ("W/S or mouse to choose - ENTER to select - "
              "ESCAPE to go back - F11 for Fullscreen")

    def __init__(self, state: GameState = None):
        super().__init__()
        self.state = state or GameState()
        self.music = get_island_music()

        # The two labels are the display names out of the FISHERMEN table
        # rather than typed again here, so the screen cannot disagree with
        # the art it is choosing between. Ordered male first, to match the
        # order the table is written in.
        self.keys = list(FISHERMEN)
        self.labels = [FISHERMEN[key][0] for key in self.keys]
        self.menu = Menu(self.labels, top=620, width=520)

    def on_show_view(self):
        arcade.set_background_color(arcade.color.BLACK)
        self.music.start()
        get_click_sound().load()

    def on_update(self, dt):
        self.music.keep_going(dt)

    def on_draw(self):
        self.clear()
        # Scale the 1920x1080 canvas into the window, the same as every
        # other view - the window maps mouse coordinates into this space.
        with self.window.canvas_camera.activate():
            draw_readable_text("Who are you today?", SCREEN_WIDTH / 2, 780,
                               (255, 235, 180), font_size=52, anchor_x="center")
            draw_readable_text("Pick who walks the islands.", SCREEN_WIDTH / 2, 710,
                               (235, 228, 214), font_size=22, anchor_x="center")
            self.menu.draw()
            draw_footer(self.FOOTER)

    def taken(self, chosen):
        """Write the choice onto the shared state and start walking."""
        from scenes.playground import PlaygroundScene

        for key in self.keys:
            if FISHERMEN[key][0] == chosen:
                self.state.character = key
                break
        else:
            self.state.character = DEFAULT_FISHERMAN
        self.window.show_view(PlaygroundScene(self.state))

    def on_mouse_motion(self, x, y, dx, dy):
        self.menu.on_mouse_motion(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        chosen = self.menu.on_mouse_press(x, y)
        if chosen:
            self.taken(chosen)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            # Imported here rather than at the top: main_menu imports this
            # module to get here in the first place.
            from scenes.main_menu import TitleScene

            self.window.show_view(TitleScene(self.state))
            return
        chosen = self.menu.on_key_press(key)
        if chosen:
            self.taken(chosen)
