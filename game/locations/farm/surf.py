"""Broken shoreline foam and gentle sea wavelets, without grid-shaped bands."""

import math
import random
from functools import lru_cache

import arcade
import numpy as np
from PIL import Image, ImageFilter

from game.app.constants import SCREEN_WIDTH, SCREEN_HEIGHT
from game.shared.art import border_seed, flood_from, grow_by


@lru_cache(maxsize=1)
def _shore_frames(path):
    from game.locations.farm.backdrop import FarmBackdrop
    image = FarmBackdrop._cover_crop(path).resize((960, 540), Image.Resampling.BILINEAR)
    pixels = np.asarray(image).astype(np.int16)
    r, g, b = pixels[..., 0], pixels[..., 1], pixels[..., 2]
    water = (b > r + 45) & (g > r + 35) & (b > g - 25)
    ocean = flood_from(water, border_seed(water.shape))
    # Only bright foam already painted beside actual ocean seeds the surf.
    # The dark blue tile lines cannot seed waves, so no diamonds appear.
    foam = (r > 185) & (g > 215) & (b > 215) & grow_by(ocean, 3)
    distance = np.full(ocean.shape, 100, dtype=np.float32)
    reached = foam.copy()
    for step in range(21):
        distance[reached & (distance == 100)] = step
        reached = grow_by(reached, 1)
    yy, xx = np.indices(ocean.shape)
    breakup = .45 + .55 * (np.sin(xx * .043 + yy * .057) ** 2)
    frames = []
    for index in range(18):
        phase = index / 18
        centre = (1 - phase) * 16 + 1
        crest = np.exp(-((distance - centre) / 1.9) ** 2)
        fade = math.sin(math.pi * phase) ** .7
        alpha = np.clip(crest * breakup * fade * 90 * ocean, 0, 255).astype(np.uint8)
        mask = Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(.65))
        rgba = Image.new('RGBA', image.size, (227, 250, 247, 0))
        rgba.putalpha(mask)
        frames.append(arcade.Texture(rgba, hash=f'farm-new-surf-{index}'))
    return frames, ocean, distance


@lru_cache(maxsize=1)
def _ocean_frames(path):
    _, ocean, distance = _shore_frames(path)
    mask = Image.fromarray(((ocean & (distance > 4)) * 255).astype(np.uint8))
    keep = np.asarray(mask.resize((480, 270), Image.Resampling.NEAREST)) / 255
    shore_fade = np.asarray(Image.fromarray(np.clip(distance / 16, 0, 1)).resize(
        (480, 270), Image.Resampling.BILINEAR))
    yy, xx = np.indices(keep.shape, dtype=np.float32)
    rng = random.Random(82)
    patches = [(rng.uniform(0, 480), rng.uniform(0, 270),
                rng.uniform(4, 9), rng.uniform(.6, 1.1), rng.random() * math.tau)
               for _ in range(70)]
    frames = []
    for index in range(48):
        phase = index / 48 * math.tau
        # Transparent glints preserve the original painted ocean lines.
        light = np.zeros(keep.shape, dtype=np.float32)
        for x, y, width, height, offset in patches:
            strength = max(0, math.sin(phase + offset)) ** 2
            drift = math.sin(phase + offset) * 1.5
            light += np.exp(-((xx-x-drift)/width)**2 - ((yy-y)/height)**2) * 14 * strength
        pixels = np.zeros((270, 480, 4), dtype=np.uint8)
        pixels[..., :3] = (198, 237, 234)
        pixels[..., 3] = np.clip(light * keep * shore_fade * 2, 0, 45).astype(np.uint8)
        rgba = Image.fromarray(pixels)
        frames.append(arcade.Texture(rgba, hash=f'farm-ocean-shimmer-{index}'))
    return frames


class FarmSurf:
    CYCLE_SECONDS = 3.6

    def __init__(self, backdrop):
        self.frames, ocean, distance = _shore_frames(backdrop.path)
        self.elapsed = 0.0
        self.sprites = arcade.SpriteList()
        sprite = arcade.Sprite(self.frames[0])
        sprite.position = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        sprite.width, sprite.height = SCREEN_WIDTH, SCREEN_HEIGHT
        self.sprites.append(sprite)
        self.water_frames = _ocean_frames(backdrop.path)
        self.water = arcade.SpriteList()
        surface = arcade.Sprite(self.water_frames[0])
        surface.position = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        surface.width, surface.height = SCREEN_WIDTH, SCREEN_HEIGHT
        self.water.append(surface)
        rng = random.Random(31)
        self.wavelets = []
        for _ in range(1600):
            x, y = rng.randrange(15, 945), rng.randrange(15, 525)
            if ocean[y, x] and distance[y, x] > 20:
                self.wavelets.append((x * 2, SCREEN_HEIGHT - y * 2, rng.random() * math.tau))
                if len(self.wavelets) == 36:
                    break

    def update(self, dt):
        self.elapsed += dt
        frame = int(self.elapsed / self.CYCLE_SECONDS * len(self.frames)) % len(self.frames)
        self.sprites[0].texture = self.frames[frame]
        water_frame = int(self.elapsed / 6 * len(self.water_frames)) % len(self.water_frames)
        self.water[0].texture = self.water_frames[water_frame]

    def draw(self):
        self.water.draw()
        self.sprites.draw()
        for x, y, phase in self.wavelets:
            swell = max(0, math.sin(self.elapsed * 1.1 + phase))
            if swell < .1:
                continue
            dx = math.sin(self.elapsed * .3 + phase) * 6
            yy = y + math.sin(self.elapsed * .45 + phase) * 3
            width = (14 + (math.sin(phase) + 1) * 6) * (.8 + swell * .2)
            arcade.draw_arc_outline(x + dx, yy, width, 4, (190, 228, 229, round(52 * swell)),
                                    195, 345, 1, num_segments=10)
