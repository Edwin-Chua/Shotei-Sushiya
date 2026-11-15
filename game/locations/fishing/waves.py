"""Sea waves, half one: swells out at sea.

Swells that surface somewhere out at sea, run with the current for a few
seconds and sink again. Everything lives in one SpriteList, so the whole
effect costs a single draw call however many crests are running.

The other half of the sea's movement - foam rolling up onto the sand - is the
shared Backdrop's job, because it needs to know where the shoreline is and
this does not.

Sized for the 1920x1080 canvas: the painting is drawn 1.74x bigger than on
the prototype's 960x620 window, so the crests are cut at 5 pixels a grid
pixel rather than 3 and drift 1.74x as fast - the same swell, measured
against the same painted squiggles it is copying.
"""

import math
import random

import arcade

from game.shared.art import build_texture, make_sprite

CREST_SCALE = 5


def texture_wave_crest(length):
    """One short white swell, three pixels tall, drawn by walking a sine
    along its length. The island's own artwork paints squiggles exactly like
    these into its water, so a moving one sits in the sea as if it had
    always been there - and generating it beats hand-typing a grid per size,
    since the only difference between the sizes is how long the wave is."""
    rows = [["."] * length for _ in range(3)]
    for x in range(length):
        rows[1 - round(math.sin(x / length * math.tau * 1.5))][x] = "W"
    return build_texture(f"wave_crest_{length}_x{CREST_SCALE}",
                         ["".join(row) for row in rows],
                         {"W": (245, 253, 255, 255)}, scale=CREST_SCALE)


class WaveCrests:
    COUNT = 36                   # the prototype's 30, for the wider view
    LIFETIME = (2.0, 4.5)        # seconds from surfacing to gone
    DRIFT = (24.0, 52.0)         # canvas pixels per second
    CURRENT = math.radians(6)    # which way the swell runs, off due east
    SPREAD = math.radians(26)    # how far one crest may wander off it
    # Drawn as generated: fully opaque, the same solid white as the squiggles
    # painted into the sea. Only its first and last FADE seconds rise out of
    # the water and sink back, so a crest never blinks on or off.
    FULL_ALPHA = 255
    FADE = 0.3

    SURFACE_TRIES = 12           # goes at finding open water for a whole crest

    def __init__(self, sea_point, is_sea=None):
        self.sea_point = sea_point   # called for somewhere to surface
        # And asked whether a point is open water, so a crest never runs
        # over the jetty, the pier, a boat or the beach: it surfaces only
        # where all of it is on the sea, and sinks where it would leave it.
        self.is_sea = is_sea or (lambda x, y: True)
        self.textures = [texture_wave_crest(length) for length in (10, 14, 18)]
        self.sprites = arcade.SpriteList()
        for _ in range(self.COUNT):
            crest = make_sprite(self.textures[0], 0, 0)
            self.sprites.append(crest)
            # Start each one part-way through its life, or every crest would
            # swell and fade together like a heartbeat.
            self._surface(crest, phase=random.random())

    def _on_sea(self, crest, x, y):
        """Whether all of `crest` would be on open water at (x, y): both its
        ends and its middle."""
        half = crest.width / 2
        return all(self.is_sea(x + along, y) for along in (-half, 0.0, half))

    def _surface(self, crest, phase=0.0):
        crest.texture = random.choice(self.textures)
        for _ in range(self.SURFACE_TRIES):
            crest.center_x, crest.center_y = self.sea_point()
            if self._on_sea(crest, crest.center_x, crest.center_y):
                break
        heading = self.CURRENT + random.uniform(-self.SPREAD, self.SPREAD)
        speed = random.uniform(*self.DRIFT)
        crest.drift_x = math.cos(heading) * speed
        crest.drift_y = math.sin(heading) * speed
        crest.life = random.uniform(*self.LIFETIME)
        crest.age = phase * crest.life

    def update(self, dt):
        for crest in self.sprites:
            crest.age += dt
            if crest.age >= crest.life:
                self._surface(crest)
                continue
            x = crest.center_x + crest.drift_x * dt
            y = crest.center_y + crest.drift_y * dt
            if self._on_sea(crest, x, y):
                crest.center_x, crest.center_y = x, y
            else:
                # Up against the jetty, a boat or the shore: it stops there
                # and sinks, rather than running on over the boards or sand.
                crest.drift_x = crest.drift_y = 0.0
                crest.age = max(crest.age, crest.life - self.FADE)
            # Solid for its whole life but the very ends, where it rises out
            # of the water and sinks back.
            ramp = min(1.0, crest.age / self.FADE, (crest.life - crest.age) / self.FADE)
            crest.alpha = max(0, int(self.FULL_ALPHA * ramp))

    def draw(self):
        self.sprites.draw()
