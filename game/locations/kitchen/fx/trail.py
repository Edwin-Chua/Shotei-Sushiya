"""The knife's slash: a glowing streak along the real path of a stroke.

The stroke's points from the last LIFE seconds are drawn as a tapering line
into a small picture a quarter of the panel's size, with Pillow, and that
picture is drawn four times bigger with crisp pixels and additive light. So
the streak is made of chunky pixels like the rest of the art, and the gaps
of a fast swipe are bridged by the lines between its points.
"""

import arcade
from PIL import Image, ImageDraw


class SlashTrail:
    LIFE = 0.35             # seconds a point of the stroke stays lit
    PIXEL = 4               # canvas px per trail pixel
    EDGE = (120, 220, 230)  # aqua
    CORE = (255, 255, 255)
    # Widest line, in trail pixels, while a point is fresh.
    EDGE_WIDTH = 4
    CORE_WIDTH = 2

    def __init__(self, area):
        left, bottom, right, top = area
        self.left, self.top = left, top
        self.cols = max(1, int((right - left) // self.PIXEL))
        self.rows = max(1, int((top - bottom) // self.PIXEL))
        self.points = []        # [x, y, age], oldest first
        self.texture = None
        self._changed = False

    def __bool__(self):
        return len(self.points) > 1

    def add(self, x, y):
        self.points.append([x, y, 0.0])
        self._changed = True

    def clear(self):
        self.points = []

    def update(self, dt):
        if not self.points:
            return
        for point in self.points:
            point[2] += dt
        self.points = [point for point in self.points if point[2] < self.LIFE]
        self._changed = True

    def _cell(self, x, y):
        return (x - self.left) / self.PIXEL, (self.top - y) / self.PIXEL

    def _render(self):
        image = Image.new("RGBA", (self.cols, self.rows), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        pairs = list(zip(self.points, self.points[1:]))
        # The aqua edge first, then the white core over it. Both thin out and
        # fade as the stroke ages, so the streak tapers away to its tail.
        for colour, widest in ((self.EDGE, self.EDGE_WIDTH), (self.CORE, self.CORE_WIDTH)):
            for (x0, y0, age), (x1, y1, _age) in pairs:
                life = 1.0 - age / self.LIFE
                draw.line([self._cell(x0, y0), self._cell(x1, y1)],
                          fill=(*colour, int(255 * life)), width=max(1, round(widest * life)))
        return image

    def draw(self):
        if not self:
            return
        ctx = arcade.get_window().ctx
        if self.texture is None:
            self.texture = arcade.Texture(Image.new("RGBA", (self.cols, self.rows)),
                                          hash=f"kitchen-trail-{id(self)}")
        if self._changed:
            ctx.default_atlas.add(self.texture)
            self.texture.image = self._render()
            ctx.default_atlas.update_texture_image(self.texture)
            self._changed = False
        width, height = self.cols * self.PIXEL, self.rows * self.PIXEL
        ctx.blend_func = ctx.BLEND_ADDITIVE
        try:
            arcade.draw_texture_rect(self.texture,
                                     arcade.LBWH(self.left, self.top - height, width, height),
                                     pixelated=True)
        finally:
            ctx.blend_func = ctx.BLEND_DEFAULT
