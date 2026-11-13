"""SettingsScene: application screen."""

import math
import os
import arcade

from game.app.constants import SCREEN_WIDTH, GENERATED_DIR
from game.screens.settings_art import ensure_settings_slices
from game.app.session import GameState
from game.shared.audio import (
    get_island_music,
    get_farm_music,
    get_click_sound,
    get_catching_music,
    get_mythical_music,
)
from game.screens.background import draw_menu_backdrop
from game.shared.text import label
from game.shared.widgets import panel


from game.screens.base import FrontScene
from game.screens.title import TitleScene


class SettingsScene(FrontScene):
    """High-fidelity Settings scene using hand-painted sprites:
    - A code-drawn rounded paper panel with a ribbon heading (same as Guide/About)
    - slider_bamboo.png: Bamboo slider tracks for Music and Sound
    - knob_coin.png: Round gold coin slider thumb for Music
    - knob_shell.png: Seashell slider thumb for Sound
    - icon_lantern.png: Red paper lantern row indicator
    - Display Mode: Clean toggle between Windowed (720p) and Fullscreen (F11)
    - Stylized Amber Back Button (skipping the sprite sheet's back button per user request)
    """

    FOOTER = "W/S row - A/D adjust - ENTER toggle - ESCAPE back"
    ROW_NAMES = ("Music", "Sound", "Display")
    PANEL = (350, 130, 1570, 730)   # left, bottom, right, top
    BACK = "Back"

    STEP = 5                     # Level change per keypress
    TOTAL_ROWS = 4               # 0: Music, 1: Sound, 2: Display Mode, 3: Back Button

    def __init__(self, state: GameState, return_view=None):
        super().__init__(state)
        self.return_view = return_view
        self.menu = None         # We render our clean custom Back button directly
        self.row = 0
        self.dragging = False

        # Auto-heal UI slices if missing from generated_assets/ui/
        ensure_settings_slices()
        ui_dir = os.path.join(GENERATED_DIR, "ui")
        self.bamboo_tex = arcade.load_texture(os.path.join(ui_dir, "slider_bamboo.png"))
        self.coin_tex = arcade.load_texture(os.path.join(ui_dir, "knob_coin.png"))
        self.shell_tex = arcade.load_texture(os.path.join(ui_dir, "knob_shell.png"))
        self.lantern_tex = arcade.load_texture(os.path.join(ui_dir, "icon_lantern.png"))

        # Main Board Sprite (centered on 1920x1080 canvas)

        # Bamboo tracks (Music & Sound)
        self.bamboo_x = 1040
        self.row_y = [585, 470, 355]
        self.track_left = 720
        self.track_right = 1360
        self.track_width = self.track_right - self.track_left

        self.bamboo_music = arcade.Sprite(self.bamboo_tex, scale=1.0)
        self.bamboo_music.center_x = self.bamboo_x
        self.bamboo_music.center_y = self.row_y[0]

        self.bamboo_sound = arcade.Sprite(self.bamboo_tex, scale=1.0)
        self.bamboo_sound.center_x = self.bamboo_x
        self.bamboo_sound.center_y = self.row_y[1]

        # Knobs & Indicator
        self.coin_sprite = arcade.Sprite(self.coin_tex, scale=0.42)
        self.shell_sprite = arcade.Sprite(self.shell_tex, scale=0.42)
        self.lantern_sprite = arcade.Sprite(self.lantern_tex, scale=0.34)
        self.lantern_x = 440

        # SpriteLists for efficient GPU batch drawing (Arcade 3.x)
        self.static_sprites = arcade.SpriteList()
        self.static_sprites.append(self.bamboo_music)
        self.static_sprites.append(self.bamboo_sound)

        self.dynamic_sprites = arcade.SpriteList()
        self.dynamic_sprites.append(self.coin_sprite)
        self.dynamic_sprites.append(self.shell_sprite)
        self.dynamic_sprites.append(self.lantern_sprite)

        # Display mode button rects
        disp_y = self.row_y[2]
        self.win_btn_rect = (720, disp_y - 25, 1020, disp_y + 25)
        self.full_btn_rect = (1060, disp_y - 25, 1360, disp_y + 25)

        # Clean Back button (centered below the board, custom stylized button)
        self.back_btn_w = 260
        self.back_btn_h = 56
        self.back_btn_y = 195
        self.back_btn_rect = (
            SCREEN_WIDTH / 2 - self.back_btn_w / 2, self.back_btn_y - self.back_btn_h / 2,
            SCREEN_WIDTH / 2 + self.back_btn_w / 2, self.back_btn_y + self.back_btn_h / 2,
        )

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

    def _set_from_x(self, index, x):
        if index >= len(self.levels):
            return
        share = (x - self.track_left) / self.track_width
        level = round(min(max(share, 0.0), 1.0) * 100 / self.STEP) * self.STEP
        name, was, apply = self.levels[index]
        if level != was:
            apply(level)

    def toggle_display_mode(self):
        if hasattr(self.window, "toggle_fullscreen"):
            self.window.toggle_fullscreen()
        else:
            self.window.set_fullscreen(not self.window.fullscreen)
        get_click_sound().play()

    def _text(self, key, text, size, color=panel.INK, **kwargs):
        """A cached label, its string updated in place."""
        cache = self.__dict__.setdefault("_texts", {})
        item = cache.get(key)
        if item is None:
            item = label(text, 0, 0, color, size, **kwargs)
            cache[key] = item
        if item.text != text:
            item.text = text
        if tuple(item.color[:3]) != tuple(color[:3]):
            item.color = color
        return item

    def _draw_back_button(self):
        left, bottom, right, top = self.back_btn_rect
        panel.draw_button(left, bottom, right, top, self.BACK, self.row == 3)

    def _draw_row_band(self):
        """A soft honey band behind the selected row."""
        if self.row not in (0, 1, 2):
            return
        y = self.row_y[self.row]
        panel.draw_rounded(400, y - 42, 1530, y + 42, 26, (255, 214, 120, 70))

    def _draw_value(self, y, value):
        left, right = 1395, 1505
        panel.draw_pill(left, y - 24, right, y + 24, panel.PAPER, panel.TIMBER, 3)
        text = self._text(("value", y), f"{value}%", 22, anchor_x="center",
                          anchor_y="center")
        text.position = ((left + right) / 2, y + 1)
        text.draw()

    def _draw_display_switch(self, y, is_full):
        """A two-way switch; the honey knob slides to the active side."""
        left, right = self.win_btn_rect[0], self.full_btn_rect[2]
        middle = (left + right) / 2
        panel.draw_pill(left, y - 30, right, y + 30, (236, 222, 196), panel.TIMBER, 4)
        target = 1.0 if is_full else 0.0
        self._switch = getattr(self, "_switch", target)
        self._switch += (target - self._switch) * 0.25
        knob_left = left + 6 + (middle - left) * self._switch
        panel.draw_pill(knob_left, y - 24, knob_left + (middle - left) - 12, y + 24,
                        panel.HONEY, panel.TIMBER_LIGHT, 2)
        for name, centre, active in (("Windowed", (left + middle) / 2, not is_full),
                                     ("Fullscreen", (middle + right) / 2, is_full)):
            colour = panel.INK if active else (150, 128, 104)
            text = self._text(("switch", name), name, 22, colour,
                              anchor_x="center", anchor_y="center")
            text.position = (centre, y + 1)
            text.draw()

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)

        # Rounded paper panel with a ribbon heading, then the bamboo tracks.
        panel.draw_panel(*self.PANEL, radius=34, rim_width=5)
        panel.draw_ribbon(SCREEN_WIDTH / 2, self.PANEL[3] + 6, "Settings", size=32)
        self.static_sprites.draw()
        self._draw_row_band()

        music_vol = self.levels[0][1]
        sound_vol = self.levels[1][1]
        self.coin_sprite.center_x = self.track_left + self.track_width * (music_vol / 100)
        self.coin_sprite.center_y = self.row_y[0]
        self.shell_sprite.center_x = self.track_left + self.track_width * (sound_vol / 100)
        self.shell_sprite.center_y = self.row_y[1]
        if self.row in (0, 1, 2):
            self.lantern_sprite.visible = True
            bob = math.sin(self.elapsed * 4.0) * 3.5
            self.lantern_sprite.center_x = self.lantern_x
            self.lantern_sprite.center_y = self.row_y[self.row] + bob
        else:
            self.lantern_sprite.visible = False
        self.dynamic_sprites.draw()

        for index, name in enumerate(self.ROW_NAMES):
            colour = (150, 60, 44) if index == self.row else panel.INK
            text = self._text(("name", index), name, 30, colour, anchor_y="center")
            text.position = (520, self.row_y[index] + 1)
            text.draw()
        self._draw_value(self.row_y[0], music_vol)
        self._draw_value(self.row_y[1], sound_vol)
        self._draw_display_switch(self.row_y[2],
                                  bool(getattr(self.window, "fullscreen", False)))
        self._draw_back_button()

    def taken(self, chosen):
        get_click_sound().play()
        if self.return_view is not None:
            self.window.show_view(self.return_view)
        else:
            self.window.show_view(TitleScene(self.state))

    def on_mouse_press(self, x, y, button, modifiers):
        # 1. Back button
        b_left, b_bottom, b_right, b_top = self.back_btn_rect
        if b_left <= x <= b_right and b_bottom <= y <= b_top:
            self.taken(self.BACK)
            return

        # 2. Display mode buttons
        w1_left, w1_bottom, w1_right, w1_top = self.win_btn_rect
        w2_left, w2_bottom, w2_right, w2_top = self.full_btn_rect
        if w1_left <= x <= w1_right and w1_bottom <= y <= w1_top:
            self.row = 2
            if getattr(self.window, "fullscreen", False):
                self.toggle_display_mode()
            return
        if w2_left <= x <= w2_right and w2_bottom <= y <= w2_top:
            self.row = 2
            if not getattr(self.window, "fullscreen", False):
                self.toggle_display_mode()
            return

        # 3. Sliders (Music & Sound)
        for index in range(len(self.levels)):
            y_track = self.row_y[index]
            if self.track_left - 25 <= x <= self.track_right + 25 and y_track - 25 <= y <= y_track + 25:
                self.row = index
                self.dragging = True
                self._set_from_x(index, x)
                return

    def on_mouse_motion(self, x, y, dx, dy):
        b_left, b_bottom, b_right, b_top = self.back_btn_rect
        if b_left <= x <= b_right and b_bottom <= y <= b_top:
            self.row = 3
            return

        w1_left, w1_bottom, w1_right, w1_top = self.win_btn_rect
        w2_left, w2_bottom, w2_right, w2_top = self.full_btn_rect
        if (w1_left <= x <= w1_right and w1_bottom <= y <= w1_top) or \
           (w2_left <= x <= w2_right and w2_bottom <= y <= w2_top):
            self.row = 2
            return

        if self.dragging and self.row in (0, 1):
            self._set_from_x(self.row, x)
            return

        for index in range(len(self.levels)):
            y_track = self.row_y[index]
            if self.track_left - 25 <= x <= self.track_right + 25 and y_track - 25 <= y <= y_track + 25:
                self.row = index
                return

    def on_mouse_release(self, x, y, button, modifiers):
        self.dragging = False

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ESCAPE,):
            self.taken(self.BACK)
        elif key in (arcade.key.W, arcade.key.UP):
            self.row = (self.row - 1) % self.TOTAL_ROWS
            get_click_sound().play()
        elif key in (arcade.key.S, arcade.key.DOWN):
            self.row = (self.row + 1) % self.TOTAL_ROWS
            get_click_sound().play()
        elif key in (arcade.key.A, arcade.key.LEFT, arcade.key.D, arcade.key.RIGHT):
            if self.row in (0, 1):
                name, level, apply = self.levels[self.row]
                step = self.STEP if key in (arcade.key.D, arcade.key.RIGHT) else -self.STEP
                apply(min(max(level + step, 0), 100))
            elif self.row == 2:
                self.toggle_display_mode()
        elif key in (arcade.key.ENTER, arcade.key.RETURN, arcade.key.SPACE):
            if self.row == 2:
                self.toggle_display_mode()
            elif self.row == 3:
                self.taken(self.BACK)
