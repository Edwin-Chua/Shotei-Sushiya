"""
A column of clickable/keyboard-driven buttons and shared screen-dressing helpers.

Consolidates:
  - Menu: Interactive button column (hover, click, arrow navigation, sound)
  - Screen dressing: Dimmed island backdrop, readable drop-shadow text,
    scene header signs, and footer helper strip.
"""

import arcade

from core.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    SKY_TOP,
    SKY_BOTTOM,
    GRASS_LIGHT,
    GRASS_DARK,
    WOOD,
    WOOD_DARK_PROTOTYPE as WOOD_DARK,
)
from core.art import build_texture, make_sprite, get_island_backdrop
from core.audio import get_click_sound
from ui.dialogue_box import DialogueBox


# =========================================================================
# 1. SCREEN DRESSING HELPERS
# =========================================================================

def draw_gradient_sky(bands=8, top_y=SCREEN_HEIGHT, bottom_y=380):
    """Vertical gradient sky fallback when backdrop is missing."""
    band_height = (top_y - bottom_y) / bands
    for i in range(bands):
        t = i / (bands - 1)
        color = tuple(int(SKY_TOP[c] + (SKY_BOTTOM[c] - SKY_TOP[c]) * t) for c in range(3))
        y0 = bottom_y + i * band_height
        y1 = y0 + band_height + 1
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, y0, y1, color)


_GROUND = {}


def draw_dithered_ground(top_y=380, color_a=GRASS_LIGHT, color_b=GRASS_DARK, block=20):
    """Checkerboard grass/dirt dithered ground fallback."""
    key = (top_y, color_a, color_b, block)
    if key not in _GROUND:
        cols = SCREEN_WIDTH // block + 1
        rows = int(top_y) // block + 1
        grid = ["".join("B" if (row + col) % 2 == 0 else "A" for col in range(cols))
                for row in reversed(range(rows))]
        texture = build_texture(f"ground_{int(top_y)}_{block}", grid,
                                {"A": color_a + (255,), "B": color_b + (255,)},
                                scale=block)
        sprites = arcade.SpriteList()
        sprites.append(make_sprite(texture, texture.width / 2, texture.height / 2))
        _GROUND[key] = sprites
    _GROUND[key].draw()


def draw_sun(x=820, y=520, radius=44):
    arcade.draw_circle_filled(x, y, radius, (255, 214, 120))
    arcade.draw_circle_filled(x, y, radius * 0.7, (255, 232, 170))


def draw_cloud(x, y):
    arcade.draw_circle_filled(x, y, 18, (255, 255, 255, 230))
    arcade.draw_circle_filled(x + 20, y + 6, 14, (255, 255, 255, 230))
    arcade.draw_circle_filled(x - 20, y + 4, 12, (255, 255, 255, 230))


def draw_wood_sign(x, y, w=180, h=50):
    arcade.draw_lrbt_rectangle_filled(x - w / 2, x + w / 2, y - h / 2, y + h / 2, WOOD)
    arcade.draw_lrbt_rectangle_outline(x - w / 2, x + w / 2, y - h / 2, y + h / 2, WOOD_DARK, 4)


def draw_scene_title(title):
    """Hanging wooden sign header at the top of sub-screens."""
    draw_wood_sign(SCREEN_WIDTH / 2, SCREEN_HEIGHT - 40, w=420, h=60)
    arcade.draw_text(title, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 55,
                      (255, 250, 230), font_size=24, anchor_x="center", bold=True)


def draw_readable_text(text, x, y, color, font_size=14, anchor_x="left"):
    """Text with an offset dark drop shadow for high-contrast over artwork."""
    arcade.draw_text(text, x + 3, y - 3, (18, 26, 32, 210), font_size=font_size,
                      anchor_x=anchor_x, bold=True)
    arcade.draw_text(text, x, y, color, font_size=font_size,
                      anchor_x=anchor_x, bold=True)


