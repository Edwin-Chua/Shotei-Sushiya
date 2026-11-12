"""
The "XXX Collected!" banner: an item icon, a burst of sparkles, a line of
text and a chime, shown centre-screen whenever the player picks something up.

Built once, reused for every collectible - the egg today, rice or beef later.
A scene owns one CollectionPopup and calls show(item) when something is
gathered; nothing else about the scene needs to change per item.

MODAL, LIKE DialogueBox
------------------------
While the popup is up it eats the whole frame: the scene should skip its own
movement update and hand every key to the popup, the same contract
DialogueBox already asks scenes to honour (see game/shared/dialogue/box.py's own
note on this). A collection worth a fanfare is worth a beat of stillness -
a player who walked on through the middle of it would barely register it
happened.

TIMING
------
Three phases, one Clip-shaped timeline (though this does not use
game/shared/animation.Clip - the phases are of different KINDS of thing, not frames
of one drawing):
    POP     the icon and the sparkles grow in, fast
    HOLD    everything sits still, full size, readable
    FADE    the whole banner fades out
Advanced by elapsed seconds, so it plays at the same pace at any frame rate.
"""

import math
import os
import random

import arcade

from game.shared.audio import get_collected_sound
from game.app.constants import PIXEL_FONT, PIXEL_FONT_NAME, SCREEN_HEIGHT, SCREEN_WIDTH
from game.shared.widgets.sparkle import draw_sparkle

_pixel_font_loaded = False


def _pixel_font():
    """The banner's display face, loaded once per run. Returns the font
    name to hand arcade.draw_text if the file could be read, or None if it
    could not - the same graceful-fallback shape game/shared/dialogue/voice.py uses for a
    missing asset: the banner still reads fine in Arcade's default font,
    it just does not look like an arcade cabinet doing it.

    Loaded lazily rather than at import time, because arcade.load_font
    needs a GL context - the same reason textures throughout this project
    are loaded behind a get_*() function rather than at module scope."""
    global _pixel_font_loaded
    if not _pixel_font_loaded:
        if os.path.isfile(PIXEL_FONT):
            try:
                arcade.load_font(PIXEL_FONT)
            except Exception as unloadable:
                print(f"cannot load {os.path.basename(PIXEL_FONT)} "
                      f"({unloadable}) - the collection banner will use the "
                      "default font.")
        else:
            print(f"{PIXEL_FONT} not found - the collection banner will "
                  "use the default font.")
        _pixel_font_loaded = True
    return PIXEL_FONT_NAME if os.path.isfile(PIXEL_FONT) else None


