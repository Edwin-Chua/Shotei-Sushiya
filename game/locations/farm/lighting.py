"""Farm-specific soft daylight, reusing the existing sunbeam renderer."""

import math

import arcade
from PIL import Image, ImageFilter

from game.locations.restaurant.lighting import Sunbeams


class FarmSunRays(Sunbeams):
    BEAM_STRENGTHS = (1.15, .70, .95, .55, .80)
    BEAM_COLOUR = (255, 239, 197)
    GLOW_COLOUR = (255, 226, 174)

    def __init__(self):
        super().__init__(strength=.80, speed=.35)
        self.wash = self.dust = self.clouds = False
        self.beam = self._soft_texture(self.beam, self.BEAM_COLOUR, 'farm-soft-sunbeam')
        self.glow = self._soft_texture(self.glow, self.GLOW_COLOUR, 'farm-soft-sunglow')

    @staticmethod
    def _soft_texture(texture, colour, name):
        image = Image.new('RGBA', texture.image.size, (*colour, 0))
        image.putalpha(texture.image.getchannel('A').filter(ImageFilter.GaussianBlur(3)))
        return arcade.Texture(image, hash=name)

    def _beam_state(self, index):
        x, angle, width, length, light = super()._beam_state(index)
        # Different strengths and independent slow breathing prevent a flat wash.
        pulse = .86 + .14 * math.sin(self.t * (.18 + index * .025) + index * 1.7)
        light *= self.BEAM_STRENGTHS[index] * pulse
        return x, angle, width * 1.2, length, light