def draw_footer(text):
    """Bottom navigation helper bar."""
    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, 36, (30, 24, 20, 210))
    arcade.draw_text(text, 24, 10, (255, 250, 230), font_size=15, bold=True)


def draw_menu_backdrop(elapsed=0.0, dim=140):
    """Dimmed island painting backdrop for front-of-game screens."""
    island = get_island_backdrop()
    if island:
        island.draw(elapsed)
    else:
        draw_gradient_sky()
        draw_sun()
        draw_cloud(220, 540)
        draw_dithered_ground()
    arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                      (10, 18, 26, dim))


# =========================================================================
# 2. INTERACTIVE MENU BUTTON COLUMN
# =========================================================================

class Menu:
    """A column of buttons in wood and paper, worked with mouse or keyboard.

    Used by:
      - Main Menu (Start Game, Settings, Guide)
      - Settings / Guide (Back button)
      - In-game Pause Menus (Resume, Settings, Quit) across all scenes
    """

    HEIGHT = 65
    GAP = 18
    PAPER = DialogueBox.PAPER
    SHADE = DialogueBox.SHADE
    INK = DialogueBox.INK
    PICKED = DialogueBox.PICKED

    UP_KEYS = (arcade.key.UP, arcade.key.W)
    DOWN_KEYS = (arcade.key.DOWN, arcade.key.S)
    TAKE_KEYS = (arcade.key.ENTER, arcade.key.RETURN)

    def __init__(self, labels, centre_x=SCREEN_WIDTH / 2, top=None, width=460):
        self.labels = list(labels)
        self.centre_x = centre_x
        self.width = width
        self.top = SCREEN_HEIGHT / 2 if top is None else top
        self.picked = 0

    @property
    def bottom(self):
        return self.top - len(self.labels) * (self.HEIGHT + self.GAP) + self.GAP

    def _row(self, index):
        top = self.top - index * (self.HEIGHT + self.GAP)
        return (self.centre_x - self.width / 2, top - self.HEIGHT,
                self.centre_x + self.width / 2, top)

    def _row_at(self, x, y):
        for index in range(len(self.labels)):
            left, bottom, right, top = self._row(index)
            if left <= x <= right and bottom <= y <= top:
                return index
        return None

    def draw(self):
        for index, label in enumerate(self.labels):
            left, bottom, right, top = self._row(index)
            picked = index == self.picked
            arcade.draw_lrbt_rectangle_filled(left - 6, right + 6, bottom - 6, top + 6,
                                              WOOD)
            arcade.draw_lrbt_rectangle_outline(left - 6, right + 6, bottom - 6, top + 6,
                                               WOOD_DARK, 3)
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top,
                                              self.PICKED if picked else self.PAPER)
            if not picked:
                arcade.draw_lrbt_rectangle_filled(left, right, top - 4, top, self.SHADE)
            middle = (bottom + top) / 2
            if picked:
                arcade.draw_triangle_filled(left + 20, middle + 9, left + 20, middle - 9,
                                            left + 34, middle, self.INK)
            arcade.draw_text(label, self.centre_x, middle, self.INK, font_size=23,
                              anchor_x="center", anchor_y="center", bold=True)

    def on_mouse_motion(self, x, y):
        row = self._row_at(x, y)
        if row is not None:
            self.picked = row

    def on_mouse_press(self, x, y):
        """The label clicked, or None if the click missed every button."""
        row = self._row_at(x, y)
        if row is None:
            return None
        self.picked = row
        get_click_sound().play()
        return self.labels[row]

    def on_key_press(self, key):
        """The label taken, or None if the key only moved the highlight."""
        if key in self.UP_KEYS:
            self.picked = (self.picked - 1) % len(self.labels)
        elif key in self.DOWN_KEYS:
            self.picked = (self.picked + 1) % len(self.labels)
        elif key in self.TAKE_KEYS:
            get_click_sound().play()
            return self.labels[self.picked]
        return None


