"""Flowing highlights, impact foam and mist over the farm's painted falls."""

import math
import random

import arcade
from PIL import Image

from game.app.constants import FARM_BACKGROUND, SCREEN_WIDTH, SCREEN_HEIGHT
from game.shared.particles import ParticleField


class FarmWaterfalls:
    # Centre lines traced on the 1672 x 941 source painting (image y down).
    # Each entry: lip, middle, landing, half-width of the flowing water.
    FALLS = (((1353, 112), (1349, 138), (1347, 169), 9),
             ((1457, 291), (1468, 312), (1477, 338), 10))
    FOAM_BASES = ((1347, 174), (1485, 344))
    REFERENCE_SIZE = (1672, 941)
    FLOW_SPEED = 1.6
    MIST_RATE = 12
    MAX_MIST = 48

    def __init__(self):
        with Image.open(FARM_BACKGROUND) as image:
            width, height = image.size
        self.scale = max(SCREEN_WIDTH / width, SCREEN_HEIGHT / height)
        self.offset = ((round(width * self.scale) - SCREEN_WIDTH) // 2,
                       (round(height * self.scale) - SCREEN_HEIGHT) // 2)
        self.source_scale = (width / self.REFERENCE_SIZE[0], height / self.REFERENCE_SIZE[1])
        self.elapsed = 0.0
        self.owed = 0.0
        self.mist = ParticleField(max_count=self.MAX_MIST)

    def point(self, x, y):
        return (x * self.source_scale[0] * self.scale - self.offset[0],
                SCREEN_HEIGHT - (y * self.source_scale[1] * self.scale - self.offset[1]))

    @staticmethod
    def along(fall, t, lane=0):
        """Quadratic centre line follows the bend of the painted water."""
        a, b, c, width = fall
        u = 1 - t
        return (u*u*a[0] + 2*u*t*b[0] + t*t*c[0] + lane * width,
                u*u*a[1] + 2*u*t*b[1] + t*t*c[1])

    def update(self, dt):
        self.elapsed += dt
        self.mist.update(dt)
        self.owed += min(dt, .2) * self.MIST_RATE
        while self.owed >= 1:
            self.owed -= 1
            for base in self.FOAM_BASES:
                x, y = self.point(*base)
                self.mist.emit(x + random.uniform(-13, 13), y,
                               random.uniform(-10, 10), random.uniform(8, 20),
                               random.uniform(.4, .85), random.uniform(1.3, 2.5),
                               (218, 250, 255, 100), soft=True, grow=1.5)

    def draw(self):
        for index, fall in enumerate(self.FALLS):
            for lane in range(7):
                t = (self.elapsed * self.FLOW_SPEED + lane * .153 + index * .31) % 1
                start = self.point(*self.along(fall, t, (lane - 3) / 4))
                end = self.point(*self.along(fall, min(1, t + .16), (lane - 3) / 4))
                alpha = round(110 * math.sin(math.pi * t))
                arcade.draw_line(*start, *end, (226, 253, 255, alpha), 2)
            x, y = self.point(*self.FOAM_BASES[index])
            for ring in range(3):
                phase = (self.elapsed * .9 + ring / 3) % 1
                width = (14 + phase * (32 if index else 42)) * self.scale
                arcade.draw_ellipse_outline(x, y - phase * 5, width, width * .3,
                                            (227, 253, 255, round(130 * (1-phase))), 1.5)
        self.mist.draw()
