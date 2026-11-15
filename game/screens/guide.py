"""GuideScene: the controls page.

Opened from the title screen it lists every control in the game. Opened from
a scene's pause menu it lists only that scene's: each row names the key it
needs, and a row shows only if the scene's own hint bar (its FOOTER, the
keycap strip along the bottom of the screen) lists that key. So the fishing
rod shows on the fishing island and nowhere else, and a key a scene adds to
its hint bar turns up in its guide without the guide being touched.
"""

import arcade

from game.app.constants import SCREEN_WIDTH
from game.app.session import GameState
from game.shared.text import label
from game.shared.widgets import panel
from game.shared.widgets.hints import parse_hints
from game.shared.widgets.menu import Menu
from game.screens.background import draw_menu_backdrop


from game.screens.base import FrontScene
from game.screens.title import TitleScene


class GuideScene(FrontScene):
    """The controls, grouped and drawn as keyboard keys - every one of them,
    or only those of the scene the guide was opened from."""

    TITLE = "Controls"
    FOOTER = "ENTER back - ESCAPE back"
    BACK = "Back"

    # (heading, ((keys, joiner, description, needs), ...)). `joiner` sits
    # between the keys: "" for keys pressed together, "/" for alternatives.
    # `needs` is the key, as the hint bar names it (hints.parse_hints), that
    # a scene's hint bar has to list for the row to show there - or a tuple
    # of keys it has to list all of, or None for a row every scene shows. A
    # section with no rows left to show is left out.
    LEFT_COLUMN = (
        ("Getting around", (
            (("W", "A", "S", "D"), "", "Walk", "WASD"),
            (("Shift",), "", "Hold to run", "Shift"),
            (("Space",), "", "Hop", "Space"),
            (("E",), "", "Hold to talk or use things", "E"),
        )),
        ("Conversations", (
            (("Enter",), "", "Continue, or pick an answer", None),
            (("W", "S"), "/", "Move between answers", None),
            # Out walking, ESCAPE backs out of a question before it pauses;
            # a fish met face to face asks nothing that can be backed out of.
            (("Esc",), "", "Back out of a question", "WASD"),
        )),
    )
    RIGHT_COLUMN = (
        ("Fishing", (
            (("Q",), "", "Take out or put away the rod", "Q"),
            (("Mouse",), "", "Click the sea or a fish", ("Q", "Mouse")),
            (("X",), "", "Punch a hooked fish to stun it", "X"),
        )),
        ("Your journal", (
            (("M",), "", "Open the island map", "M"),
            (("Tab", "I"), "/", "Open the ingredient checklist", "Tab / I"),
        )),
        ("Game", (
            (("Esc",), "", "Pause, or close a popup", None),
            (("F11",), "", "Fullscreen (or Alt + Enter)", None),
        )),
    )
    # A hint bar that lists Tab alone still has I working beside it: the
    # shared controls take either for the checklist.
    SAME_KEY = {"Tab": "Tab / I"}

    PANEL = (250, 235, SCREEN_WIDTH - 250, 925)
    COLUMNS = (330, 1010)
    KEY_SIZE = 19
    KEY_HEIGHT = 42
    # The full spacing down a column: from a heading to its first row, from
    # row to row, and the extra between sections. A scene with more rows
    # than fit has them all drawn a little closer, never off the panel.
    HEADING_GAP = 72
    ROW_GAP = 62
    SECTION_GAP = 34
    FIRST_HEADING = 100     # below the panel's top
    LAST_ROW = 44           # the lowest a row's middle sits above its bottom

    def __init__(self, state: GameState, return_view=None):
        super().__init__(state)
        self.return_view = return_view
        self.menu = Menu((self.BACK,), top=205, width=300)
        self._texts = {}
        self.hints = self._scene_hints(return_view)
        self.left = self._showing(self.LEFT_COLUMN)
        self.right = self._showing(self.RIGHT_COLUMN)
        left, bottom, right, top = self.PANEL
        room = (top - self.FIRST_HEADING) - (bottom + self.LAST_ROW)
        tallest = max(self._height(self.left), self._height(self.right))
        self.spacing = min(1.0, room / tallest) if tallest else 1.0

    def _scene_hints(self, scene):
        """The keys the scene's hint bar lists, or None from the title
        screen (or a scene with no hint bar), where everything is shown."""
        footer = getattr(scene, "FOOTER", None)
        if not footer:
            return None
        return {self.SAME_KEY.get(key, key) for key, _action in parse_hints(footer) if key}

    def _shows(self, needs):
        if needs is None or self.hints is None:
            return True
        keys = needs if isinstance(needs, tuple) else (needs,)
        return all(key in self.hints for key in keys)

    def _showing(self, column):
        """The column's sections, each with only the rows this guide shows,
        and without any section left empty."""
        sections = []
        for heading, rows in column:
            rows = tuple(row for row in rows if self._shows(row[3]))
            if rows:
                sections.append((heading, rows))
        return tuple(sections)

    def _height(self, sections):
        """How far below its first heading a column's last row sits, at the
        full spacing."""
        if not sections:
            return 0
        rows = sum(len(row_list) for _heading, row_list in sections)
        return (len(sections) * self.HEADING_GAP + (rows - len(sections)) * self.ROW_GAP
                + (len(sections) - 1) * (self.ROW_GAP + self.SECTION_GAP))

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
            y -= self.HEADING_GAP * self.spacing
            for keys, joiner, description, _needs in rows:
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
                y -= self.ROW_GAP * self.spacing
            y -= self.SECTION_GAP * self.spacing

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        left, bottom, right, top = self.PANEL
        panel.draw_panel(left, bottom, right, top, radius=30)
        panel.draw_ribbon(SCREEN_WIDTH / 2, top + 8, self.TITLE, size=32)
        self._draw_column(self.COLUMNS[0], top - self.FIRST_HEADING, self.left)
        self._draw_column(self.COLUMNS[1], top - self.FIRST_HEADING, self.right)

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
