"""Scene 1's morning light: a warm wash and moving sunbeams.

The beams are soft light shafts slanting down from the top-left, where the
sun is. Each one sways, drifts sideways and brightens and dims on its own
rhythm; a slow cloud shadow passes over them one after another, and dust
motes float down inside them. They are added on top of the scene like real
light, so they brighten what is under them rather than covering it.

Tuned in dev/scene1_lab.py (strength 0.6, speed 4.0).
"""

import math
import random

import arcade
import numpy as np
from PIL import Image

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH

WARM = (255, 214, 150)          # the morning wash over the whole scene
WASH_ALPHA = 26
BEAM_COLOUR = (255, 236, 186)
GLOW_COLOUR = (255, 220, 160)   # the sun's corner
MOTE_COLOUR = (255, 246, 210)
ANGLE = 24.0                    # degrees the beams lean (top-left to bottom-right)
STRENGTH = 0.6                  # overall brightness
SPEED = 4.0                     # how fast the beams move
MOTES_PER_BEAM = 14

# (x where the beam's centre crosses the screen's middle, width, length,
#  sway phase, drift phase, brightening speed)
BEAMS = (
    (330, 170, 1500, 0.0, 1.3, 0.50),
    (640, 110, 1450, 2.1, 0.4, 0.70),
    (900, 210, 1550, 4.0, 2.7, 0.42),
    (1230, 130, 1400, 1.2, 3.9, 0.63),
    (1500, 90, 1350, 3.3, 5.1, 0.80),
)


def _rgba_texture(rgb, alpha, name):
    rgba = np.zeros(alpha.shape + (4,), np.uint8)
    rgba[..., :3] = rgb
    rgba[..., 3] = alpha
    return arcade.Texture(Image.fromarray(rgba), hash=name)


def _beam_texture():
    """A soft light shaft: bell-shaped across, fading out along its length."""
    width, height = 128, 512
    across = np.linspace(-1, 1, width)
    profile = np.cos(across * math.pi / 2) ** 2                 # soft edges
    along = np.linspace(0, 1, height)[:, None]
    fade = np.clip(1.15 - along, 0, 1) ** 1.6                   # bright top, fades down
    fade *= np.clip(along * 6, 0, 1)                            # no hard top edge
    return _rgba_texture(BEAM_COLOUR, (profile[None, :] * fade * 255).astype(np.uint8),
                         "scene1-sunbeam")


def _glow_texture():
    """A round warm glow, for the sun's corner."""
    size = 256
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    return _rgba_texture(GLOW_COLOUR, (np.clip(1 - d, 0, 1) ** 2.2 * 255).astype(np.uint8),
                         "scene1-sun-glow")


class _Mote:
    """A speck of dust drifting down inside one beam."""

    def __init__(self, beam):
        self.beam = beam
        self.reset(random.random())

    def reset(self, along=None):
        self.along = random.uniform(0.05, 0.85) if along is None else along * 0.85
        self.across = random.uniform(-0.35, 0.35)
        self.speed = random.uniform(0.010, 0.025)          # fraction of the beam a second
        self.size = random.uniform(1.5, 3.2)
        self.phase = random.uniform(0, math.tau)

    def update(self, dt):
        self.along += self.speed * dt
        self.across += math.sin(self.phase + self.along * 20) * 0.02 * dt
        if self.along > 0.9:
            self.reset(0.0)


class Sunbeams:
    """The wash, the sun's glow, the beams and their dust. Call update(dt)
    each frame and draw(ctx) after everything the light falls on."""

    def __init__(self, strength=STRENGTH, speed=SPEED):
        self.beam = _beam_texture()
        self.glow = _glow_texture()
        self.strength = strength
        self.speed = speed
        self.wash = True
        self.dust = True
        self.clouds = True
        self.t = 0.0                    # real time, for the dust twinkle
        self.clock = 0.0                # beam time, scaled by speed
        self.motes = [_Mote(i) for i in range(len(BEAMS)) for _ in range(MOTES_PER_BEAM)]

    def update(self, dt):
        self.t += dt
        self.clock += dt * self.speed
        for mote in self.motes:
            mote.update(dt * self.speed)

    def _beam_state(self, index):
        """Centre x, angle, width, length and brightness of one beam now."""
        x, width, length, sway, drift, breathe = BEAMS[index]
        t = self.clock
        x += math.sin(t * 0.11 + drift) * 70 + math.sin(t * 0.037 + drift * 2) * 40
        angle = ANGLE + math.sin(t * 0.17 + sway) * 3.5
        width *= 1 + 0.18 * math.sin(t * 0.23 + sway * 1.7)
        light = 0.62 + 0.38 * (0.5 + 0.5 * math.sin(t * breathe + sway))
        if self.clouds:
            # A cloud shadow sweeping left to right across the sun.
            cloud_x = (t * 55) % (SCREEN_WIDTH + 1400) - 700
            light *= 1 - 0.65 * math.exp(-((x - cloud_x) / 260) ** 2)
        return x, angle, width, length, light

    @staticmethod
    def _beam_point(x, angle, along, across, width, length):
        """A point in a beam, along 0 (top) .. 1 (bottom), across -0.5..0.5."""
        rad = math.radians(angle)
        dx, dy = math.sin(rad), -math.cos(rad)           # down the beam
        px, py = math.cos(rad), math.sin(rad)            # across the beam
        top_x = x - dx * length / 2
        top_y = SCREEN_HEIGHT / 2 - dy * length / 2
        return (top_x + dx * along * length + px * across * width,
                top_y + dy * along * length + py * across * width)

    def draw(self, ctx):
        if self.wash:
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                              (*WARM, WASH_ALPHA))
        # Light adds to what is under it, scaled by each pixel's transparency.
        ctx.blend_func = (ctx.SRC_ALPHA, ctx.ONE)
        try:
            pulse = 0.9 + 0.1 * math.sin(self.clock * 0.4)
            arcade.draw_texture_rect(self.glow, arcade.XYWH(80, SCREEN_HEIGHT + 40, 1400, 1100),
                                     alpha=int(min(255, 120 * self.strength * pulse)))
            states = [self._beam_state(i) for i in range(len(BEAMS))]
            for x, angle, width, length, light in states:
                alpha = int(min(255, 150 * light * self.strength))
                arcade.draw_texture_rect(self.beam, arcade.XYWH(x, SCREEN_HEIGHT / 2, width, length),
                                         angle=angle, alpha=alpha)
                # A narrower, brighter core makes the shaft read clearly.
                arcade.draw_texture_rect(self.beam, arcade.XYWH(x, SCREEN_HEIGHT / 2, width * 0.4,
                                                                length * 0.95),
                                         angle=angle, alpha=int(alpha * 0.55))
            if self.dust:
                for mote in self.motes:
                    x, angle, width, length, light = states[mote.beam]
                    mx, my = self._beam_point(x, angle, mote.along, mote.across, width, length)
                    twinkle = 0.5 + 0.5 * math.sin(self.t * 3.0 + mote.phase)
                    fade = min(1.0, mote.along * 6) * max(0.0, 1 - mote.along / 0.9)
                    alpha = int(200 * light * twinkle * fade * min(1.5, self.strength))
                    if alpha > 4:
                        arcade.draw_circle_filled(mx, my, mote.size, (*MOTE_COLOUR, alpha))
        finally:
            ctx.blend_func = ctx.BLEND_DEFAULT
