"""Parchment game introduction and an angled, animated developer showcase.

Transparent two-cell pose atlases supply idle and expressive hover portraits.
Individual <name>-idle/hover.png files may override atlas cells.
"""

import math

import arcade

from game.shared.audio import get_click_sound
from game.app.constants import TEAM_CHARACTERS_DIR, ABOUT_RESTAURANT_BG, CREAM, BRASS
from game.screens.base import FrontScene
from game.screens.title import TitleScene
from game.screens.background import draw_menu_backdrop
from game.screens.showcase import ShowcaseArt, INK


TEAM = (
    ("edwin", "Edwin", (176, 111, 59), (0.035, 0.21), (0.36, 0.515)),
    ("joanne", "Joanne", (160, 79, 75), (0.055, 0.21), (0.435, 0.585)),
    ("hongyi", "Hongyi", (80, 123, 104), (0.055, 0.215), (0.435, 0.555)),
    ("jack", "Jack", (79, 112, 143), (0.04, 0.215), (0.385, 0.57)),
)
def inside(rect, x, y):
    left, bottom, right, top = rect
    return left <= x <= right and bottom <= y <= top


class AboutScene(FrontScene):
    FOOTER = "Mouse to explore  /  A D to select a developer  /  TAB to switch pages  /  ESC to return"
    TABS = ((637, 865, 945, 921), (975, 865, 1283, 921))
    BACK = (120, 60, 335, 116)

    def __init__(self, state):
        super().__init__(state)
        self.page = 1  # Open directly on the new developer showcase.
        self.selected = None
        self.last_selected = 0
        self.amounts = [0.0] * len(TEAM)
        self.hover_control = None
        self.texts = {}
        self.art = ShowcaseArt()
        self.restaurant = arcade.load_texture(ABOUT_RESTAURANT_BG)
        self.portraits = []
        self.foot_offsets = []
        folder = TEAM_CHARACTERS_DIR
        for slug, _, _, idle_crop, hover_crop in TEAM:
            sheet = None
            pair = arcade.SpriteList()
            offsets = []
            atlas_path = folder / f"{slug}-poses.png"
            atlas = arcade.load_texture(atlas_path) if atlas_path.exists() else None
            for pose_index, (pose, crop) in enumerate((("idle", idle_crop), ("hover", hover_crop))):
                path = folder / f"{slug}-{pose}.png"
                if path.exists():
                    texture = arcade.load_texture(path)
                elif atlas is not None:
                    # An atlas has two equal cells. Trim each cell at runtime;
                    # its transparent background and source remain untouched.
                    cell_width = atlas.width // 2
                    texture = atlas.crop(pose_index * cell_width, 0, cell_width, atlas.height)
                    # Ignore nearly invisible generation halos when measuring.
                    bounds = texture.image.getchannel('A').point(
                        [0] * 128 + [255] * 128).getbbox()
                    if bounds:
                        x0, y0, x1, y1 = bounds
                        texture = texture.crop(x0, y0, x1 - x0, y1 - y0)
                else:
                    if sheet is None:
                        sheet = arcade.load_texture(folder / f"{slug}-clean.png")
                    x = int(sheet.width * crop[0])
                    y = int(sheet.height * 0.04)
                    texture = sheet.crop(x, y, int(sheet.width * (crop[1] - crop[0])),
                                         int(sheet.height * 0.935))
                # Align by the feet rather than a gesture's changing silhouette.
                feet = texture.image.getchannel('A').point([0] * 128 + [255] * 128).crop(
                    (0, int(texture.height * 0.9), texture.width, texture.height)).getbbox()
                foot_x = (feet[0] + feet[2]) / 2 if feet else texture.width / 2
                offsets.append(texture.width / 2 - foot_x)
                pair.append(arcade.Sprite(texture))
            self.portraits.append(pair)
            self.foot_offsets.append(offsets)

    def text(self, label, x, y, size=20, color=INK, anchor="left", width=None, bold=False):
        # Cache Text objects: no repeated glyph layout during hover animation.
        key = (label, size, color, anchor, width, bold)
        if key not in self.texts:
            self.texts[key] = arcade.Text(label, x, y, color, size,
                                          anchor_x=anchor, width=width,
                                          multiline=width is not None, bold=bold)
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

    def draw_behind(self):
        draw_menu_backdrop(self.elapsed, dim=100)
        self.art.frame((85, 139, 1835, 953), border=25)
        # Suspended title sign echoes the existing Settings screen.
        for x in (714, 1206):
            arcade.draw_line(x, 1023, x, 1080, (68, 43, 28), 13)
            arcade.draw_line(x - 2, 1023, x - 2, 1080, (184, 139, 78), 4)
        self.art.frame((614, 940, 1306, 1044), paper=False, border=14)
        heading = "MEET THE CREATORS" if self.page else "OUR ISLAND STORY"
        self.text(heading, 960, 976, 31, CREAM, "center", bold=True)
        self.text("SHŌTEI SUSHIYA", 150, 885, 17, INK, bold=True)
        self.text("A TEAM OF FOUR", 1765, 885, 17, INK, "right")
        for index, label in enumerate(("The Game", "Meet the Team")):
            active = index == self.page
            self.art.button(self.TABS[index], active or self.hover_control == index)
            self.text(label, (self.TABS[index][0] + self.TABS[index][2]) / 2,
                      882, 23, INK, "center", bold=True)
        if self.page == 1:
            self.draw_team()
        else:
            self.draw_game()
        self.art.button(self.BACK, self.hover_control == "back")
        self.text("‹  Back", 227, 78, 22, INK, "center", bold=True)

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
            self.art.banner((left, bottom, right, top), accent, index == self.selected)
            # Sun-disc motif gives each figure a clear silhouette.
            arcade.draw_circle_filled(center + 5, top - 152, 103, (255, 228, 167, 35))
            arcade.draw_circle_outline(center + 5, top - 152, 112, (255, 227, 166, 55), 2)
            self.text(f"0{index + 1}", left + 5, top - 42, 18, CREAM, bold=True)
            pair = self.portraits[index]
            for pose, sprite in enumerate(pair):
                sprite.scale = (449 * (1 + 0.11 * amount)) / sprite.texture.height
                scale = (449 * (1 + 0.11 * amount)) / sprite.texture.height
                sprite.center_x = center + 10 + self.foot_offsets[index][pose] * scale
                sprite.bottom = bottom + 61
                sprite.alpha = round(255 * (amount if pose else 1 - amount))
            pair.draw(pixelated=True)
            # Slanted name ribbons sit in front of the characters, like the reference.
            ribbon = [(left + 43, bottom + 4), (right + 43, bottom + 4),
                      (right + 30, bottom + 100), (left + 30, bottom + 100)]
            arcade.draw_polygon_filled(ribbon, (66, 39, 29))
            arcade.draw_line(left + 32, bottom + 100, right + 29, bottom + 100, BRASS, 3)
            self.text(name.upper(), center + 35, bottom + 49, 34, CREAM, "center", bold=True)
            self.text("DEVELOPER", center + 35, bottom + 22, 16, (226, 184, 117), "center", bold=True)
            if self.selected is not None and self.selected != index:
                arcade.draw_polygon_filled(self.art.card_points(left, bottom, right, top, 5),
                                           (40, 28, 23, 28))
        arcade.draw_line(190, 250, 1730, 250, (159, 113, 64), 2)
        if self.selected is None:
            self.text("The people behind the journey", 960, 211, 24, INK, "center", bold=True)
            self.text("Hover over a character to say hello", 960, 178, 17, (118, 79, 44), "center")
        else:
            self.text(f"Meet {TEAM[self.selected][1]}", 960, 211, 24, INK, "center", bold=True)
            self.text("One of the four creators bringing our island adventure to life.",
                      960, 178, 17, (118, 79, 44), "center")

    def draw_game(self):
        self.text("FROM THE SEA TO THE TABLE", 170, 780, 16, (137, 76, 40), bold=True)
        self.text("A feast worth", 170, 718, 42, bold=True)
        self.text("the journey.", 170, 660, 42, bold=True)
        self.text("Shōtei's family is coming to visit her island restaurant. Set out across the archipelago, "
                  "gather fresh ingredients, and return home to prepare a meal to remember.",
                  170, 604, 22, INK, width=655)
        self.art.frame((920, 476, 1750, 814), border=12)
        self.art.texture(self.restaurant, (933, 489, 1737, 801))
        stages = (("01", "A letter from home", "Receive a family letter, map, and checklist."),
                  ("02", "Cast your line", "Explore Momoshima and seek the rare Mythical Fish."),
                  ("03", "Gather the harvest", "Visit the farm for rice, vegetables, eggs, and beef."),
                  ("04", "Bring everyone together", "Prepare Nigiri Sushi, Gyudon, and Golden Fried Rice."))
        for index, (number, title, detail) in enumerate(stages):
            x = 170 + (index % 2) * 805
            y = 388 - (index // 2) * 114
            arcade.draw_circle_filled(x + 21, y + 12, 27, (145, 82, 47))
            self.text(number, x + 21, y + 3, 18, CREAM, "center", bold=True)
            self.text(title, x + 65, y, 23, INK, bold=True)
            self.text(detail, x + 65, y - 36, 18, (108, 71, 43), width=610)
        self.text("Gather. Cook. Share.", 960, 177, 19, (137, 76, 40), "center", bold=True)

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
