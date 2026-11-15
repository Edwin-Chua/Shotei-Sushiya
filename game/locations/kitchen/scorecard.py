"""The scorecard after the feast.

Each dish's stars and the evening's Happiness, the Feast Rank stamped on
with a thump, the four hidden badges turned over one by one (earned in
colour, missed as "???" with a hint), and Play again / Finish. Every number
comes from scoring.py.
"""

import math

import arcade
from PIL import Image

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.locations.kitchen import art, scoring, sounds, story
from game.locations.kitchen import progress as pr
from game.locations.kitchen.bubbles import SpeechBubble
from game.locations.kitchen.feast import ORDER, dish_texture, rank
from game.locations.kitchen.fx import presets
from game.locations.kitchen.panel import CREAM, GOLD, INK, draw_label, draw_star
from game.shared.audio import get_click_sound
from game.shared.text import game_font

BOX = (330, 130, 1590, 950)
PAPER = (238, 222, 190)
INK_SOFT = (120, 86, 60)
STAMP_INK = (168, 22, 46)       # the crimson of the stamp's rings
STAMP_SIZE = 230
STAMP_AT = (1300, 690)
STAMP_TILT = -8                 # degrees
BADGE_SIZE = 96
BADGE_KEYS = tuple(scoring.BADGES)
BADGE_XS = (520, 760, 1000, 1240)
BADGE_Y = 330
BUTTONS = ("Play again", "Finish")
BUTTON_BOXES = ((1150, 165, 1350, 220), (1370, 165, 1550, 220))

_art = {"frame": None, "failed": False}
_textures = {}


def _frame_art():
    """The game's wood-and-parchment frame, or None if it cannot be built."""
    if _art["frame"] is None and not _art["failed"]:
        try:
            from game.screens.showcase import ShowcaseArt
            _art["frame"] = ShowcaseArt()
        except Exception as missing:
            print(f"scorecard frame art unavailable ({missing}) - drawing a plain one.")
            _art["failed"] = True
    return _art["frame"]


def stamp_texture():
    """The rank stamp, or a black box with its name while it is missing."""
    if "stamp" not in _textures:
        if art.exists("rank_stamp"):
            image = art.trimmed_image("rank_stamp").resize((STAMP_SIZE, STAMP_SIZE), Image.NEAREST)
        else:
            art._report_missing("rank_stamp")
            image = art.stand_in_image("rank_stamp", (STAMP_SIZE, STAMP_SIZE))
        _textures["stamp"] = arcade.Texture(image, hash="kitchen-rank-stamp")
    return _textures["stamp"]


def _hint_lines(text, limit=22):
    """A badge hint on one line if it fits, else on two, split at the space
    nearest its middle. No word is cut, and the hints of neighbouring badges,
    240 px apart, never touch."""
    if len(text) <= limit:
        return text
    spaces = [index for index, char in enumerate(text) if char == " "]
    cut = min(spaces, key=lambda index: abs(index - len(text) / 2))
    return text[:cut] + "\n" + text[cut + 1:]


