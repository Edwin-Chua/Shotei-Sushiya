"""Speech bubbles and emotes for the parents.

A speech bubble types its line out with the speaker's Animalese voice; an
emote is a small picture (a heart, a note...) that pops up over a head. The
scene draws both after the room's shaders, so the grade and the blur behind
a panel never dim them.
"""

import arcade
from PIL import Image

from game.locations.kitchen import art
from game.shared.text import label
from game.shared.widgets.panel import draw_rounded

BUBBLE_FILL = (255, 252, 244)
BUBBLE_INK = (60, 36, 18)
SPEAKER_INK = (176, 96, 60)
TEXT_SIZE = 17
WRAP = 280                  # px of text per line before it wraps
PAD = 14                    # px between the text and the bubble's edge
LINE = 24                   # px from one line of text to the next
TAIL = 16                   # px the tail reaches below the bubble
POP_SECONDS = 0.2           # popping in: 0, past full size to 1.1, then 1
FADE_SECONDS = 0.3

# The emote sheet, 3 x 2, in this order.
EMOTES = ("heart", "exclaim", "dots", "hungry", "note", "sweat")
EMOTE_HEIGHT = 44
EMOTE_SECONDS = 1.5

_textures = {}


def _pop(age):
    """0 up past full size to 1.1, then back to 1, over POP_SECONDS."""
    t = min(age / POP_SECONDS, 1.0)
    return 1.1 * t / 0.7 if t < 0.7 else 1.1 - 0.1 * (t - 0.7) / 0.3


def _fade(age, life, seconds):
    return max(0.0, min(1.0, (life - age) / seconds))


class SpeechBubble:
    """A rounded white bubble with a tail, typing out one short line. With
    a speaker, the name sits at the top (for lines heard from the table
    while a panel is open)."""

    REVEAL_SPEED = 30.0     # characters a second
    BLIP_EVERY = 2          # every other letter blips, as in the dialogue box

    def __init__(self, text, speaker=None, voice=None, seconds=2.5):
        self.text = text
        self.speaker = speaker
        self.voice = voice
        self.life = seconds + len(text) / self.REVEAL_SPEED
        self.age = 0.0
        self.revealed = 0.0
        self._spoken = 0
        self._letters = 0
        self._lines = None          # (start, end) of each wrapped line, once laid out
        self._texts = []
        self._name = None
        self.size = (0.0, 0.0)

    @property
    def done(self):
        return self.age >= self.life

    def update(self, dt):
        self.age += dt
        self.revealed = min(len(self.text), self.revealed + self.REVEAL_SPEED * dt)
        reached = int(self.revealed)
        for char in self.text[self._spoken:reached]:
            if char.isalpha():
                self._letters += 1
                if self.voice is not None and self._letters % self.BLIP_EVERY == 1:
                    self.voice.blip(char)
        self._spoken = max(self._spoken, reached)

    def _layout(self):
        """Wrap the whole line once, so words do not jump about as it types."""
        probe = label("", 0, 0, BUBBLE_INK, TEXT_SIZE, bold=False)
        lines, start, end = [], None, None
        offset = 0
        for word in self.text.split(" "):
            word_start, word_end = offset, offset + len(word)
            offset = word_end + 1
            if start is None:
                start, end = word_start, word_end
                continue
            probe.text = self.text[start:word_end]
            if probe.content_width > WRAP:
                lines.append((start, end))
                start = word_start
            end = word_end
        if start is not None:
            lines.append((start, end))
        widths = []
        for line_start, line_end in lines:
            probe.text = self.text[line_start:line_end]
            widths.append(probe.content_width)
        self._lines = lines
        self._texts = [label("", 0, 0, BUBBLE_INK, TEXT_SIZE, bold=False, anchor_y="top")
                       for _ in lines]
        width = max(widths or [0])
        height = len(lines) * LINE
        if self.speaker:
            self._name = label(self.speaker, 0, 0, SPEAKER_INK, 15, anchor_y="top")
            width = max(width, self._name.content_width)
            height += LINE - 4
        self.size = (width + 2 * PAD, height + 2 * PAD - 6)

    def draw(self, x, y):
        """The bubble with the tip of its tail on (x, y)."""
        if self._lines is None:
            self._layout()
        scale = _pop(self.age)
        alpha = int(255 * _fade(self.age, self.life, FADE_SECONDS))
        width, height = self.size[0] * scale, self.size[1] * scale
        left, bottom = x - width / 2, y + TAIL * scale
        right, top = left + width, bottom + height
        draw_rounded(left - 3, bottom - 3, right + 3, top + 3, 13, (*BUBBLE_INK, alpha))
        arcade.draw_triangle_filled(x - 12 * scale, bottom + 1, x + 6 * scale, bottom + 1,
                                    x - 8 * scale, y - 3, (*BUBBLE_INK, alpha))
        draw_rounded(left, bottom, right, top, 10, (*BUBBLE_FILL, alpha))
        arcade.draw_triangle_filled(x - 9 * scale, bottom + 2, x + 3 * scale, bottom + 2,
                                    x - 7 * scale, y + 1, (*BUBBLE_FILL, alpha))
        if scale < 0.98:
            return              # the words come in once it has popped up
        row_top = top - PAD + 4
        if self._name is not None:
            self._name.x, self._name.y = left + PAD, row_top
            self._name.color = (*SPEAKER_INK, alpha)
            self._name.draw()
            row_top -= LINE - 4
        reached = int(self.revealed)
        for (start, end), text in zip(self._lines, self._texts):
            text.text = self.text[start:min(end, reached)] if reached > start else ""
            text.x, text.y = left + PAD, row_top
            text.color = (*BUBBLE_INK, alpha)
            text.draw()
            row_top -= LINE


def emote_texture(kind):
    """One emote from the 3 x 2 sheet, trimmed and scaled; a black box with
    its name while the sheet is missing."""
    if kind not in _textures:
        if art.exists("emotes"):
            sheet = Image.open(art.path("emotes")).convert("RGBA")
            index = EMOTES.index(kind)
            cell_w, cell_h = sheet.width // 3, sheet.height // 2
            left, top = (index % 3) * cell_w, (index // 3) * cell_h
            image = sheet.crop((left, top, left + cell_w, top + cell_h))
            box = image.getchannel("A").getbbox()
            image = image.crop(box) if box else image
            width = max(1, round(image.width * EMOTE_HEIGHT / image.height))
            image = image.resize((width, EMOTE_HEIGHT), Image.NEAREST)
        else:
            art._report_missing("emotes")
            image = art.stand_in_image(kind, (EMOTE_HEIGHT, EMOTE_HEIGHT))
        _textures[kind] = arcade.Texture(image, hash=f"kitchen-emote-{kind}")
    return _textures[kind]


class Emote:
    """An emote popping up over a head, drifting up a little, then fading."""

    RISE = 8                # px it drifts up over its life

    def __init__(self, kind):
        if kind not in EMOTES:
            raise ValueError(f"no emote called {kind!r}")
        self.kind = kind
        self.age = 0.0
        self.life = EMOTE_SECONDS

    @property
    def done(self):
        return self.age >= self.life

    def update(self, dt):
        self.age += dt

    def draw(self, x, y):
        """The emote standing on (x, y)."""
        texture = emote_texture(self.kind)
        scale = _pop(self.age)
        rise = self.RISE * self.age / self.life
        width, height = texture.width * scale, texture.height * scale
        alpha = int(255 * _fade(self.age, self.life, 0.4))
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y + rise + height / 2, width, height),
                                 alpha=alpha, pixelated=True)
