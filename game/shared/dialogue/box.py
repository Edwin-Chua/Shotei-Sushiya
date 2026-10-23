"""Typewriter dialogue presentation with speaker names and choices.

Text wraps once and is revealed at fixed positions using elapsed time. Voice
blips play on alternate revealed letters. Scenes own conversation progression
and rewards. Hold-to-interact prompts live in game.shared.interaction."""

import re
import arcade

from game.app.constants import SCREEN_WIDTH, WOOD, WOOD_DARK_PROTOTYPE as WOOD_DARK
from game.shared.audio import get_click_sound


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
    BOTTOM, TOP = 115, 305
    FONT_SIZE = 24
    LINE_HEIGHT = 44
    TEXT_PAD = 38
    OPTION_WIDTH = 300
    OPTION_HEIGHT = 48
    PAPER = (250, 246, 232)
    SHADE = (214, 202, 176)      # the paper's own shadow, under the top edge
    INK = (52, 40, 32)
    PICKED = (247, 214, 138)

    # The nameplate over the left end of the panel, and the letters on it -
    # pale, because it is wood rather than paper.
    PLATE_HEIGHT = 44
    PLATE_PAD = 22               # slack either side of the name
    PLATE_INK = (255, 248, 228)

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
        self._body_lines = [arcade.Text("", self.LEFT + self.TEXT_PAD,
                                      self.TOP - 32 - i * self.LINE_HEIGHT,
                                      self.INK, self.FONT_SIZE, anchor_y="top")
                            for i in range(len(self._line_ranges))]
        self._speaker_text = arcade.Text(self.speaker or "", 0, 0,
                                         self.PLATE_INK, 21, bold=True,
                                         anchor_x="center", anchor_y="center")
        self._more_text = arcade.Text("ENTER  /  Continue", self.RIGHT - 62,
                                      self.BOTTOM + 24, self.INK, 17,
                                      anchor_x="right", anchor_y="center")
        self._option_texts = [arcade.Text(label, 0, 0, self.INK, 21,
                                         anchor_y="center") for label in self.options]
        if self._option_texts:
            self.OPTION_WIDTH = max(self.OPTION_WIDTH,
                                    max(t.content_width for t in self._option_texts) + 72)

    def _wrap_lines(self):
        """Wrap the COMPLETE sentence once using font metrics.

        Each line owns a Text object, avoiding draw_text's changing-string
        cache and keeping word positions fixed during typewriter reveal.
        Ranges retain original character offsets for speech/reveal timing.
        """
        probe = arcade.Text("", 0, 0, self.INK, self.FONT_SIZE)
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
        top = self.TOP + 12 + self.OPTION_HEIGHT * (len(self.options) - index)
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
    @staticmethod
    def _panel(left, bottom, right, top):
        """Layered timber, brass accents, and softly shaded parchment."""
        arcade.draw_lrbt_rectangle_filled(left - 8, right + 14, bottom - 18, top + 2,
                                          (12, 18, 20, 115))
        arcade.draw_lrbt_rectangle_filled(left - 12, right + 12, bottom - 12, top + 12,
                                          (69, 43, 29))
        arcade.draw_lrbt_rectangle_outline(left - 8, right + 8, bottom - 8, top + 8,
                                           (175, 127, 73), 2)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, DialogueBox.PAPER)
        for index in range(6):
            arcade.draw_lrbt_rectangle_filled(left, right, top - 3 * (index + 1),
                                              top - 3 * index, (160, 129, 85, 24 - index * 4))
        arcade.draw_lrbt_rectangle_outline(left + 7, right - 7, bottom + 7, top - 7,
                                           (210, 191, 154), 1)
        for x in (left - 5, right + 5):
            for y in (bottom - 5, top + 5):
                arcade.draw_circle_filled(x, y, 3, (229, 184, 109))

    def _draw_nameplate(self):
        """Who is talking, on a small board over the left end of the panel.

        Wood rather than paper, and over the corner rather than inside the
        text area: a name set in the same ink on the same paper as the words
        reads as the first line of them."""
        width = max(150, self._speaker_text.content_width + self.PLATE_PAD * 2)
        left = self.LEFT + 24
        bottom = self.TOP + 8
        right, top = left + width, bottom + self.PLATE_HEIGHT
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, WOOD)
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, WOOD_DARK, 3)
        arcade.draw_lrbt_rectangle_outline(left + 4, right - 4, bottom + 4, top - 4,
                                           (200, 156, 91), 1)
        self._speaker_text.x, self._speaker_text.y = (left + right) / 2, (bottom + top) / 2
        self._speaker_text.draw()

    def _draw_more(self):
        """The nudge that says the line is done and the player is holding
        things up. Blinked rather than steady, because a mark that never
        changes is read as part of the frame."""
        if self.elapsed % 1.0 > 0.6:
            return
        middle = self.BOTTOM + 22
        arcade.draw_triangle_filled(self.RIGHT - 44, middle + 6,
                                    self.RIGHT - 28, middle + 6,
                                    self.RIGHT - 36, middle - 5, self.INK)
        self._more_text.draw()

    def draw(self):
        self._panel(self.LEFT, self.BOTTOM, self.RIGHT, self.TOP)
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
        menu = (self._row(len(self.options) - 1)[1], self._row(0)[3])
        self._panel(self.RIGHT - self.OPTION_WIDTH, menu[0], self.RIGHT, menu[1])
        for index, label in enumerate(self.options):
            left, bottom, right, top = self._row(index)
            middle = (bottom + top) / 2
            if index == self.picked:
                arcade.draw_lrbt_rectangle_filled(left + 3, right - 3,
                                                  bottom + 2, top - 2, self.PICKED)
                # A pointer as well as the highlight: on a warm palette the
                # highlight alone is easy to lose against the paper.
                arcade.draw_triangle_filled(left + 14, middle + 7, left + 14, middle - 7,
                                            left + 25, middle, self.INK)
            text = self._option_texts[index]
            text.x, text.y = left + 40, middle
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
