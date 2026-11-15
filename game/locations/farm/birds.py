"""Frequent small flocks, using three-frame bird sheets when supplied."""

import math
import random
from functools import lru_cache

import arcade
import numpy as np
from PIL import Image

from game.app.constants import SCREEN_WIDTH, ITEMS_DIR, AUDIO_DIR
from game.shared.art import border_seed, flood_from
from game.shared.audio import SoundEffect, sound_scaled


@lru_cache(maxsize=6)
def _load_sheet(path, modified):
    with Image.open(path) as source:
        image = source.convert('RGBA')
    # The references contain three equally spaced horizontal animation cells.
    cells = [image.crop((round(i*image.width/3), 0,
                         round((i+1)*image.width/3), image.height)) for i in range(3)]
    for i, cell in enumerate(cells):
        if cell.getchannel('A').getextrema()[0] == 255:
            pixels = np.array(cell)
            black = pixels[..., :3].max(axis=2) < 22
            background = flood_from(black, border_seed(black.shape))
            pixels[..., 3][background] = 0
            cells[i] = Image.fromarray(pixels)
    bounds = [cell.getchannel('A').point(lambda a:255 if a>=32 else 0).getbbox() for cell in cells]
    if not all(bounds):
        return None
    box = (min(b[0] for b in bounds), min(b[1] for b in bounds),
           max(b[2] for b in bounds), max(b[3] for b in bounds))
    # One shared crop preserves the body's position while its wings move.
    cells = [cell.crop(box) for cell in cells]
    return {direction: [arcade.Texture(cell if direction > 0 else
                           cell.transpose(Image.Transpose.FLIP_LEFT_RIGHT),
                           hash=f'farm-bird-{path.name}-{modified}-{direction}-{i}')
                        for i, cell in enumerate(cells)] for direction in (-1, 1)}


class DistantBirds:
    SPEED = 145.0
    WAIT_RANGE = (4.0, 8.0)
    FRAME_SECONDS = .13
    HEIGHT = 34
    CALL_VOLUME = 100
    CALL_SECONDS = 2.5
    SHEET_DIR = ITEMS_DIR / 'animal' / 'birds'
    COLOUR = (49, 62, 67, 195)

    def __init__(self):
        self.elapsed = 0.0
        self.wait = 1.5
        self.flock = []
        self.direction = 1
        self.random = random.Random(47)
        self.call_pending = False
        self.bird_sound = SoundEffect(str(AUDIO_DIR / 'bird.mp3'), sound_scaled(self.CALL_VOLUME))
        self.art = []
        for name in ('brown.png', 'pink.png', 'white.png'):
            path = self.SHEET_DIR / name
            if path.is_file():
                frames = _load_sheet(path, path.stat().st_mtime_ns)
                if frames:
                    self.art.append(frames)

    def update(self, dt):
        self.elapsed += dt
        if not self.flock:
            self.wait -= dt
            if self.wait > 0:
                return
            self.direction *= -1
            start = -50 if self.direction > 0 else SCREEN_WIDTH + 50
            height = self.random.uniform(340, 950)
            self.flock = [[start - i * self.random.uniform(38, 65) * self.direction,
                           height + self.random.uniform(-30, 30), self.random.uniform(0, math.tau)]
                          for i in range(self.random.choice((1, 2, 3)))]
            self.call_pending = True
        for bird in self.flock:
            bird[0] += self.direction * self.SPEED * dt
        if self.call_pending and any(0 <= bird[0] <= SCREEN_WIDTH for bird in self.flock):
            self.bird_sound.volume = sound_scaled(self.CALL_VOLUME)
            self.bird_sound.play(stop_after=self.CALL_SECONDS)
            self.call_pending = False
        if all(x > SCREEN_WIDTH + 70 if self.direction > 0 else x < -70
               for x, _, _ in self.flock):
            self.flock = []
            self.wait = self.random.uniform(*self.WAIT_RANGE)

    def draw(self):
        for index, (x, height, phase) in enumerate(self.flock):
            y = height + math.sin(self.elapsed * .65 + phase) * 12
            if self.art:
                frames = self.art[index % len(self.art)][self.direction]
                frame = (0, 1, 2, 1)[int(self.elapsed/self.FRAME_SECONDS + phase) % 4]
                texture = frames[frame]
                width = texture.width * self.HEIGHT / texture.height
                arcade.draw_texture_rect(texture, arcade.XYWH(x, y, width, self.HEIGHT),
                                         pixelated=True)
                continue
            lift = math.sin(self.elapsed * 5.5 + phase) * 4
            wing = 7 + math.sin(phase) * 1.5
            for side in (-1, 1):
                arcade.draw_line(x, y, x + side * wing * .5, y + lift + 2,
                                 self.COLOUR, 1.8)
                arcade.draw_line(x + side * wing * .5, y + lift + 2,
                                 x + side * wing, y + lift, self.COLOUR, 1.5)
