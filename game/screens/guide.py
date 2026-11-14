"""GuideScene: the controls page."""

import arcade

from game.app.constants import SCREEN_WIDTH
from game.app.session import GameState
from game.shared.text import label
from game.shared.widgets import panel
from game.shared.widgets.menu import Menu
from game.screens.background import draw_menu_backdrop


from game.screens.base import FrontScene
from game.screens.title import TitleScene


class GuideScene(FrontScene):
    """Every control in the game, grouped and drawn as keyboard keys."""

    TITLE = "Controls"
    FOOTER = "ENTER back - ESCAPE back"
    BACK = "Back"

    # (heading, ((keys, joiner, description), ...)). `joiner` sits between
    # the keys: "" for keys pressed together, "/" for alternatives.
    LEFT_COLUMN = (
        ("Getting around", (
            (("W", "A", "S", "D"), "", "Walk"),
            (("Space",), "", "Hop"),
            (("E",), "", "Hold to talk or use things"),
        )),
        ("Conversations", (
            (("Enter",), "", "Continue, or pick an answer"),
            (("W", "S"), "/", "Move between answers"),
            (("Esc",), "", "Back out of a question"),
        )),
    )
    RIGHT_COLUMN = (
        ("Your journal", (
            (("M",), "", "Open the island map"),
            (("Tab", "I"), "/", "Open the ingredient checklist"),
        )),
        ("Game", (
            (("Esc",), "", "Pause, or close a popup"),
            (("F11",), "", "Fullscreen (or Alt + Enter)"),
            (("Q",), "", "Fishing rod, where available"),
        )),
    )

    PANEL = (250, 250, SCREEN_WIDTH - 250, 905)
    COLUMNS = (330, 1010)
    KEY_SIZE = 19
    KEY_HEIGHT = 42
    ROW_GAP = 62
    SECTION_GAP = 34

    def __init__(self, state: GameState, return_view=None):
        super().__init__(state)
        self.return_view = return_view
        self.menu = Menu((self.BACK,), top=205, width=300)
        self._texts = {}

    def _text(self, text, size, colour):
        item = self._texts.get((text, size))
        if item is None:
            item = label(text, 0, 0, colour, size, anchor_y="center")
            self._texts[(text, size)] = item
        return item

    def _draw_column(self, x, top, sections):
        y = top
        for heading, rows in sections:
            arcade.draw_circle_filled(x + 10, y, 9, panel.CORAL)
            arcade.draw_circle_filled(x + 10, y, 4, panel.PAPER)
            title = self._text(heading, 26, (150, 60, 44))
            title.position = (x + 30, y + 1)
            title.draw()
            arcade.draw_line(x, y - 26, x + 600, y - 26, (214, 190, 150), 2)
            y -= 72
            for keys, joiner, description in rows:
                key_x = x
                for index, key in enumerate(keys):
                    if index and joiner:
                        sep = self._text(joiner, 22, (150, 128, 104))
                        sep.position = (key_x + 2, y)
                        sep.draw()
                        key_x += 18
                    key_x += panel.draw_keycap(key_x, y, key, self.KEY_SIZE,
                                               self.KEY_HEIGHT) + 6
                words = self._text(description, 22, panel.INK)
                words.position = (x + 220, y)
                words.draw()
                y -= self.ROW_GAP
            y -= self.SECTION_GAP

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        left, bottom, right, top = self.PANEL
        panel.draw_panel(left, bottom, right, top, radius=30)
        panel.draw_ribbon(SCREEN_WIDTH / 2, top + 8, self.TITLE, size=32)
        self._draw_column(self.COLUMNS[0], top - 100, self.LEFT_COLUMN)
        self._draw_column(self.COLUMNS[1], top - 100, self.RIGHT_COLUMN)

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
