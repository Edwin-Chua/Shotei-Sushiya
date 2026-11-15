"""TitleScene: application screen."""

import math

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.session import GameState
from game.shared.text import draw_outlined, label
from game.shared.widgets import panel
from game.shared.widgets.menu import Menu
from game.shared.widgets.sparkle import draw_sparkle
from game.screens.background import draw_menu_backdrop


from game.screens.base import FrontScene


class TitleScene(FrontScene):
    """The main start screen: the game's logo, a subtitle ribbon and the
    menu buttons over the island painting."""

    START, ABOUT, SETTINGS, GUIDE = "Start Game", "About", "Settings", "Guide"

    LOGO = "Shōtei Sushiya"
    LOGO_SIZE = 96
    LOGO_Y = 720
    LOGO_FACE = (255, 238, 184)
    LOGO_DEPTH = (230, 132, 64)
    LOGO_OUTLINE = (62, 36, 22)
    SUBTITLE = "Dining Adventure"
    SPARKLES = ((-470, 70, 0.0), (455, 92, 1.3), (-560, -40, 2.4), (545, -30, 3.1))

    def __init__(self, state: GameState = None):
        super().__init__(state)
        # Four buttons on the shared 1920x1080 canvas, below the subtitle.
        self.menu = Menu((self.START, self.ABOUT, self.SETTINGS, self.GUIDE), top=520, width=418)
        self.menu.HEIGHT = 68        # a little taller than the shared default (65)
        self._depth = None
        self._face = None

    def _draw_glow(self):
        """A soft warm light behind the logo so it lifts off the painting."""
        for step in range(12):
            radius = 600 - step * 40
            arcade.draw_ellipse_filled(SCREEN_WIDTH / 2, self.LOGO_Y - 40,
                                       radius * 2.2, radius * 0.7, (255, 214, 140, 7))

    def _draw_logo(self):
        x = SCREEN_WIDTH / 2
        y = self.LOGO_Y + math.sin(self.elapsed * 1.6) * 5
        if self._face is None:
            self._depth = label(self.LOGO, 0, 0, self.LOGO_DEPTH, self.LOGO_SIZE,
                                anchor_x="center", anchor_y="center")
            self._face = label(self.LOGO, 0, 0, self.LOGO_FACE, self.LOGO_SIZE,
                               anchor_x="center", anchor_y="center")
        # A thick dark outline around both the raised face and its orange
        # underside, so the letters read as chunky 3D sign lettering.
        draw_outlined(self.LOGO, x, y - 9, self.LOGO_OUTLINE, self.LOGO_SIZE,
                      outline=self.LOGO_OUTLINE, thickness=8)
        draw_outlined(self.LOGO, x, y, self.LOGO_OUTLINE, self.LOGO_SIZE,
                      outline=self.LOGO_OUTLINE, thickness=8, shadow=False)
        self._depth.position = (x, y - 8)
        self._depth.draw()
        self._face.position = (x, y)
        self._face.draw()
        for dx, dy, phase in self.SPARKLES:
            twinkle = (math.sin(self.elapsed * 2.4 + phase) + 1) / 2
            if twinkle > 0.15:
                draw_sparkle(x + dx, y + dy, 10 + 14 * twinkle, (255, 236, 160))

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (10, 18, 26, 40))
        self._draw_glow()
        self._draw_logo()
        panel.draw_ribbon(SCREEN_WIDTH / 2, self.LOGO_Y - 120, self.SUBTITLE, size=26)

    def taken(self, chosen):
        if chosen == self.START:
            # Imported here rather than at the top: character_select imports
            # TitleScene back for its ESCAPE key.
            from game.screens.character_select import CharacterSelectScene

            # A new game, not a resumed one. Quitting from a pause menu comes
            # back here carrying the old session (island, inventory, quest
            # flags) so Settings and Guide can round-trip; Start Game drops
            # all of that and keeps only the player's own preferences.
            old = self.state
            self.state = GameState(character=old.character,
                                   music_volume=old.music_volume,
                                   sfx_volume=old.sfx_volume)
            self.window.show_view(CharacterSelectScene(self.state))
        elif chosen == self.SETTINGS:
            from game.screens.settings import SettingsScene
            self.window.show_view(SettingsScene(self.state))
        elif chosen == self.GUIDE:
            from game.screens.guide import GuideScene
            self.window.show_view(GuideScene(self.state))
        elif chosen == self.ABOUT:
            from game.screens.about import AboutScene

            self.window.show_view(AboutScene(self.state))