class CollectionPopup:
    """One centre-screen "item collected" banner, reusable across items."""

    POP_SECONDS = 0.28
    HOLD_SECONDS = 1.1
    FADE_SECONDS = 0.45

    ICON_SIZE = 140         # drawn size at full scale, before the pop grows it
    POP_OVERSHOOT = 1.18    # icon grows slightly past full size before settling
    ICON_Y = SCREEN_HEIGHT / 2 + 40

    TEXT_COLOR = (255, 250, 230)
    SHADOW_COLOR = (10, 14, 18, 220)
    FONT_SIZE = 34

    # The banner's own text, in the pixel display face rather than the
    # default font everywhere else in the UI - a punchier, arcade-cabinet
    # "XXX Collected!" rather than the readable-prose look the rest of the
    # interface uses. Yellow rather than TEXT_COLOR's warm white: a banner
    # is a moment to notice, and it is drawn straight over the scene now -
    # no panel behind it - so the colour is doing the contrast work a dark
    # plate used to.
    BANNER_TEXT_COLOR = (255, 214, 92)
    BANNER_SHADOW_COLOR = (74, 46, 18, 235)
    BANNER_FONT_SIZE = 30

    SPARKLE_COUNT = 10
    SPARKLE_COLOR = (255, 232, 140)
    SPARKLE_RADIUS = 150      # how far out the sparkles travel
    # Sparkle size varies more than it used to - some noticeably bigger,
    # some small - which reads as a scatter of glints rather than one
    # uniform ring of identical stars.
    SPARKLE_SIZE_RANGE = (0.4, 1.8)

    def __init__(self):
        self.active = False
        self.elapsed = 0.0
        self.icon = None
        self.label = ""
        self._sparkles = []    # (angle, distance_scale, size_scale, phase)

    @property
    def duration(self):
        return self.POP_SECONDS + self.HOLD_SECONDS + self.FADE_SECONDS

    def show(self, icon, label):
        """Start the banner for one item. `icon` is a texture (or anything
        with .width/.height that arcade.Sprite accepts); `label` is the noun
        shown, e.g. "Egg" - the banner adds "Collected!" itself."""
        self.active = True
        self.elapsed = 0.0
        self.icon = icon
        self.label = label
        # A fresh scatter of sparkle directions each time, so two collections
        # in a row do not burst in an identical pattern.
        self._sparkles = [
            (random.uniform(0, math.tau), random.uniform(0.75, 1.0),
             random.uniform(*self.SPARKLE_SIZE_RANGE), random.uniform(0, math.tau))
            for _ in range(self.SPARKLE_COUNT)
        ]
        get_collected_sound().play()

    def update(self, dt):
        """Returns True on the one frame the banner finishes, so a scene can
        act on it (release whatever it was waiting on) without polling
        `active` every frame itself."""
        if not self.active:
            return False
        self.elapsed += dt
        if self.elapsed >= self.duration:
            self.active = False
            return True
        return False

    # -- timing shape -----------------------------------------------------
    def _phase(self):
        """Which phase we are in, and how far through it, 0-1."""
        t = self.elapsed
        if t < self.POP_SECONDS:
            return "pop", t / self.POP_SECONDS
        t -= self.POP_SECONDS
        if t < self.HOLD_SECONDS:
            return "hold", t / self.HOLD_SECONDS
        t -= self.HOLD_SECONDS
        return "fade", min(t / self.FADE_SECONDS, 1.0)

    @staticmethod
    def _ease_out(t):
        """Quick start, gentle finish - a pop should slow into place rather
        than arrive at a constant speed."""
        return 1.0 - (1.0 - t) ** 3

    def _icon_scale(self, phase, amount):
        if phase == "pop":
            eased = self._ease_out(amount)
            # Overshoots past 1.0 then the eased curve settles it back down
            # towards the end of the pop, which is what makes it feel like it
            # lands rather than simply stops growing.
            return eased * self.POP_OVERSHOOT if amount < 0.85 else \
                self.POP_OVERSHOOT - (self.POP_OVERSHOOT - 1.0) * (
                    (amount - 0.85) / 0.15)
        return 1.0

    def _alpha(self, phase, amount):
        if phase == "fade":
            return int(255 * (1.0 - amount))
        if phase == "pop":
            return int(255 * min(amount * 2.5, 1.0))
        return 255

    # -- drawing ------------------------------------------------------------
    def draw(self):
        if not self.active:
            return
        phase, amount = self._phase()
        alpha = self._alpha(phase, amount)
        scale = self._icon_scale(phase, amount)

        self._draw_sparkles(phase, amount, alpha)
        self._draw_icon(scale, alpha)
        self._draw_banner(phase, amount, alpha)

    def _draw_icon(self, scale, alpha):
        if self.icon is None:
            return
        size = self.ICON_SIZE * scale
        cx, cy = SCREEN_WIDTH / 2, self.ICON_Y
        sprite = arcade.Sprite(scale=size / max(self.icon.width, 1))
        sprite.texture = self.icon
        sprite.center_x, sprite.center_y = cx, cy
        sprite.alpha = alpha
        batch = arcade.SpriteList()
        batch.append(sprite)
        batch.draw()

    def _draw_sparkles(self, phase, amount, alpha):
        """A burst of small four-point stars flying outward from the icon,
        fading as they go. Pure arcade.draw_* calls - no new art, no particle
        system - which is enough for a burst this short-lived."""
        if phase == "hold":
            travel = 1.0
        elif phase == "pop":
            travel = self._ease_out(amount)
        else:
            travel = 1.0
        cx, cy = SCREEN_WIDTH / 2, self.ICON_Y
        for angle, reach, size_scale, phase_offset in self._sparkles:
            distance = self.SPARKLE_RADIUS * reach * travel
            twinkle = 0.6 + 0.4 * math.sin(self.elapsed * 9.0 + phase_offset)
            x = cx + math.cos(angle) * distance
            y = cy + math.sin(angle) * distance
            spark_alpha = int(alpha * twinkle * max(0.0, 1.0 - travel * 0.15))
            if spark_alpha <= 0:
                continue
            draw_sparkle(x, y, 9 * size_scale,
                        (*self.SPARKLE_COLOR, spark_alpha))

    def _draw_banner(self, phase, amount, alpha):
        """The label text, floating free over the scene - no panel behind
        it. The drop shadow is what keeps it readable against whatever
        backdrop happens to be there (grass, sea, the inside of a barn)
        instead of a plate doing that job."""
        text = f"{self.label} Collected!"
        font = _pixel_font()
        font_size = self.BANNER_FONT_SIZE if font else self.FONT_SIZE
        cx = SCREEN_WIDTH / 2
        cy = self.ICON_Y - self.ICON_SIZE / 2 - 60

        text_color = self.BANNER_TEXT_COLOR if font else self.TEXT_COLOR
        shadow_color = self.BANNER_SHADOW_COLOR if font else self.SHADOW_COLOR
        kwargs = dict(font_size=font_size, anchor_x="center",
                      anchor_y="center", bold=font is None)
        if font:
            kwargs["font_name"] = font
        arcade.draw_text(text, cx + 3, cy - 3, (*shadow_color[:3], alpha),
                         **kwargs)
        arcade.draw_text(text, cx, cy, (*text_color, alpha), **kwargs)
