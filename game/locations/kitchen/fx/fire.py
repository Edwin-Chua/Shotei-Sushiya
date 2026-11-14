"""The fire simulation (fire.py) drawn as chunky pixels.

The grid is turned into a small image after every simulation step, and that
image is written straight into the texture atlas, so the same texture just
changes from frame to frame.
"""

import arcade
from PIL import Image

from game.locations.kitchen.fire import FireGrid


class PixelFire:
    STEP = 1 / 30       # simulation ticks per second, whatever the frame rate

    def __init__(self, width=80, height=22, pixel=4, burns=None):
        self.grid = FireGrid(width, height, burns)
        self.pixel = pixel
        self.timer = 0.0
        self.texture = arcade.Texture(Image.new("RGBA", (width, height)),
                                      hash=f"kitchen-fire-{id(self)}")
        self._changed = True

    @property
    def size(self):
        return self.grid.width * self.pixel, self.grid.height * self.pixel

    def update(self, dt, strength):
        """Tick the fire with the gas at `strength` (0-1)."""
        self.grid.strength = strength
        self.timer = min(self.timer + dt, 0.2)      # never a burst of catch-up ticks
        while self.timer >= self.STEP:
            self.timer -= self.STEP
            self.grid.step()
            self._changed = True

    def draw(self, centre_x, bottom):
        width, height = self.size
        if self._changed:
            atlas = arcade.get_window().ctx.default_atlas
            atlas.add(self.texture)
            self.texture.image = Image.frombytes("RGBA", (self.grid.width, self.grid.height),
                                                 self.grid.rgba())
            atlas.update_texture_image(self.texture)
            self._changed = False
        arcade.draw_texture_rect(self.texture,
                                 arcade.LBWH(centre_x - width / 2, bottom, width, height),
                                 pixelated=True)
