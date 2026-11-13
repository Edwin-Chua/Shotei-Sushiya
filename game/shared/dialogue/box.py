"""Typewriter dialogue presentation with speaker names and choices.

Text wraps once and is revealed at fixed positions using elapsed time. Voice
blips play on alternate revealed letters. Scenes own conversation progression
and rewards. Hold-to-interact prompts live in game.shared.interaction."""

import math
import re

import arcade

from game.app.constants import SCREEN_WIDTH
from game.shared.audio import get_click_sound
from game.shared.text import label
from game.shared.widgets import panel


class DialogueBox:
    """A message and a short list of answers, in the manner of the handheld
    monster-catching games: the words in a panel across the bottom of the
    screen, the choices in a smaller panel above its right-hand end, picked
    with the mouse or with the keyboard.

    The words appear a letter at a time, with a blip of the speaker's voice
    behind them, and the box knows when it has finished saying them
    (`finished`) so a caller can decide what the next press means - skip the
    rest of this line, or move on to the next one.

    It is deliberately modal. A scene showing one should hand it every click
    and key press and do nothing else with them, which is what stops the
    player wandering off in the middle of being asked a question.

    `on_choose` is called with the chosen label, or with None if the player
    backed out with escape or a right-click. It is called last, after the
    box has finished with itself, so an answer is free to ask the next
    question."""

    LEFT, RIGHT = 240, SCREEN_WIDTH - 240
    BOTTOM, TOP = 110, 255      # grows with longer text
    FONT_SIZE = 25
    LINE_HEIGHT = 44
    TEXT_PAD = 48
    OPTION_WIDTH = 300
    OPTION_HEIGHT = 52
    # Menu colours. Also borrowed by game.shared.widgets.menu and the guide
    # screen, so they stay as they were; the box itself uses the style below.
    PAPER = (250, 246, 232)
    SHADE = (214, 202, 176)
    INK = (52, 40, 32)
    PICKED = (247, 214, 138)

    # The box's own look: rounded timber-and-paper panel, warm brown ink,
    # and a coloured name tab per speaker.
    TEXT_INK = (74, 50, 36)
    PLATE_HEIGHT = 46
    PLATE_PAD = 26               # slack either side of the name
    PLATE_INK = (255, 250, 238)
    SPEAKER_COLOURS = {
        "postman": (78, 128, 186),
        "shotei": (226, 106, 86), "sh\u014dtei": (226, 106, 86),
        "iketei": (226, 106, 86),
        "mama": (198, 96, 150), "papa": (92, 140, 96),
        "rooster": (214, 120, 48), "hen": (214, 150, 60),
    }
    SPEAKER_FALLBACK = ((86, 150, 170), (150, 110, 186), (120, 160, 80),
                        (214, 150, 60), (198, 96, 120))

    # Characters a second. Read aloud, ordinary prose runs at roughly this
    # pace; much faster and the reveal is a flicker rather than a delivery,
    # much slower and the player starts pressing the key to get past it.
    REVEAL_SPEED = 22.0
    # One blip per this many letters. See the module note above.
    BLIP_EVERY = 2

    UP_KEYS = (arcade.key.UP, arcade.key.W)
    DOWN_KEYS = (arcade.key.DOWN, arcade.key.S)
    # Enter and not space: space is the hop out on the island, and a key
    # that hops in one place and answers a question in another is a key the
    # player has to think about.
    TAKE_KEYS = (arcade.key.ENTER, arcade.key.RETURN)
    DROP_KEYS = (arcade.key.ESCAPE,)

    def __init__(self, text, options, on_choose, speaker=None, voice=None,
                 reveal_speed=REVEAL_SPEED):
        self.text = text or ""
        self.options = list(options)
        self.on_choose = on_choose
        self.picked = 0

        self.speaker = speaker
        self.voice = voice
        self.reveal_speed = reveal_speed
        self.revealed = 0.0      # how much of the text is on screen, in chars
        self.elapsed = 0.0       # only used to blink the "more" arrow
        self._spoken_to = 0      # how far along the text the voice has got
        self._letters = 0        # letters revealed so far, for BLIP_EVERY
        self._visible_count = -1
        self._line_ranges = self._wrap_lines()
        self.TOP = max(self.TOP, self.BOTTOM + 90 + len(self._line_ranges) * self.LINE_HEIGHT)
        top_gap = 48 if self.speaker else 40
        self._body_lines = [label("", self.LEFT + self.TEXT_PAD,
                                  self.TOP - top_gap - i * self.LINE_HEIGHT,
                                  self.TEXT_INK, self.FONT_SIZE, anchor_y="top")
                            for i in range(len(self._line_ranges))]
        self._speaker_text = label(self.speaker or "", 0, 0, self.PLATE_INK, 23,
                                   anchor_x="center", anchor_y="center")
        self._option_texts = [label(text, 0, 0, self.TEXT_INK, 23, anchor_y="center")
                              for text in self.options]
        if self._option_texts:
            self.OPTION_WIDTH = max(self.OPTION_WIDTH,
                                    max(t.content_width for t in self._option_texts) + 84)

    def _wrap_lines(self):
        """Wrap the COMPLETE sentence once using font metrics.

        Each line owns a Text object, avoiding draw_text's changing-string
        cache and keeping word positions fixed during typewriter reveal.
        Ranges retain original character offsets for speech/reveal timing.
        """
        probe = label("", 0, 0, self.TEXT_INK, self.FONT_SIZE)
        width = self.RIGHT - self.LEFT - self.TEXT_PAD * 2
        lines = []
        offset = 0
        for paragraph in self.text.split("\n"):
            start = end = None
            for word in re.finditer(r"\S+", paragraph):
                word_start, word_end = offset + word.start(), offset + word.end()
                if start is not None:
                    probe.text = self.text[start:word_end]
                    if probe.content_width > width:
                        lines.append((start, end))
                        start = None
                if start is None:
                    start = word_start
                # Also split an unusually long token to prevent overflow.
                for stop in range(word_start + 1, word_end + 1):
                    probe.text = self.text[start:stop]
                    if probe.content_width > width and stop - 1 > start:
                        lines.append((start, stop - 1))
                        start = stop - 1
                end = word_end
            lines.append((start, end) if start is not None else (offset, offset))
            offset += len(paragraph) + 1
        return lines

    # -- where everything sits ------------------------------------------------
    def _row(self, index):
        """left, bottom, right, top of one answer. Counted down from the top
        of the menu, so the first answer is the top one - reading order."""
        right = self.RIGHT
        top = self.TOP + 26 + self.OPTION_HEIGHT * (len(self.options) - index)
        return (right - self.OPTION_WIDTH, top - self.OPTION_HEIGHT, right, top)

    def _row_at(self, x, y):
        for index in range(len(self.options)):
            left, bottom, right, top = self._row(index)
            if left <= x <= right and bottom <= y <= top:
                return index
        return None

    # -- the typewriter -------------------------------------------------------
    @property
    def finished(self):
        """Whether the whole line is on screen."""
        return self.revealed >= len(self.text)

    @property
    def shown(self):
        """The part of the line that has arrived so far."""
        return self.text[:int(self.revealed)]

    def skip(self):
        """Put the rest of the line up at once, for the player who has read
        ahead. No blips for the letters jumped over: a line's worth of them
        fired in one frame is a burst of noise, and the point of the skip is
        to get past the delivery, not to hear it all at once."""
        self.revealed = float(len(self.text))
        self._spoken_to = len(self.text)

    def update(self, dt):
        """Let more of the line through, and speak whatever that added."""
        self.elapsed += dt
        if self.finished:
            return
        self.revealed = min(self.revealed + self.reveal_speed * dt,
                            float(len(self.text)))
        reached = int(self.revealed)
        if reached <= self._spoken_to:
            return
        for char in self.text[self._spoken_to:reached]:
            # Spaces and punctuation are silence in the voice library, so
            # they are skipped rather than counted - otherwise the every-
            # second-letter pacing would drift with the word lengths.
            if not char.isalpha():
                continue
            self._letters += 1
            if self.voice is not None and self._letters % self.BLIP_EVERY == 1:
                self.voice.blip(char)
        self._spoken_to = reached

    # -- drawing --------------------------------------------------------------
    def _speaker_colour(self):
        name = (self.speaker or "").strip().lower()
        if name in self.SPEAKER_COLOURS:
            return self.SPEAKER_COLOURS[name]
        return self.SPEAKER_FALLBACK[sum(map(ord, name)) % len(self.SPEAKER_FALLBACK)]

    def _draw_nameplate(self):
        """Who is talking, on a coloured tab across the panel's top edge."""
        width = max(150, self._speaker_text.content_width + self.PLATE_PAD * 2)
        left = self.LEFT + 34
        bottom = self.TOP - self.PLATE_HEIGHT / 2 + 4
        right, top = left + width, bottom + self.PLATE_HEIGHT
        colour = self._speaker_colour()
        dark = tuple(int(c * 0.62) for c in colour)
        panel.draw_rounded(left - 1, bottom - 6, right + 1, top - 2,
                           self.PLATE_HEIGHT / 2, (20, 14, 10, 80))
        panel.draw_pill(left, bottom, right, top, colour, dark, 3)
        panel.draw_rounded(left + 12, top - 13, right - 12, top - 8, 2,
                           (255, 255, 255, 60))
        self._speaker_text.position = ((left + right) / 2, (bottom + top) / 2 + 1)
        self._speaker_text.draw()

    def _draw_more(self):
        """A bobbing arrow beside an Enter key: the line is done."""
        bob = abs(math.sin(self.elapsed * 4.0)) * 6
        x, y = self.RIGHT - 56, self.BOTTOM + 36
        width = panel.keycap_width("Enter", 15)
        panel.draw_keycap(x - width - 22, y, "Enter", 15, 28)
        arcade.draw_triangle_filled(x - 13, y + 9 - bob, x + 13, y + 9 - bob,
                                    x, y - 9 - bob, panel.TIMBER)
        arcade.draw_triangle_filled(x - 8, y + 6 - bob, x + 8, y + 6 - bob,
                                    x, y - 4 - bob, panel.CORAL)

    def draw(self):
        panel.draw_panel(self.LEFT, self.BOTTOM, self.RIGHT, self.TOP, radius=26)
        if self.speaker:
            self._draw_nameplate()
        count = int(self.revealed)
        if count != self._visible_count:
            for line, (start, end) in zip(self._body_lines, self._line_ranges):
                line.text = self.text[start:min(end, count)] if count > start else ""
            self._visible_count = count
        for line in self._body_lines:
            line.draw()

        if not self.options:
            if self.finished:
                self._draw_more()
            return
        menu_bottom = self._row(len(self.options) - 1)[1] - 12
        menu_top = self._row(0)[3] + 12
        panel.draw_panel(self.RIGHT - self.OPTION_WIDTH - 12, menu_bottom,
                         self.RIGHT, menu_top, radius=20)
        for index in range(len(self.options)):
            left, bottom, right, top = self._row(index)
            middle = (bottom + top) / 2
            if index == self.picked:
                panel.draw_pill(left + 2, bottom + 4, right - 14, top - 4,
                                panel.HONEY, panel.TIMBER_LIGHT, 2)
                arcade.draw_triangle_filled(left + 18, middle + 9, left + 18, middle - 9,
                                            left + 31, middle, panel.CORAL)
            text = self._option_texts[index]
            text.position = (left + 44, middle + 1)
            text.draw()

    # -- answering it ---------------------------------------------------------
    def choose(self, index):
        """Answer with one of the options, or with None to back out.

        The one place every answer passes through, mouse or keyboard, which
        is why the click lives here rather than in each handler - there is
        no way to answer a box and miss it. It is played before the answer
        is handed over, because handing it over often changes the scene."""
        get_click_sound().play()
        label = None if index is None else self.options[index]
        self.on_choose(label)

    def on_mouse_motion(self, x, y):
        row = self._row_at(x, y)
        if row is not None:
            self.picked = row

    def on_mouse_press(self, x, y, button):
        if button == arcade.MOUSE_BUTTON_RIGHT:
            self.choose(None)
            return
        row = self._row_at(x, y)
        # A click anywhere else is ignored rather than taken as the
        # highlighted answer: a stray click should not decide anything.
        if row is not None:
            self.picked = row
            self.choose(row)

    def on_key_press(self, key):
        if not self.options:
            # A box with nothing to answer is dismissed by any of the keys
            # that would have answered it.
            if key in self.TAKE_KEYS or key in self.DROP_KEYS:
                self.choose(None)
        elif key in self.UP_KEYS:
            self.picked = (self.picked - 1) % len(self.options)
        elif key in self.DOWN_KEYS:
            self.picked = (self.picked + 1) % len(self.options)
        elif key in self.TAKE_KEYS:
            self.choose(self.picked)
        elif key in self.DROP_KEYS:
            self.choose(None)
