"""
scenes/main_menu.py - Front-of-Game Scenes (Title, Settings, Guide).

Self-contained module housing:
  - FrontScene: Shared base view (dimmed island backdrop, BGM lifecycle,
    Camera2D canvas activation, and menu event dispatch).
  - TitleScene: The main title screen ("Shōtei Sushiya"), start button,
    settings, and guide navigation.
  - SettingsScene: In-game audio volume controls (Music & Sound sliders).
  - GuideScene: Keyboard & mouse controls tutorial.
"""

import arcade

from core.constants import SCREEN_WIDTH, SCREEN_HEIGHT, WOOD, WOOD_DARK_PROTOTYPE as WOOD_DARK
from core.state import GameState
from core.audio import (
    get_island_music,
    get_farm_music,
    get_click_sound,
    get_catching_music,
    get_mythical_music,
)
from ui.menu import (
    Menu,
    draw_menu_backdrop,
    draw_readable_text,
    draw_scene_title,
    draw_footer,
)
from ui.dialogue_box import DialogueBox


# =========================================================================
# 1. SHARED FRONT SCENE BASE VIEW
# =========================================================================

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


# =========================================================================
# 2. TITLE SCENE (MAIN START MENU)
# =========================================================================

class TitleScene(FrontScene):
    """The main start screen: centered title, subtitle, and menu buttons."""

    START, SETTINGS, GUIDE = "Start Game", "Settings", "Guide"

    def __init__(self, state: GameState = None):
        super().__init__(state)
        # Centered vertically in 1920x1080 canvas: buttons span y = 299 to 530
        self.menu = Menu((self.START, self.SETTINGS, self.GUIDE), top=530, width=460)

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
            from scenes.character_select import CharacterSelectScene

            self.window.show_view(CharacterSelectScene(self.state))
        elif chosen == self.SETTINGS:
            self.window.show_view(SettingsScene(self.state))
        elif chosen == self.GUIDE:
            self.window.show_view(GuideScene(self.state))


# Alias for intuitive naming
MainMenuScene = TitleScene


# =========================================================================
# 3. SETTINGS SCENE
# =========================================================================

class SettingsScene(FrontScene):
    """Audio volume controls for Music and Sound effects."""

    TITLE = "Settings"
    FOOTER = ("W/S to pick a row, A/D to set it - or drag the bar - "
              "ENTER or ESCAPE to go back")
    BACK = "Back"

    STEP = 5                     # Level change per keypress
    BAR = (680, 1300)            # Slider track left & right
    ROW_TOP = 640
    ROW_GAP = 110
    PANEL = (320, 270, SCREEN_WIDTH - 320, 760)

    def __init__(self, state: GameState, return_view=None):
        super().__init__(state)
        self.return_view = return_view
        self.menu = Menu((self.BACK,), top=230, width=300)
        self.row = 0
        self.dragging = False

    @property
    def levels(self):
        return (("Music", get_island_music().volume, self._set_music),
                ("Sound", get_click_sound().volume, self._set_sound))

    @staticmethod
    def _set_music(level):
        for track in (get_island_music(), get_catching_music(),
                      get_mythical_music(), get_farm_music()):
            track.volume = level

    @staticmethod
    def _set_sound(level):
        get_click_sound().volume = level
        get_click_sound().play()

    def _row_rect(self, index):
        top = self.ROW_TOP - index * self.ROW_GAP
        return (self.BAR[0], top - 32, self.BAR[1], top)

    def _set_from_x(self, index, x):
        left, _, right, _ = self._row_rect(index)
        share = (x - left) / (right - left)
        level = round(min(max(share, 0.0), 1.0) * 100 / self.STEP) * self.STEP
        name, was, apply = self.levels[index]
        if level != was:
            apply(level)

    def draw_behind(self):
        super().draw_behind()
        left, bottom, right, top = self.PANEL
        arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6, WOOD)
        arcade.draw_lrbt_rectangle_outline(left - 6, right + 6, bottom - 6, top + 6,
                                           WOOD_DARK, 3)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, DialogueBox.PAPER)

        for index, (name, level, _) in enumerate(self.levels):
            bar_left, bar_bottom, bar_right, bar_top = self._row_rect(index)
            on_this = index == self.row
            arcade.draw_text(name, left + 50, (bar_bottom + bar_top) / 2,
                              DialogueBox.INK, font_size=24, anchor_y="center",
                              bold=True)
            if on_this:
                arcade.draw_triangle_filled(left + 24, bar_top - 6, left + 24,
                                            bar_bottom + 6,
                                            left + 40, (bar_bottom + bar_top) / 2,
                                            DialogueBox.INK)
            arcade.draw_lrbt_rectangle_filled(bar_left, bar_right, bar_bottom, bar_top,
                                              (222, 212, 190))
            if level:
                arcade.draw_lrbt_rectangle_filled(
                    bar_left, bar_left + (bar_right - bar_left) * level / 100,
                    bar_bottom, bar_top, DialogueBox.PICKED)
            arcade.draw_lrbt_rectangle_outline(bar_left, bar_right, bar_bottom, bar_top,
                                               WOOD_DARK, 2)
            arcade.draw_text(f"{level:>3}", bar_right + 26,
                              (bar_bottom + bar_top) / 2, DialogueBox.INK,
                              font_size=22, anchor_y="center", bold=True)

    def taken(self, chosen):
        if self.return_view is not None:
            self.window.show_view(self.return_view)
        else:
            self.window.show_view(TitleScene(self.state))

    def on_mouse_press(self, x, y, button, modifiers):
        for index in range(len(self.levels)):
            left, bottom, right, top = self._row_rect(index)
            if left - 8 <= x <= right + 8 and bottom - 10 <= y <= top + 10:
                self.row = index
                self.dragging = True
                self._set_from_x(index, x)
                return
        super().on_mouse_press(x, y, button, modifiers)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.dragging:
            self._set_from_x(self.row, x)
        else:
            super().on_mouse_motion(x, y, dx, dy)

    def on_mouse_release(self, x, y, button, modifiers):
        self.dragging = False

    def on_key_press(self, key, modifiers):
        rows = len(self.levels)
        if key in (arcade.key.ESCAPE,):
            self.taken(self.BACK)
        elif key in (arcade.key.W, arcade.key.UP):
            self.row = (self.row - 1) % rows
        elif key in (arcade.key.S, arcade.key.DOWN):
            self.row = (self.row + 1) % rows
        elif key in (arcade.key.A, arcade.key.LEFT, arcade.key.D, arcade.key.RIGHT):
            name, level, apply = self.levels[self.row]
            step = self.STEP if key in (arcade.key.D, arcade.key.RIGHT) else -self.STEP
            apply(min(max(level + step, 0), 100))
        else:
            super().on_key_press(key, modifiers)


# =========================================================================
# 4. GUIDE SCENE
# =========================================================================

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
