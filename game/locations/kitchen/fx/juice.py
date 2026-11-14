"""Game feel: screen shake, a short freeze on big hits, and pop-up text."""

import math

from game.locations.kitchen.panel import draw_label


class Shake:
    """A shake that dies away. `offset` is added to the camera."""

    def __init__(self):
        self.strength = 0.0
        self.left = 0.0
        self.duration = 1.0
        self.time = 0.0

    def start(self, strength, seconds):
        # A weaker shake never cuts a stronger one short.
        if strength >= self.amplitude:
            self.strength, self.left, self.duration = strength, seconds, seconds

    @property
    def amplitude(self):
        return self.strength * (self.left / self.duration) if self.left > 0 else 0.0

    def update(self, dt):
        self.time += dt
        self.left = max(0.0, self.left - dt)

    @property
    def offset(self):
        size = self.amplitude
        return (size * math.sin(self.time * 90.0), size * math.cos(self.time * 71.0))


class HitStop:
    """A freeze of a few hundredths of a second that makes a hit land."""

    def __init__(self):
        self.left = 0.0
        self.enabled = True     # off during rhythm steps, which must not lose time

    def freeze(self, seconds):
        if self.enabled:
            self.left = max(self.left, seconds)

    def advance(self, dt):
        """The dt the game should use this frame: none while frozen."""
        if self.left > 0:
            self.left -= dt
            return 0.0
        return dt


class PopTexts:
    """Words that pop up, rise and fade: "Perfect!", "Oops!"."""

    LIFE = 0.9
    RISE = 40

    def __init__(self):
        self.items = []     # [text, x, y, colour, age]

    def add(self, text, x, y, colour):
        self.items.append([text, x, y, colour, 0.0])

    def update(self, dt):
        for item in self.items:
            item[4] += dt
        self.items = [item for item in self.items if item[4] < self.LIFE]

    def draw(self):
        for text, x, y, colour, age in self.items:
            t = age / self.LIFE
            # Pops up past full size, then settles back.
            if t < 0.15:
                grow = 0.6 + 0.55 * (t / 0.15)
            else:
                grow = 1.15 - 0.15 * min((t - 0.15) / 0.15, 1.0)
            alpha = 255 if t < 0.6 else int(255 * (1.0 - t) / 0.4)
            rise = self.RISE * (1.0 - (1.0 - t) ** 2)
            draw_label(text, x + 2, y + rise - 2, (40, 24, 12, alpha), int(30 * grow))
            draw_label(text, x, y + rise, (*colour[:3], alpha), int(30 * grow))

    def clear(self):
        self.items = []
