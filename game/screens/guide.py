"""GuideScene: application screen."""

import arcade

from game.app.constants import SCREEN_WIDTH, WOOD, WOOD_DARK_PROTOTYPE as WOOD_DARK
from game.app.session import GameState
from game.shared.widgets.menu import Menu
from game.shared.dialogue.box import DialogueBox


from game.screens.base import FrontScene
from game.screens.title import TitleScene


class GuideScene(FrontScene):
    """Controls and keybindings reference."""

    TITLE = "How to play"
    FOOTER = "ENTER or click Back to return to the title - ESCAPE does too"
    BACK = "Back"

    CONTROLS = (
        ("W A S D", "Walk the beach and the pier. He keeps facing"),
        ("", "whichever way you last walked him."),
        ("SPACE", "Hop."),
        ("Q", "Take the fishing rod out, or put it away."),
        ("Mouse", "Aim. Click the open sea while stood at the"),
        ("", "shore to fish it, then take the rod."),
        ("Click a fish", "Hook one you can see - the rod has to be out."),
        ("ENTER", "Answer a message box. Start a new day once"),
        ("", "the day's catch is in."),
        ("ESCAPE", "Back out of a question."),
    )

    PANEL = (220, 220, SCREEN_WIDTH - 220, 800)

    def __init__(self, state: GameState, return_view=None):
        super().__init__(state)
        self.return_view = return_view
        self.menu = Menu((self.BACK,), top=180, width=300)

    def draw_behind(self):
        super().draw_behind()
        left, bottom, right, top = self.PANEL
        arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, WOOD)
        arcade.draw_lrbt_rectangle_outline(left - 6, right + 6, bottom - 6, top + 6,
                                           WOOD_DARK, 3)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, DialogueBox.PAPER)
        line_y = top - 46
        for key, meaning in self.CONTROLS:
            arcade.draw_text(key, left + 40, line_y, DialogueBox.INK,
                              font_size=19, bold=True)
            arcade.draw_text(meaning, left + 240, line_y, DialogueBox.INK,
                              font_size=19, bold=True)
            line_y -= 44

    def taken(self, chosen):
        if self.return_view is not None:
            self.window.show_view(self.return_view)
        else:
            self.window.show_view(TitleScene(self.state))

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.taken(self.BACK)
        else:
            super().on_key_press(key, modifiers)
