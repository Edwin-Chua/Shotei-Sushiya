"""Parchment game introduction and an angled, animated developer showcase.

Each developer's <slug>-poses.png atlas has two equal cells: idle on the
left, an expressive hover pose on the right.
"""

import math

import arcade

from game.shared.audio import get_click_sound
from game.app.constants import (TEAM_CHARACTERS_DIR, ABOUT_RESTAURANT_BG, CREAM, BRASS,
                                INK_WARM as INK)
from game.screens.base import FrontScene
from game.screens.title import TitleScene
from game.screens.background import draw_menu_backdrop
from game.screens.card_art import (HALO_MARGIN, SLANT_BOTTOM, SLANT_TOP, card_texture,
                                   halo_texture)
from game.shared.text import draw_outlined, game_font
from game.shared.widgets import panel
from game.shared.widgets.sparkle import draw_sparkle


# (slug, name, accent colour, idle crop, hover crop). The crop fractions are
# not used by this screen; they are kept because other scenes' plans import
# TEAM as it is.
TEAM = (
    ("edwin", "Edwin", (176, 111, 59), (0.035, 0.21), (0.36, 0.515)),
    ("joanne", "Joanne", (160, 79, 75), (0.055, 0.21), (0.435, 0.585)),
    ("hongyi", "Hongyi", (80, 123, 104), (0.055, 0.215), (0.435, 0.555)),
    ("jack", "Jack", (79, 112, 143), (0.04, 0.215), (0.385, 0.57)),
)
KICKER = (176, 72, 52)        # small coral-brown capitals
SOFT_INK = (118, 79, 44)


def inside(rect, x, y):
    left, bottom, right, top = rect
    return left <= x <= right and bottom <= y <= top