def badge_texture(key):
    """One badge from the 2 x 2 sheet, or a black box with its name."""
    if key not in _textures:
        name = scoring.BADGES[key][0]
        if art.exists("badges"):
            sheet = Image.open(art.path("badges")).convert("RGBA")
            index = BADGE_KEYS.index(key)
            cell_w, cell_h = sheet.width // 2, sheet.height // 2
            left, top = (index % 2) * cell_w, (index // 2) * cell_h
            image = sheet.crop((left, top, left + cell_w, top + cell_h))
            box = image.getchannel("A").getbbox()
            image = image.crop(box) if box else image
            # By its height, so the medal and its ribbon keep their shape.
            width = max(1, round(image.width * BADGE_SIZE / image.height))
            image = image.resize((width, BADGE_SIZE), Image.NEAREST)
        else:
            art._report_missing("badges")
            image = art.stand_in_image(name, (BADGE_SIZE, BADGE_SIZE))
        _textures[key] = arcade.Texture(image, hash=f"kitchen-badge-{key}")
    return _textures[key]


def _inside(box, x, y):
    left, bottom, right, top = box
    return left <= x <= right and bottom <= y <= top


class Scorecard:
    STAMP_DELAY = 1.0       # seconds before the stamp drops
    STAMP_SECONDS = 0.35    # falling from twice its size
    BADGES_AT = 2.2         # the first badge starts to turn
    BADGE_GAP = 0.2
    FLIP_SECONDS = 0.25

    def __init__(self, scene):
        self.scene = scene
        results = scene.progress.results
        self.dish_stars = {dish: scene.progress.dish_stars(dish) for dish in ORDER}
        self.happiness, self.rank_key, self.rank_name = rank(results)
        self.earned = set(scoring.badges(results))
        self.age = 0.0
        self.picked = 1             # Finish, unless the player picks otherwise
        self.stamped = False
        self.revealed = set()       # earned badges whose sound has played
        self.bubble = None

    @property
    def _fx(self):
        fx = self.scene.fx
        return fx if fx.enabled else None

    @property
    def everything_shown(self):
        return self.age >= self.BADGES_AT + len(BADGE_KEYS) * self.BADGE_GAP + self.FLIP_SECONDS

    # -- the reveal ----------------------------------------------------------------
    def update(self, dt):
        self.age += dt
        if self.bubble is not None:
            self.bubble.update(dt)
        if not self.stamped and self.age >= self.STAMP_DELAY + self.STAMP_SECONDS:
            self._stamp()
        for index, key in enumerate(BADGE_KEYS):
            turned = self.BADGES_AT + index * self.BADGE_GAP + self.FLIP_SECONDS
            if key in self.earned and key not in self.revealed and self.age >= turned:
                self.revealed.add(key)
                sounds.play("badge_reveal")

    def _stamp(self):
        """The stamp lands: a thump, a shake, a puff of dust, the fanfare, and
        a parent's word on the evening."""
        self.stamped = True
        sounds.play("stamp_thump")
        sounds.play("fanfare_feast_rank")
        fx = self._fx
        if fx is not None:
            fx.shake_screen(6, 0.25)
            fx.screen.burst(presets.SMOKE, STAMP_AT[0], STAMP_AT[1] - STAMP_SIZE / 2, count=10)
        speaker, line = story.RANK_LINES[self.rank_key]
        parent = self.scene.family.by_name[speaker]
        self.bubble = SpeechBubble(story.say(line, self.scene.state), speaker=speaker,
                                   voice=parent.voice, seconds=5.0)

    def skip(self):
        """F8: everything shown at once."""
        if not self.stamped:
            self._stamp()
        if self.earned - self.revealed:
            sounds.play("badge_reveal")
        self.revealed = set(self.earned)
        self.age = max(self.age, self.BADGES_AT + len(BADGE_KEYS) * self.BADGE_GAP
                       + self.FLIP_SECONDS)

    # -- input ---------------------------------------------------------------------
    def on_key_press(self, key):
        if key in (arcade.key.LEFT, arcade.key.A, arcade.key.UP, arcade.key.W):
            self.picked = 0
        elif key in (arcade.key.RIGHT, arcade.key.D, arcade.key.DOWN, arcade.key.S):
            self.picked = 1
        elif key in (arcade.key.ENTER, arcade.key.RETURN, arcade.key.SPACE, arcade.key.E):
            self.choose(self.picked)

    def on_mouse_motion(self, x, y):
        for index, box in enumerate(BUTTON_BOXES):
            if _inside(box, x, y):
                self.picked = index

    def on_mouse_press(self, x, y, button):
        for index, box in enumerate(BUTTON_BOXES):
            if _inside(box, x, y):
                self.picked = index
                self.choose(index)
                return

    def choose(self, index):
        get_click_sound().play()
        if index == 0:
            self.scene.play_again()
        else:
            self.scene.finish_evening()

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (12, 8, 6, 150))
        frame = _frame_art()
        if frame is not None:
            frame.frame(BOX, paper=True)
        else:
            left, bottom, right, top = BOX
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (84, 54, 36))
            arcade.draw_lrbt_rectangle_filled(left + 19, right - 19, bottom + 19, top - 19, PAPER)
        draw_label("Feast Scorecard", SCREEN_WIDTH / 2, 892, INK, 36)
        self._draw_dishes()
        self._draw_stamp()
        if self.bubble is not None and not self.bubble.done:
            self.bubble.draw(STAMP_AT[0] - 10, 430)
        self._draw_badges()
        self._draw_buttons()

    def _draw_dishes(self):
        for row, dish in enumerate(ORDER):
            y = 790 - row * 90
            texture, fit = dish_texture(dish, 110 if dish == "nigiri" else 64)
            width, height = texture.width * fit, texture.height * fit
            arcade.draw_texture_rect(texture, arcade.XYWH(470, y, width, height), pixelated=True)
            draw_label(pr.DISH_NAMES[dish], 560, y, INK, 24, anchor_x="left")
            for index in range(3):
                lit = index < self.dish_stars[dish]
                draw_star(880 + index * 46, y, 18, GOLD if lit else CREAM,
                          alpha=255 if lit else 110)
        draw_label(f"Happiness  {self.happiness} / 9", 420, 520, INK, 28, anchor_x="left")

    def _draw_stamp(self):
        t = (self.age - self.STAMP_DELAY) / self.STAMP_SECONDS
        if t <= 0:
            return
        x, y = STAMP_AT
        landed = self.age - self.STAMP_DELAY - self.STAMP_SECONDS     # seconds since it landed
        if t < 1.0:
            scale = 2.0 - t * t             # falls from twice its size, faster as it lands
        else:
            # Pressed down a touch as it lands, then springing back.
            scale = 1.0 - 0.06 * math.sin(math.pi * min(landed / 0.15, 1.0))
            if landed < 0.35:
                # Ink squeezed out round the edge, spreading and fading.
                spread = landed / 0.35
                arcade.draw_circle_outline(x, y, STAMP_SIZE / 2 * (1 + 0.22 * spread),
                                           (*STAMP_INK, int(130 * (1 - spread))), 5)
        size = STAMP_SIZE * scale
        arcade.draw_texture_rect(stamp_texture(), arcade.XYWH(x, y, size, size), angle=STAMP_TILT,
                                 alpha=int(255 * min(1.0, t * 2)), pixelated=True)
        if t >= 1.0:
            self._draw_rank_name(x, y, scale)

    def _draw_rank_name(self, x, y, scale):
        """The rank name inked inside the rings: two lines (Legendary / Feast),
        tilted with the stamp, with a faint second print a pixel off, as a
        rubber stamp leaves."""
        words = self.rank_name.split(" ", 1)
        lines = list(zip(words, (30, 21))) if len(words) == 2 else [(words[0], 28)]
        rises = (16, -20) if len(lines) == 2 else (0,)
        colour = STAMP_INK if art.exists("rank_stamp") else (236, 96, 80)
        tilt = math.radians(STAMP_TILT)
        for (word, size), rise in zip(lines, rises):
            # Each line's middle, turned with the stamp (arcade turns clockwise).
            line_x = x + rise * scale * math.sin(tilt)
            line_y = y + rise * scale * math.cos(tilt)
            for shift, alpha in ((1.5, 90), (0.0, 235)):
                arcade.draw_text(word, line_x + shift, line_y - shift, (*colour, alpha),
                                 size * scale, anchor_x="center", anchor_y="center", bold=True,
                                 rotation=STAMP_TILT, font_name=game_font())

    def _draw_badges(self):
        draw_label("Badges", BADGE_XS[0] - 60, BADGE_Y + 82, INK, 22, anchor_x="left")
        for index, key in enumerate(BADGE_KEYS):
            t = (self.age - self.BADGES_AT - index * self.BADGE_GAP) / self.FLIP_SECONDS
            if t <= 0:
                continue
            x = BADGE_XS[index]
            squash = min(1.0, t)            # turning over: scale x from 0 to 1
            name, hint, _rule = scoring.BADGES[key]
            earned = key in self.earned
            texture = badge_texture(key)
            colour = (255, 255, 255, 255) if earned else (40, 30, 25, 255)
            arcade.draw_texture_rect(texture, arcade.XYWH(x, BADGE_Y, texture.width * squash,
                                                          texture.height),
                                     color=arcade.types.Color(*colour),
                                     alpha=255 if earned else 200, pixelated=True)
            if t < 1.0:
                continue
            if earned:
                # A shine sweeping across the medal now and then.
                sweep = (self.age * 0.8 + index * 0.3) % 1.6
                if sweep < 1.0:
                    shine_x = x - texture.width / 2 + texture.width * sweep
                    arcade.draw_lrbt_rectangle_filled(shine_x - 5, shine_x + 5,
                                                      BADGE_Y - texture.height / 2,
                                                      BADGE_Y + texture.height / 2,
                                                      (255, 255, 255, 90))
                draw_label(name, x, BADGE_Y - 70, INK, 16)
            else:
                draw_label("???", x, BADGE_Y, CREAM, 26)
                arcade.draw_text(_hint_lines(hint), x, BADGE_Y - 60, INK_SOFT, 13,
                                 width=240, align="center", anchor_x="center", anchor_y="top",
                                 multiline=True, font_name=game_font())

    def _draw_buttons(self):
        frame = _frame_art()
        for index, (label, box) in enumerate(zip(BUTTONS, BUTTON_BOXES)):
            active = index == self.picked
            if frame is not None:
                frame.button(box, active=active)
            else:
                left, bottom, right, top = box
                arcade.draw_lrbt_rectangle_filled(left, right, bottom, top,
                                                  GOLD if active else CREAM)
                arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, INK, 3)
            left, bottom, right, top = box
            draw_label(label, (left + right) / 2, (bottom + top) / 2, INK, 22)