# =========================================================================
# 3. REUSABLE IN-GAME PAUSE OVERLAY (OVERWATCH STYLE)
# =========================================================================

class PauseOverlay:
    """Overwatch-style in-game pause overlay menu.

    Freezes gameplay beneath a darkened blur/tint, displaying 4 core options:
      1. Resume (unpauses immediately, also triggered by ESC)
      2. Settings (audio sliders, returns directly back to current scene)
      3. Guide (controls tutorial, returns directly back to current scene)
      4. Quit to Title (returns to main start menu)

    Usage in any gameplay scene:
      self.pause = PauseOverlay(self)

      def on_update(self, dt):
          if self.pause.active: return
          ...
      def on_key_press(self, key, modifiers):
          if self.pause.on_key_press(key, modifiers): return
          ...
      def on_mouse_motion(self, x, y, dx, dy):
          if self.pause.on_mouse_motion(x, y, dx, dy): return
      def on_mouse_press(self, x, y, button, modifiers):
          if self.pause.on_mouse_press(x, y, button, modifiers): return
      def on_draw(self):
          ...
          self.pause.draw()
    """

    RESUME, SETTINGS, GUIDE, QUIT = "Resume", "Settings", "Guide", "Quit to Title"

    def __init__(self, scene: arcade.View):
        self.scene = scene
        self.active = False
        # Centered vertical column of 4 buttons
        self.menu = Menu(
            labels=(self.RESUME, self.SETTINGS, self.GUIDE, self.QUIT),
            top=640,
            width=440,
        )

    def toggle(self):
        """Toggle pause state."""
        self.active = not self.active

    def on_key_press(self, key, modifiers):
        """Returns True if the key was consumed by the pause overlay."""
        if key == arcade.key.ESCAPE:
            self.toggle()
            return True

        if self.active:
            chosen = self.menu.on_key_press(key)
            if chosen:
                self._handle_choice(chosen)
            return True
        return False

    def on_mouse_motion(self, x, y, dx, dy):
        """Returns True if mouse event was consumed by pause overlay."""
        if self.active:
            self.menu.on_mouse_motion(x, y)
            return True
        return False

    def on_mouse_press(self, x, y, button, modifiers):
        """Returns True if click was consumed by pause overlay."""
        if self.active:
            chosen = self.menu.on_mouse_press(x, y)
            if chosen:
                self._handle_choice(chosen)
            return True
        return False

    def _handle_choice(self, chosen):
        from scenes.main_menu import TitleScene, SettingsScene, GuideScene

        if chosen == self.RESUME:
            self.active = False
        elif chosen == self.SETTINGS:
            # Open Settings with return_view pointing back to current scene
            self.scene.window.show_view(
                SettingsScene(self.scene.state, return_view=self.scene)
            )
        elif chosen == self.GUIDE:
            # Open Guide with return_view pointing back to current scene
            self.scene.window.show_view(
                GuideScene(self.scene.state, return_view=self.scene)
            )
        elif chosen == self.QUIT:
            self.active = False
            self.scene.window.show_view(TitleScene(self.scene.state))

    def draw(self):
        """Draws darkening overlay, PAUSED sign, buttons, and footer."""
        if not self.active:
            return

        # 1. Semi-transparent dark overlay covering entire 1920x1080 canvas
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (10, 18, 26, 185)
        )

        # 2. Wooden sign header "PAUSED"
        draw_wood_sign(SCREEN_WIDTH / 2, 735, w=320, h=56)
        arcade.draw_text(
            "PAUSED",
            SCREEN_WIDTH / 2,
            722,
            (255, 250, 230),
            font_size=24,
            anchor_x="center",
            bold=True,
        )

        # 3. The 4 menu buttons
        self.menu.draw()

        # 4. Footer guidance
        draw_footer("W/S or mouse to choose - ENTER to select - ESCAPE to resume")