class AboutScene(FrontScene):
    FOOTER = "MOUSE explore - A/D select a developer - TAB switch page - ESCAPE back"
    TABS = ((637, 865, 945, 921), (975, 865, 1283, 921))
    BACK = (120, 60, 335, 116)
    FRAME = (85, 139, 1835, 953)

    def __init__(self, state):
        super().__init__(state)
        self.page = 1  # Open directly on the new developer showcase.
        self.selected = None
        self.last_selected = 0
        self.amounts = [0.0] * len(TEAM)
        self.tab_slide = float(self.page)
        self.hover_control = None
        self.texts = {}
        self.restaurant = arcade.load_texture(ABOUT_RESTAURANT_BG)
        for _, _, accent, _, _ in TEAM:
            card_texture(accent)
            card_texture(accent, active=True)
        self.portraits = []
        self.foot_offsets = []
        for slug, *_ in TEAM:
            atlas = arcade.load_texture(TEAM_CHARACTERS_DIR / f"{slug}-poses.png")
            cell_width = atlas.width // 2
            pair = arcade.SpriteList()
            offsets = []
            for pose_index in (0, 1):
                texture = atlas.crop(pose_index * cell_width, 0, cell_width, atlas.height)
                # Trim to the figure, ignoring nearly invisible generation halos.
                solid = texture.image.getchannel('A').point([0] * 128 + [255] * 128)
                bounds = solid.getbbox()
                if bounds:
                    x0, y0, x1, y1 = bounds
                    texture = texture.crop(x0, y0, x1 - x0, y1 - y0)
                # Align by the feet rather than a gesture's changing silhouette.
                feet = texture.image.getchannel('A').point([0] * 128 + [255] * 128).crop(
                    (0, int(texture.height * 0.9), texture.width, texture.height)).getbbox()
                foot_x = (feet[0] + feet[2]) / 2 if feet else texture.width / 2
                offsets.append(texture.width / 2 - foot_x)
                pair.append(arcade.Sprite(texture))
            self.portraits.append(pair)
            self.foot_offsets.append(offsets)

    def text(self, label, x, y, size=20, color=INK, anchor="left", width=None, bold=True,
             anchor_y="baseline"):
        # Cache Text objects: no repeated glyph layout during hover animation.
        key = (label, size, color, anchor, width, bold, anchor_y)
        if key not in self.texts:
            self.texts[key] = arcade.Text(label, x, y, color, size,
                                          anchor_x=anchor, anchor_y=anchor_y, width=width,
                                          multiline=width is not None, bold=bold,
                                          font_name=game_font())
        text = self.texts[key]
        text.x, text.y = x, y
        # Pixel-art texture draws use nearest sampling on the shared atlas.
        # Restore linear sampling for legible small font glyphs.
        self.window.ctx.default_atlas.texture.filter = (arcade.gl.LINEAR, arcade.gl.LINEAR)
        text.draw()

    @staticmethod
    def card_rect(index):
        left = 192 + index * 378
        return left, 296, left + 335, 784

    def select(self, index, sound=True):
        if index != self.selected and index is not None:
            self.last_selected = index
            if sound:
                get_click_sound().play()
        self.selected = index

    def card_at(self, x, y):
        """Stable slanted hit areas, plus room above each card for the head."""
        for index in range(len(TEAM)):
            left, bottom, right, top = self.card_rect(index)
            if bottom <= y <= top:
                shift = 48 - 73 * (y - bottom) / (top - bottom)
                if left + shift <= x <= right + shift:
                    return index
            elif top < y <= 842 and left + 70 <= x <= right - 50:
                return index
        return None

    def on_update(self, dt):
        super().on_update(dt)
        blend = 1 - math.exp(-14 * max(0, dt))
        for index in range(len(TEAM)):
            target = float(self.page == 1 and index == self.selected)
            self.amounts[index] += (target - self.amounts[index]) * blend
        self.tab_slide += (self.page - self.tab_slide) * blend

    # -- chrome ---------------------------------------------------------------
    def _draw_tabs(self):
        """The two pages as a pill switch; a honey knob slides to the open one."""
        left, bottom = self.TABS[0][0], self.TABS[0][1]
        right, top = self.TABS[1][2], self.TABS[1][3]
        panel.draw_pill(left - 6, bottom - 6, right + 6, top + 6, (236, 222, 196),
                        panel.TIMBER, 4)
        tab = self.TABS[0]
        width = tab[2] - tab[0]
        knob_left = tab[0] + (self.TABS[1][0] - tab[0]) * self.tab_slide
        panel.draw_pill(knob_left, bottom, knob_left + width, top, panel.HONEY,
                        panel.TIMBER_LIGHT, 2)
        for index, label in enumerate(("The Game", "Meet the Team")):
            rect = self.TABS[index]
            active = index == self.page
            colour = INK if active or self.hover_control == index else (150, 128, 104)
            self.text(label, (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2 + 1, 23,
                      colour, "center", anchor_y="center")

    def _draw_back(self):
        left, bottom, right, top = self.BACK
        panel.draw_button(left, bottom, right, top, "Back", self.hover_control == "back",
                          size=24)

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed, dim=100)
        panel.draw_panel(*self.FRAME, radius=34, rim_width=5)
        heading = "Meet the Creators" if self.page else "Our Island Story"
        panel.draw_ribbon(960, self.FRAME[3] + 6, heading, size=32)
        self.text("SHŌTEI SUSHIYA", 150, 885, 17, KICKER)
        self.text("A TEAM OF FOUR", 1765, 885, 17, KICKER, "right")
        self._draw_tabs()
        if self.page == 1:
            self.draw_team()
        else:
            self.draw_game()
        self._draw_back()

    # -- meet the team --------------------------------------------------------
    @staticmethod
    def _edge(left, right, bottom, top, y):
        """Left and right x of a slanted card at height y."""
        shift = 48 - 73 * (y - bottom) / (top - bottom)
        return left + shift, right + shift

    def _draw_card(self, index, left, bottom, right, top, accent, amount, tint):
        """The pre-painted card (card_art.py), crossfading to its golden
        hovered version, over a soft shadow and a pulsing glow."""
        pulse = (math.sin(self.elapsed * 4.0) + 1) / 2
        m = HALO_MARGIN
        arcade.draw_texture_rect(halo_texture((30, 18, 12), 0, 9),
                                 arcade.LRBT(left - SLANT_TOP - m + 10, right + SLANT_BOTTOM + m + 10,
                                             bottom - m - 12, top + m - 12), alpha=150)
        if amount > 0.02:
            arcade.draw_texture_rect(halo_texture((255, 210, 110), 10, 14),
                                     arcade.LRBT(left - SLANT_TOP - m, right + SLANT_BOTTOM + m,
                                                 bottom - m, top + m),
                                     alpha=round((150 + 105 * pulse) * min(1.0, amount)))
        box = arcade.LRBT(left - SLANT_TOP, right + SLANT_BOTTOM, bottom, top)
        tint = arcade.types.Color(*tint[:3], 255)
        arcade.draw_texture_rect(card_texture(accent), box, color=tint)
        if amount > 0.01:
            arcade.draw_texture_rect(card_texture(accent, active=True), box, color=tint,
                                     alpha=round(255 * min(1.0, amount)))

    def draw_team(self):
        # Draw the focused card last so its enlarged frame stays in front.
        order = [i for i in range(4) if i != self.selected]
        if self.selected is not None:
            order.append(self.selected)
        for index in order:
            _, name, accent, _, _ = TEAM[index]
            amount = self.amounts[index]
            left, bottom, right, top = self.card_rect(index)
            left -= 13 * amount
            right += 13 * amount
            bottom -= 8 * amount
            top += 24 * amount
            center = (left + right) / 2
            dimmed = self.selected is not None and self.selected != index
            tint = (205, 200, 196) if dimmed else (255, 255, 255)
            self._draw_card(index, left, bottom, right, top, accent, amount, tint)
            # Number badge in the top corner.
            badge_x, badge_y = self._edge(left, right, bottom, top, top - 46)[0] + 40, top - 46
            arcade.draw_circle_filled(badge_x, badge_y - 2, 21, (40, 26, 18, 90))
            arcade.draw_circle_filled(badge_x, badge_y, 20, tuple(int(c * 0.55) for c in accent))
            arcade.draw_circle_filled(badge_x, badge_y, 17, CREAM)
            self.text(f"0{index + 1}", badge_x, badge_y + 1, 17,
                      tuple(int(c * 0.6) for c in accent), "center", anchor_y="center")
            # Ground shadow under the figure.
            arcade.draw_ellipse_filled(center + 10, bottom + 104, 190 + 30 * amount, 30,
                                       (30, 18, 12, 70))
            pair = self.portraits[index]
            for pose, sprite in enumerate(pair):
                scale = (449 * (1 + 0.11 * amount)) / sprite.texture.height
                sprite.scale = scale
                sprite.center_x = center + 10 + self.foot_offsets[index][pose] * scale
                sprite.bottom = bottom + 61
                sprite.alpha = round(255 * (amount if pose else 1 - amount))
                sprite.color = (*tint, sprite.alpha)
            pair.draw(pixelated=True)
            # Slanted name plate in front of the characters.
            plate = [(left + 43, bottom + 4), (right + 43, bottom + 4),
                     (right + 30, bottom + 100), (left + 30, bottom + 100)]
            plate_colour = tuple(int((c + (d - c) * 0.5) * t / 255)
                                 for c, d, t in zip(accent, (34, 20, 14), tint))
            arcade.draw_polygon_filled([(x + 4, y - 6) for x, y in plate], (30, 18, 12, 90))
            arcade.draw_polygon_filled(plate, plate_colour)
            arcade.draw_line(left + 32, bottom + 98, right + 29, bottom + 98, BRASS, 4)
            arcade.draw_line(left + 33, bottom + 93, right + 30, bottom + 93, (255, 236, 190, 40), 2)
            draw_outlined(name.upper(), center + 37, bottom + 66, CREAM, 32,
                          outline=(40, 22, 14), thickness=3, shadow=False)
            self.text("DEVELOPER", center + 35, bottom + 18, 15, (236, 194, 122), "center")
            if amount > 0.3:
                for k, (dx, dy) in enumerate(((-120, 70), (125, 20), (-95, -60))):
                    twinkle = (math.sin(self.elapsed * 3 + k * 2.1) + 1) / 2
                    draw_sparkle(center + 10 + dx, top - 120 + dy,
                                 (8 + 12 * twinkle) * amount, (255, 238, 170))
        self._draw_divider(250)
        if self.selected is None:
            self.text("The people behind the journey", 960, 206, 26, INK, "center")
            self.text("Hover over a character to say hello", 960, 172, 18, SOFT_INK, "center",
                      bold=False)
        else:
            self.text(f"Meet {TEAM[self.selected][1]}", 960, 206, 26, INK, "center")
            self.text("One of the four creators bringing our island adventure to life.",
                      960, 172, 18, SOFT_INK, "center", bold=False)

    @staticmethod
    def _draw_divider(y):
        arcade.draw_line(190, y, 900, y, (196, 158, 110), 2)
        arcade.draw_line(1020, y, 1730, y, (196, 158, 110), 2)
        arcade.draw_polygon_filled([(960, y + 10), (972, y), (960, y - 10), (948, y)], panel.CORAL)
        for x in (925, 995):
            arcade.draw_circle_filled(x, y, 4, (214, 120, 146))

    # -- the game -------------------------------------------------------------
    def draw_game(self):
        self.text("FROM THE SEA TO THE TABLE", 170, 780, 16, KICKER)
        self.text("A feast worth", 170, 714, 44, INK)
        self.text("the journey.", 170, 656, 44, panel.CORAL)
        self.text("Shōtei's family is coming to visit her island restaurant. Set out across the archipelago, "
                  "gather fresh ingredients, and return home to prepare a meal to remember.",
                  170, 600, 21, INK, width=655, bold=False)
        panel.draw_panel(916, 470, 1756, 820, radius=26)
        arcade.draw_texture_rect(self.restaurant, arcade.LRBT(934, 1738, 488, 802),
                                 pixelated=True)
        stages = (("01", "A letter from home", "Receive a family letter, map, and checklist."),
                  ("02", "Cast your line", "Explore Momoshima and seek the rare Mythical Fish."),
                  ("03", "Gather the harvest", "Visit the farm for rice, vegetables, eggs, and beef."),
                  ("04", "Bring everyone together", "Prepare Nigiri Sushi, Gyudon, and Golden Fried Rice."))
        for index, (number, title, detail) in enumerate(stages):
            x = 150 + (index % 2) * 805
            y = 388 - (index // 2) * 114
            panel.draw_rounded(x, y - 58, x + 780, y + 44, 22, (243, 228, 198))
            panel.draw_rounded(x + 3, y - 55, x + 777, y + 41, 20, (250, 240, 218))
            arcade.draw_circle_filled(x + 46, y - 6, 29, panel.TIMBER)
            arcade.draw_circle_filled(x + 46, y - 6, 25, panel.CORAL)
            self.text(number, x + 46, y - 5, 18, CREAM, "center", anchor_y="center")
            self.text(title, x + 90, y + 4, 23, INK)
            self.text(detail, x + 90, y - 32, 18, SOFT_INK, width=670, bold=False)
        self._draw_divider(196)
        self.text("Gather. Cook. Share.", 960, 154, 21, KICKER, "center")

    # -- input ----------------------------------------------------------------
    def on_mouse_motion(self, x, y, dx, dy):
        self.hover_control = "back" if inside(self.BACK, x, y) else None
        for index, rect in enumerate(self.TABS):
            if inside(rect, x, y):
                self.hover_control = index
        selected = None
        if self.page == 1:
            selected = self.card_at(x, y)
        self.select(selected)

    def on_mouse_leave(self, x, y):
        self.hover_control = None
        self.select(None)

    def on_mouse_press(self, x, y, button, modifiers):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        if inside(self.BACK, x, y):
            self.go_back()
            return
        for index, rect in enumerate(self.TABS):
            if inside(rect, x, y):
                self.page = index
                self.select(None)
                get_click_sound().play()
                return
        self.on_mouse_motion(x, y, 0, 0)

    def go_back(self):
        get_click_sound().play()
        self.window.show_view(TitleScene(self.state))

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ESCAPE, arcade.key.BACKSPACE):
            self.go_back()
        elif key == arcade.key.TAB:
            self.page = 1 - self.page
            self.select(None)
            get_click_sound().play()
        elif self.page == 1 and key in (arcade.key.LEFT, arcade.key.A, arcade.key.RIGHT, arcade.key.D):
            step = -1 if key in (arcade.key.LEFT, arcade.key.A) else 1
            index = (self.selected + step) % 4 if self.selected is not None else self.last_selected
            self.select(index)
