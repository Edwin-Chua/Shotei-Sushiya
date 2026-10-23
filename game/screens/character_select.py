"""
game/screens/character_select.py - Protagonist selection screen.

A rich, two-card character showcase view in the traditional Japanese aesthetic:
  - Dimmed island backdrop with animated ocean surf (FrontScene base).
  - Hanging wooden title sign: "Who is embarking?"
  - Two tactile washi parchment & woodcraft cards displaying Iketei (Male Angler)
    and Female Protagonist (Shōtei).
  - Character sprites standing on pedestal bases with contact drop shadows and
    subtle breathing animations.
  - Interactive mouse hover and keyboard controls (A/D, arrows, Enter, Space, Esc)
    with audio feedback.
"""

import math
import arcade

from game.app.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FISHERMEN,
    WOOD,
    WOOD_DARK_PROTOTYPE as WOOD_DARK,
)
from game.app.session import GameState
from game.shared.art import make_sprite
from game.shared.player.art import get_character_art
from game.shared.audio import get_click_sound
from game.screens.background import draw_menu_backdrop
from game.shared.widgets.menu import draw_readable_text, draw_footer
from game.screens.base import FrontScene


class CharacterSelectScene(FrontScene):
    """Two tactile character showcase cards on an animated island backdrop."""

    TITLE = "Who is embarking?"
    FOOTER = "A/D or Mouse to choose  -  ENTER or Click to embark  -  ESCAPE to Title"

    CARD_WIDTH = 460
    CARD_HEIGHT = 560
    CARD_Y = 500
    PORTRAIT_SCALE = 2.4

    DETAILS = {
        "male": {
            "title": "Iketei",
            "role": "Male",
            "desc": "Seasoned archipelago angler, steady on rocky shores and master of the open tides.",
        },
        "female": {
            "title": "Shōtei",
            "role": "Female",
            "desc": "Determined chef seeking archipelago delicacies.",
        },
    }

    def __init__(self, state: GameState = None):
        super().__init__(state)
        self.who = list(FISHERMEN)
        # Default to previous choice if present, otherwise female (Shōtei)
        if self.state.character in self.who:
            self.picked = self.who.index(self.state.character)
        else:
            self.picked = self.who.index("female") if "female" in self.who else 0

        # Load character sprites into a performant SpriteList
        self.portraits = arcade.SpriteList()
        self.portrait_sprites = []
        for index, which in enumerate(self.who):
            art = get_character_art(which)
            idle = art.stance("idle")
            pose = idle.get("south") or next(iter(idle.values()))
            texture = pose.texture(0)

            left, bottom, right, top = self._card(index)
            cx = (left + right) / 2
            sprite_y = bottom + 250

            sprite = make_sprite(texture, cx, sprite_y, scale=self.PORTRAIT_SCALE)
            self.portraits.append(sprite)
            self.portrait_sprites.append(sprite)

    def _card(self, index):
        """Bounding box (left, bottom, right, top) of a character card."""
        gap = 120
        total = len(self.who) * self.CARD_WIDTH + (len(self.who) - 1) * gap
        left = (SCREEN_WIDTH - total) / 2 + index * (self.CARD_WIDTH + gap)
        return (left, self.CARD_Y - self.CARD_HEIGHT / 2,
                left + self.CARD_WIDTH, self.CARD_Y + self.CARD_HEIGHT / 2)

    def _card_at(self, x, y):
        """Returns the card index at canvas coordinates (x, y), or None."""
        for index in range(len(self.who)):
            left, bottom, right, top = self._card(index)
            if left <= x <= right and bottom <= y <= top + 15:
                return index
        return None

    def draw_card(self, index, which):
        left, bottom, right, top = self._card(index)
        chosen = (index == self.picked)
        elevate = 10 if chosen else 0

        c_left = left
        c_right = right
        c_bottom = bottom + elevate
        c_top = top + elevate
        cx = (c_left + c_right) / 2

        # 1. Soft Card Drop Shadow
        arcade.draw_lrbt_rectangle_filled(
            c_left + 8, c_right + 8, c_bottom - 12, c_top - 12,
            (10, 16, 24, 160)
        )

        # 2. Outer Wood Frame (Warm glowing gold if chosen; rich wood if unselected)
        frame_color = (247, 214, 138) if chosen else WOOD
        outer_border = (255, 235, 170) if chosen else WOOD_DARK
        border_thickness = 5 if chosen else 3

        arcade.draw_lrbt_rectangle_filled(c_left - 6, c_right + 6, c_bottom - 6, c_top + 6, frame_color)
        arcade.draw_lrbt_rectangle_outline(c_left - 6, c_right + 6, c_bottom - 6, c_top + 6, outer_border, border_thickness)

        # 3. Inner Card Parchment (Luminous washi if chosen; antique parchment if unselected)
        bg_color = (255, 252, 244) if chosen else (222, 212, 194)
        arcade.draw_lrbt_rectangle_filled(c_left, c_right, c_bottom, c_top, bg_color)

        # Fine inner border
        arcade.draw_lrbt_rectangle_outline(c_left + 8, c_right - 8, c_bottom + 8, c_top - 8, (180, 150, 120, 140), 1)

        # 4. Character Title & Subtitle
        info = self.DETAILS.get(which, {"title": FISHERMEN[which][0], "role": "", "desc": ""})
        title_y = c_top - 46
        arcade.draw_text(info["title"], cx, title_y, (45, 32, 22), font_size=28, anchor_x="center", bold=True)
        arcade.draw_text(info["role"], cx, title_y - 28, (120, 95, 75), font_size=16, anchor_x="center", bold=True)

        # Decorative divider rule with center gem
        div_y = title_y - 42
        arcade.draw_line(cx - 160, div_y, cx + 160, div_y, (190, 165, 135), 2)
        arcade.draw_circle_filled(cx, div_y, 4, (160, 125, 90))

        # 5. Pedestal Base & Contact Shadow
        pedestal_y = c_bottom + 140
        pedestal_w = 260
        pedestal_h = 42
        arcade.draw_ellipse_filled(cx, pedestal_y, pedestal_w, pedestal_h, (190, 175, 150, 180))
        arcade.draw_ellipse_outline(cx, pedestal_y, pedestal_w, pedestal_h, (140, 120, 100, 200), 2)

        # Soft shadow under feet
        arcade.draw_ellipse_filled(cx, pedestal_y + 4, 110, 20, (30, 45, 55, 110))

        # 6. Bottom Action Badge / Button
        btn_y = c_bottom + 46
        btn_w = 320
        btn_h = 44
        if chosen:
            # Glowing gold button
            arcade.draw_lrbt_rectangle_filled(cx - btn_w / 2, cx + btn_w / 2, btn_y - btn_h / 2, btn_y + btn_h / 2, (247, 214, 138))
            arcade.draw_lrbt_rectangle_outline(cx - btn_w / 2, cx + btn_w / 2, btn_y - btn_h / 2, btn_y + btn_h / 2, (166, 124, 82), 3)
            arcade.draw_text(f"★  EMBARK AS {info['title'].upper()}  ★", cx, btn_y - 7, (42, 30, 20), font_size=15, anchor_x="center", bold=True)
        else:
            # Subtle wood button
            arcade.draw_lrbt_rectangle_filled(cx - btn_w / 2, cx + btn_w / 2, btn_y - btn_h / 2, btn_y + btn_h / 2, (205, 192, 172))
            arcade.draw_lrbt_rectangle_outline(cx - btn_w / 2, cx + btn_w / 2, btn_y - btn_h / 2, btn_y + btn_h / 2, (150, 130, 110), 2)
            arcade.draw_text("CLICK TO SELECT", cx, btn_y - 6, (90, 75, 60), font_size=14, anchor_x="center", bold=True)

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)

        # Single hanging wooden title sign at top (moved downwards & +20% larger: 29 -> 35, 580x82)
        sign_center_y = SCREEN_HEIGHT - 95
        sign_w, sign_h = 580, 82
        arcade.draw_lrbt_rectangle_filled(
            SCREEN_WIDTH / 2 - sign_w / 2, SCREEN_WIDTH / 2 + sign_w / 2,
            sign_center_y - sign_h / 2, sign_center_y + sign_h / 2, WOOD
        )
        arcade.draw_lrbt_rectangle_outline(
            SCREEN_WIDTH / 2 - sign_w / 2, SCREEN_WIDTH / 2 + sign_w / 2,
            sign_center_y - sign_h / 2, sign_center_y + sign_h / 2, WOOD_DARK, 4
        )
        arcade.draw_text(
            self.TITLE, SCREEN_WIDTH / 2, sign_center_y - 14,
            (255, 250, 230), font_size=35, anchor_x="center", bold=True
        )

        # Header subtitle (moved downwards, +20% larger: 24 -> 29, with generous breathing room below sign)
        subtitle_y = sign_center_y - 86
        draw_readable_text(
            "Choose your island adventurer to begin the journey",
            SCREEN_WIDTH / 2, subtitle_y,
            (255, 245, 220), font_size=29, anchor_x="center"
        )

        # Draw cards background & update sprite positions with breathing animation
        for index, which in enumerate(self.who):
            self.draw_card(index, which)

            sprite = self.portrait_sprites[index]
            left, bottom, right, top = self._card(index)
            elevate = 10 if index == self.picked else 0
            bob = math.sin(self.elapsed * 4.0) * 3.5 if index == self.picked else 0.0
            sprite.center_x = (left + right) / 2
            sprite.center_y = bottom + elevate + 250 + bob

    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            self.draw_behind()
            self.portraits.draw()
            draw_footer(self.FOOTER)

    def embark(self):
        """Confirm character choice and launch the game scene."""
        self.state.character = self.who[self.picked]
        get_click_sound().play()
        # Imported here rather than at the top, like the title's own import of
        # this screen: scene imports pull in the backdrop, voices and audio.
        from game.locations.restaurant.scene import Scene1RestaurantScene
        self.window.show_view(Scene1RestaurantScene(self.state))

    def on_mouse_motion(self, x, y, dx, dy):
        card = self._card_at(x, y)
        if card is not None and card != self.picked:
            self.picked = card
            get_click_sound().play()

    def on_mouse_press(self, x, y, button, modifiers):
        card = self._card_at(x, y)
        if card is not None:
            self.picked = card
            self.embark()

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.A, arcade.key.LEFT, arcade.key.W, arcade.key.UP):
            self.picked = (self.picked - 1) % len(self.who)
            get_click_sound().play()
        elif key in (arcade.key.D, arcade.key.RIGHT, arcade.key.S, arcade.key.DOWN):
            self.picked = (self.picked + 1) % len(self.who)
            get_click_sound().play()
        elif key in (arcade.key.ENTER, arcade.key.RETURN, arcade.key.SPACE):
            self.embark()
        elif key == arcade.key.ESCAPE:
            from game.screens.title import TitleScene
            self.window.show_view(TitleScene(self.state))
