"""Flowing highlights, impact foam and mist over the farm's painted falls."""

import math
import random
from functools import lru_cache

import arcade
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from game.app.constants import FARM_BACKGROUND, SCREEN_WIDTH, SCREEN_HEIGHT
from game.shared.particles import ParticleField


@lru_cache(maxsize=1)
def _flow_frames():
    with Image.open(FARM_BACKGROUND) as source:
        source = source.convert('RGB').resize((1672, 941), Image.Resampling.NEAREST)
    shapes = (
        ((1325, 103, 1375, 188), ((1340, 112), (1366, 104), (1357, 162),
                                 (1367, 178), (1330, 179), (1338, 161))),
        ((1438, 278, 1507, 359), ((1447, 289), (1466, 282), (1479, 300),
                                 (1484, 326), (1501, 347), (1470, 349),
                                 (1458, 326), (1456, 306))))
    result = []
    for index, (box, polygon) in enumerate(shapes):
        cut = source.crop(box)
        pixels = np.asarray(cut).astype(np.int16)
        r, g, b = pixels[..., 0], pixels[..., 1], pixels[..., 2]
        water = ((b > r + 30) & (g > r + 20)) | ((r > 185) & (g > 215) & (b > 215))
        mask = Image.new('L', cut.size)
        ImageDraw.Draw(mask).polygon([(x-box[0], y-box[1]) for x,y in polygon], fill=255)
        keep = water * np.asarray(mask.filter(ImageFilter.GaussianBlur(.6))) / 255
        yy, xx = np.indices(water.shape)
        frames = []
        for frame in range(16):
            phase = frame / 16 * math.tau
            flow = .5 + .5 * np.sin(yy*.42 - phase*2 + np.sin(xx*.38)*1.5)
            streaks = .35 + .65 * np.sin(xx*.55 + np.sin(yy*.08)*.7)**2
            alpha = ((35 + flow**3 * streaks * 145) * keep).astype(np.uint8)
            rgba = Image.new('RGBA', cut.size, (218, 250, 255, 0))
            rgba.putalpha(Image.fromarray(alpha))
            frames.append(arcade.Texture(rgba, hash=f'farm-flowing-fall-{index}-{frame}'))
        result.append((box, frames))
    return result


class FarmWaterfalls:
    FOAM_BASES = ((1347, 174), (1485, 344))
    REFERENCE_SIZE = (1672, 941)
    MIST_RATE = 20
    MAX_MIST = 80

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
        self.flow_sprites = arcade.SpriteList()
        self.flow_frames = []
        for box, frames in _flow_frames():
            sprite = arcade.Sprite(frames[0])
            sprite.position = self.point((box[0]+box[2])/2, (box[1]+box[3])/2)
            sprite.width = (box[2]-box[0]) * self.source_scale[0] * self.scale
            sprite.height = (box[3]-box[1]) * self.source_scale[1] * self.scale
            self.flow_sprites.append(sprite)
            self.flow_frames.append(frames)

    def point(self, x, y):
        return (x * self.source_scale[0] * self.scale - self.offset[0],
                SCREEN_HEIGHT - (y * self.source_scale[1] * self.scale - self.offset[1]))

    def update(self, dt):
        self.elapsed += dt
        for i, (sprite, frames) in enumerate(zip(self.flow_sprites, self.flow_frames)):
            sprite.texture = frames[int(self.elapsed*13 + i*4) % len(frames)]
        self.mist.update(dt)
        self.owed += min(dt, .2) * self.MIST_RATE
        while self.owed >= 1:
            self.owed -= 1
            for base in self.FOAM_BASES:
                x, y = self.point(*base)
                self.mist.emit(x + random.uniform(-13, 13), y,
                               random.uniform(-15, 15), random.uniform(12, 28),
                               random.uniform(.45, .9), random.uniform(1.5, 3),
                               (228, 250, 255, 135), soft=True, grow=1.6)

    def draw(self):
        self.flow_sprites.draw(pixelated=True)
        for index in range(len(self.FOAM_BASES)):
            x, y = self.point(*self.FOAM_BASES[index])
            for ring in range(3):
                phase = (self.elapsed * .9 + ring / 3) % 1
                width = (14 + phase * (32 if index else 42)) * self.scale
                arcade.draw_arc_outline(x, y - phase * 5, width, width * .3,
                                         (235, 253, 255, round(170 * (1-phase))),
                                         185, 355, 2, num_segments=16)
        self.mist.draw()
