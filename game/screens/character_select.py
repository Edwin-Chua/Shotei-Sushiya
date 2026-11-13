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
)
from game.app.session import GameState
from game.shared.art import make_sprite
from game.shared.player.art import get_character_art
from game.shared.audio import get_click_sound
from game.screens.background import draw_menu_backdrop
from game.shared.text import draw_outlined, label
from game.shared.widgets import panel
from game.shared.widgets.hints import draw_key_hints
from game.shared.widgets.sparkle import draw_sparkle
from game.screens.base import FrontScene
from game.screens.card_art import HALO_MARGIN, UPRIGHT, card_texture, halo_texture


class CharacterSelectScene(FrontScene):
    """Two tactile character showcase cards on an animated island backdrop."""

    TITLE = "Who is embarking?"
    FOOTER = "A/D choose - ENTER embark - ESCAPE back to title"
    SUBTITLE = "Choose your island adventurer to begin the journey"

    CARD_WIDTH = UPRIGHT[0]
    CARD_HEIGHT = UPRIGHT[1]
    CARD_Y = 490
    PORTRAIT_SCALE = 2.4
    PORTRAIT_Y = 285            # sprite centre above the card's bottom
    ACCENTS = {"male": (64, 132, 156), "female": (204, 104, 92)}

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
            sprite_y = bottom + self.PORTRAIT_Y

            sprite = make_sprite(texture, cx, sprite_y, scale=self.PORTRAIT_SCALE)
            self.portraits.append(sprite)
            self.portrait_sprites.append(sprite)
            card_texture(self._accent(which), geom=UPRIGHT)
            card_texture(self._accent(which), True, UPRIGHT)
        self._texts = {}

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

    def _accent(self, which):
        return self.ACCENTS.get(which, (150, 120, 90))

    def _text(self, key, text, size, colour, **kwargs):
        item = self._texts.get(key)
        if item is None:
            item = label(text, 0, 0, colour, size, **kwargs)
            self._texts[key] = item
        return item

    def draw_card(self, index, which):
        left, bottom, right, top = self._card(index)
        chosen = index == self.picked
        lift = 12 if chosen else 0
        bottom, top = bottom + lift, top + lift
        cx = (left + right) / 2
        accent = self._accent(which)
        pulse = (math.sin(self.elapsed * 4.0) + 1) / 2
        m = HALO_MARGIN

        # Soft shadow, golden glow when chosen, then the painted card.
        arcade.draw_texture_rect(halo_texture((20, 14, 10), 0, 10, UPRIGHT),
                                 arcade.LRBT(left - m + 10, right + m + 10,
                                             bottom - m - 14, top + m - 14), alpha=160)
        if chosen:
            arcade.draw_texture_rect(halo_texture((255, 210, 110), 10, 14, UPRIGHT),
                                     arcade.LRBT(left - m, right + m, bottom - m, top + m),
                                     alpha=round(150 + 105 * pulse))
        tint = arcade.types.Color(255, 255, 255, 255) if chosen else \
            arcade.types.Color(200, 196, 192, 255)
        arcade.draw_texture_rect(card_texture(accent, chosen, UPRIGHT),
                                 arcade.LRBT(left, right, bottom, top), color=tint)

        info = self.DETAILS.get(which, {"title": FISHERMEN[which][0], "role": "", "desc": ""})
        ink = panel.INK if chosen else (92, 74, 62)

        # Name and a coloured role pill.
        name = self._text(("name", index), info["title"], 40, panel.INK,
                          anchor_x="center", anchor_y="center")
        name.color = ink
        name.position = (cx, top - 66)
        name.draw()
        role = self._text(("role", index), info["role"], 18, panel.PAPER,
                          anchor_x="center", anchor_y="center")
        pill_w = role.content_width + 40
        pill_colour = accent if chosen else tuple(int(c * 0.8) for c in accent)
        panel.draw_pill(cx - pill_w / 2, top - 129, cx + pill_w / 2, top - 97, pill_colour,
                        tuple(int(c * 0.6) for c in accent), 2)
        role.position = (cx, top - 112)
        role.draw()

        # Ground shadow under the character's feet.
        feet_y = bottom + self.PORTRAIT_Y - 100
        arcade.draw_ellipse_filled(cx, feet_y, 230, 44, (255, 246, 226, 90))
        arcade.draw_ellipse_filled(cx, feet_y + 2, 130, 22, (30, 18, 12, 90))

        # Action button.
        label_text = f"Embark as {info['title']}" if chosen else "Choose"
        half = 185 if chosen else 140
        panel.draw_button(cx - half, bottom + 34, cx + half, bottom + 88, label_text, chosen,
                          size=24)

        if chosen:
            for k, (dx, dy) in enumerate(((-150, 150), (140, 90), (-120, 10))):
                twinkle = (math.sin(self.elapsed * 3 + k * 2.1) + 1) / 2
                draw_sparkle(cx + dx, bottom + self.PORTRAIT_Y + dy, 8 + 12 * twinkle,
                             (255, 238, 170))

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed)
        panel.draw_ribbon(SCREEN_WIDTH / 2, SCREEN_HEIGHT - 92, self.TITLE, size=40)
        draw_outlined(self.SUBTITLE, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 182,
                      (255, 246, 226), 28, thickness=3)

        for index, which in enumerate(self.who):
            self.draw_card(index, which)
            sprite = self.portrait_sprites[index]
            left, bottom, right, top = self._card(index)
            lift = 12 if index == self.picked else 0
            bob = math.sin(self.elapsed * 4.0) * 3.5 if index == self.picked else 0.0
            sprite.center_x = (left + right) / 2
            sprite.center_y = bottom + lift + self.PORTRAIT_Y + bob
            sprite.color = (255, 255, 255) if index == self.picked else (200, 196, 192)

    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            self.draw_behind()
            self.portraits.draw(pixelated=True)
            draw_key_hints(self.FOOTER)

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
