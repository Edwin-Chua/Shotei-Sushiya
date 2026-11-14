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
    get_fishing_music,
    get_click_sound,
    get_catching_music,
    get_mythical_music,
)
from game.screens.background import draw_menu_backdrop


from game.screens.base import FrontScene
from game.screens.title import TitleScene


class SettingsScene(FrontScene):
    """High-fidelity Settings scene using hand-painted sprites:
    - settings_board.png: Hanging ropes, timber frame, washi paper
    - slider_bamboo.png: Bamboo slider tracks for Music and Sound
    - knob_coin.png: Round gold coin slider thumb for Music
    - knob_shell.png: Seashell slider thumb for Sound
    - icon_lantern.png: Red paper lantern row indicator
    - Display Mode: Clean toggle between Windowed (720p) and Fullscreen (F11)
    - Stylized Amber Back Button (skipping the sprite sheet's back button per user request)
    """

    TITLE = ""
    FOOTER = "W/S to pick row - A/D or Click/Drag to adjust - ENTER/SPACE to toggle - ESCAPE to Back"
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
        self.board_tex = arcade.load_texture(os.path.join(ui_dir, "settings_board.png"))
        self.bamboo_tex = arcade.load_texture(os.path.join(ui_dir, "slider_bamboo.png"))
        self.coin_tex = arcade.load_texture(os.path.join(ui_dir, "knob_coin.png"))
        self.shell_tex = arcade.load_texture(os.path.join(ui_dir, "knob_shell.png"))
        self.lantern_tex = arcade.load_texture(os.path.join(ui_dir, "icon_lantern.png"))

        # Main Board Sprite (centered on 1920x1080 canvas)
        self.board_sprite = arcade.Sprite(self.board_tex, scale=1.35)
        self.board_sprite.center_x = SCREEN_WIDTH / 2
        self.board_sprite.center_y = 560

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
        self.static_sprites.append(self.board_sprite)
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
                      get_mythical_music(), get_farm_music(),
                      get_fishing_music()):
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

    def _draw_back_button(self):
        b_left, b_bottom, b_right, b_top = self.back_btn_rect
        picked = (self.row == 3)

        # Soft drop shadow
        arcade.draw_lrbt_rectangle_filled(b_left + 4, b_right + 4, b_bottom - 6, b_top - 6, (12, 18, 24, 140))

        # Outer wooden border
        frame_color = (255, 215, 140) if picked else (118, 64, 28)
        border_thick = 4 if picked else 3
        arcade.draw_lrbt_rectangle_outline(b_left, b_right, b_bottom, b_top, frame_color, border_thick)

        # Warm amber gradient fill
        fill_color = (248, 165, 62) if picked else (228, 134, 46)
        arcade.draw_lrbt_rectangle_filled(b_left, b_right, b_bottom, b_top, fill_color)

        # Top bevel highlight line
        arcade.draw_line(b_left + 4, b_top - 3, b_right - 4, b_top - 3, (255, 215, 130), 2)

        # Text
        arcade.draw_text("Back", SCREEN_WIDTH / 2 + 2, self.back_btn_y - 9, (20, 12, 6, 200),
                         font_size=23, anchor_x="center", bold=True)
        arcade.draw_text("Back", SCREEN_WIDTH / 2, self.back_btn_y - 7, (255, 252, 240),
                         font_size=23, anchor_x="center", bold=True)

        if picked:
            arcade.draw_triangle_filled(b_left + 22, self.back_btn_y + 8,
                                        b_left + 22, self.back_btn_y - 8,
                                        b_left + 35, self.back_btn_y, (255, 252, 240))

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)

        # 1. Hand-painted Wooden Settings Board & Bamboo Tracks
        self.static_sprites.draw()

        # 2. Update and draw dynamic knobs & indicator
        music_vol = self.levels[0][1]
        self.coin_sprite.center_x = self.track_left + self.track_width * (music_vol / 100)
        self.coin_sprite.center_y = self.row_y[0]

        sound_vol = self.levels[1][1]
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

        # 3. Text Labels & Level Numbers
        arcade.draw_text("Music", 520, self.row_y[0], (45, 30, 20),
                         font_size=28, anchor_y="center", bold=True)
        arcade.draw_text(f"{music_vol:>3}", 1410, self.row_y[0], (45, 30, 20),
                         font_size=26, anchor_y="center", bold=True)

        arcade.draw_text("Sound", 520, self.row_y[1], (45, 30, 20),
                         font_size=28, anchor_y="center", bold=True)
        arcade.draw_text(f"{sound_vol:>3}", 1410, self.row_y[1], (45, 30, 20),
                         font_size=26, anchor_y="center", bold=True)

        # 4. Display Mode (Row 2)
        disp_y = self.row_y[2]
        arcade.draw_text("Display", 520, disp_y, (45, 30, 20),
                         font_size=28, anchor_y="center", bold=True)

        is_full = bool(getattr(self.window, "fullscreen", False))
        w1_left, w1_bottom, w1_right, w1_top = self.win_btn_rect
        w2_left, w2_bottom, w2_right, w2_top = self.full_btn_rect

        # Windowed Button
        w1_bg = (247, 214, 138) if not is_full else (228, 218, 202)
        w1_border = (140, 98, 55) if not is_full else (175, 160, 140)
        arcade.draw_lrbt_rectangle_filled(w1_left, w1_right, w1_bottom, w1_top, w1_bg)
        arcade.draw_lrbt_rectangle_outline(w1_left, w1_right, w1_bottom, w1_top, w1_border, 3 if not is_full else 1)
        arcade.draw_text("Windowed (720p)", (w1_left + w1_right) / 2, disp_y,
                         (45, 32, 22) if not is_full else (120, 105, 90),
                         font_size=20, anchor_x="center", anchor_y="center", bold=True)

        # Fullscreen Button
        w2_bg = (247, 214, 138) if is_full else (228, 218, 202)
        w2_border = (140, 98, 55) if is_full else (175, 160, 140)
        arcade.draw_lrbt_rectangle_filled(w2_left, w2_right, w2_bottom, w2_top, w2_bg)
        arcade.draw_lrbt_rectangle_outline(w2_left, w2_right, w2_bottom, w2_top, w2_border, 3 if is_full else 1)
        arcade.draw_text("Fullscreen (F11)", (w2_left + w2_right) / 2, disp_y,
                         (45, 32, 22) if is_full else (120, 105, 90),
                         font_size=20, anchor_x="center", anchor_y="center", bold=True)

        # 5. Stylized Amber Back Button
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
