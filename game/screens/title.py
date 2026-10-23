"""TitleScene: application screen."""


from game.app.constants import SCREEN_WIDTH
from game.app.session import GameState
from game.shared.widgets.menu import Menu, draw_readable_text
from game.screens.background import draw_menu_backdrop


from game.screens.base import FrontScene


class TitleScene(FrontScene):
    """The main start screen: centered title, subtitle, and menu buttons."""

    START, ABOUT, SETTINGS, GUIDE = "Start Game", "About", "Settings", "Guide"

    def __init__(self, state: GameState = None):
        super().__init__(state)
        # Four buttons on the shared 1920x1080 canvas, below the subtitle.
        self.menu = Menu((self.START, self.ABOUT, self.SETTINGS, self.GUIDE), top=530, width=460)

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        # Centered game title with bold drop shadow
        draw_readable_text("Shōtei Sushiya", SCREEN_WIDTH / 2, 690,
                            (255, 235, 180), font_size=64, anchor_x="center")
        draw_readable_text("From the Sea to the Table", SCREEN_WIDTH / 2, 625,
                            (255, 250, 230), font_size=24, anchor_x="center")

    def taken(self, chosen):
        if chosen == self.START:
            # Imported here rather than at the top: character_select imports
            # TitleScene back for its ESCAPE key.
            from game.screens.character_select import CharacterSelectScene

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

MainMenuScene = TitleScene
