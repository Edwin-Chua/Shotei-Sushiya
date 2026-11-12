"""Reusable pause presentation; navigation is supplied by the application."""

import arcade
from game.app.constants import SCREEN_WIDTH, SCREEN_HEIGHT
from game.shared.widgets.menu import Menu, draw_wood_sign, draw_footer


class PauseOverlay:
    """Overwatch-style in-game pause overlay menu.

    Draws a darkened overlay; the owning scene freezes gameplay updates.
    Displays four options:
      1. Resume (unpauses immediately, also triggered by ESC)
      2. Settings (audio sliders, returns directly back to current scene)
      3. Guide (controls tutorial, returns directly back to current scene)
      4. Quit to Title (returns to main start menu)

    GameplayScene creates this overlay and supplies navigation callbacks.
    Locations route events after their active dialogue/editor handlers:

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

    def __init__(self, scene: arcade.View, *, on_settings, on_guide, on_quit):
        self.scene = scene
        self.on_settings = on_settings
        self.on_guide = on_guide
        self.on_quit = on_quit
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
        if chosen == self.RESUME:
            self.active = False
        elif chosen == self.SETTINGS:
            self.on_settings()
        elif chosen == self.GUIDE:
            self.on_guide()
        elif chosen == self.QUIT:
            self.active = False
            self.on_quit()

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
