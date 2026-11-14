"""Shader effects drawn over the finished picture.

1. The room is drawn into an off-screen image (`world_fbo`).
2. A small, soft copy of it is made (`small_fbo`, 1/8 size). Glow and blur
   are read from that, which keeps them cheap.
3. The WORLD shader puts the room into the frame image (`frame_fbo`). It
   blurs it behind an open panel, adds glow to bright spots, colour-grades
   it for the time of day, adds any light pools (none until the lanterns
   are lit at night) and darkens the edges.
   Panels, banners and their effects are then drawn on top, unblurred and
   ungraded.
4. The FINAL shader puts the frame on screen, wobbling it inside the
   heat-haze regions, over the stoves and the pans.

If the graphics card cannot build any of this, `available` becomes False
and the scene draws the old way, with simple stand-ins for the lights and
the evening tint.
"""

import math

import arcade
from arcade.gl import geometry
from PIL import Image

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH

MAX_HEAT = 8
MAX_LIGHTS = 16
SMALL_SIZE = (SCREEN_WIDTH // 8, SCREEN_HEIGHT // 8)

VERTEX = """
#version 330
in vec2 in_vert;
in vec2 in_uv;
out vec2 v_uv;
void main() {
    gl_Position = vec4(in_vert, 0.0, 1.0);
    v_uv = in_uv;
}
"""

# The small copy: four soft samples averaged into each small pixel.
SMALL = """
#version 330
uniform sampler2D scene;
uniform vec2 texel;
in vec2 v_uv;
out vec4 fragColor;
void main() {
    vec3 sum = texture(scene, v_uv + texel * vec2(-2.0, -2.0)).rgb
             + texture(scene, v_uv + texel * vec2( 2.0, -2.0)).rgb
             + texture(scene, v_uv + texel * vec2(-2.0,  2.0)).rgb
             + texture(scene, v_uv + texel * vec2( 2.0,  2.0)).rgb;
    fragColor = vec4(sum * 0.25, 1.0);
}
"""

WORLD = """
#version 330
uniform sampler2D scene;
uniform sampler2D small;
uniform vec2 small_texel;
uniform vec3 tint;
uniform float brightness;
uniform float vignette;
uniform float bloom;
uniform float threshold;
uniform float blur;
uniform float aspect;
uniform int light_count;
uniform vec4 lights[16];          // x, y (0-1), radius (in screen heights), strength
uniform vec3 light_colours[16];
in vec2 v_uv;
out vec4 fragColor;
void main() {
    vec3 colour = texture(scene, v_uv).rgb;

    // A small blur of the small copy: the soft picture, and its bright bits.
    vec3 soft = vec3(0.0);
    vec3 glow = vec3(0.0);
    float total = 0.0;
    for (int x = -1; x <= 1; x++) {
        for (int y = -1; y <= 1; y++) {
            float w = (x == 0 && y == 0) ? 4.0 : ((x == 0 || y == 0) ? 2.0 : 1.0);
            vec3 s = texture(small, v_uv + vec2(float(x), float(y)) * small_texel * 1.5).rgb;
            soft += s * w;
            glow += max(s - vec3(threshold), vec3(0.0)) * w;
            total += w;
        }
    }
    colour = mix(colour, soft / total, blur);
    colour += glow / total * bloom;

    colour *= tint * brightness;

    for (int i = 0; i < light_count; i++) {
        vec2 d = (v_uv - lights[i].xy) * vec2(aspect, 1.0);
        float fall = clamp(1.0 - length(d) / lights[i].z, 0.0, 1.0);
        colour += light_colours[i] * fall * fall * lights[i].w;
    }

    vec2 centre = (v_uv - 0.5) * vec2(aspect, 1.0);
    colour *= 1.0 - vignette * smoothstep(0.45, 1.05, length(centre));
    fragColor = vec4(colour, 1.0);
}
"""

FINAL = """
#version 330
uniform sampler2D frame;
uniform float time;
uniform vec2 texel;
uniform int heat_count;
uniform vec4 heat[8];             // left, bottom, right, top (0-1)
uniform float heat_strength[8];
in vec2 v_uv;
out vec4 fragColor;
void main() {
    vec2 uv = v_uv;
    for (int i = 0; i < heat_count; i++) {
        vec4 r = heat[i];
        if (v_uv.x > r.x && v_uv.x < r.z && v_uv.y > r.y && v_uv.y < r.w) {
            vec2 local = (v_uv - r.xy) / (r.zw - r.xy);
            // Strongest in the middle, nothing at the edges; fades towards the top.
            float edge = smoothstep(0.0, 0.2, local.x) * (1.0 - smoothstep(0.8, 1.0, local.x))
                       * smoothstep(0.0, 0.15, local.y) * (1.0 - smoothstep(0.5, 1.0, local.y));
            // Ripples that travel upwards, like air over a flame.
            float wave = sin(v_uv.y * 180.0 - time * 9.0)
                       + 0.5 * sin(v_uv.y * 310.0 - time * 13.0 + v_uv.x * 50.0);
            uv.x += wave * heat_strength[i] * edge * texel.x * 4.0;
            uv.y += sin(v_uv.x * 140.0 + time * 6.0) * heat_strength[i] * edge * texel.y * 2.0;
        }
    }
    fragColor = vec4(texture(frame, uv).rgb, 1.0);
}
"""


def _flat(items, width, count):
    """`count` tuples of `width` numbers as one flat tuple, padded with 0s."""
    values = [float(v) for item in items[:count] for v in item]
    return tuple(values + [0.0] * (width * count - len(values)))


class PostProcessor:
    def __init__(self, window):
        self.window = window
        self.available = None       # unknown until first used
        self.enabled = True         # F6
        self.time = 0.0
        # Set by the scene and the stations every frame:
        self.heat = []              # (left, bottom, width, height, strength), canvas px
        self.lights = []            # (x, y, radius px, strength, (r, g, b) 0-1), canvas px
        self.tint = (1.0, 0.97, 0.92)   # warm afternoon
        self.brightness = 1.0
        self.vignette = 0.18
        self.bloom = 0.25
        self.threshold = 0.72
        self.blur = 0.0
        self._flash = 0.0
        self._flash_decay = 1.0
        self._glow_sprites = None

    # -- setting up --------------------------------------------------------------
    def _setup(self):
        ctx = self.window.ctx
        linear = (ctx.LINEAR, ctx.LINEAR)
        self.world_texture = ctx.texture((SCREEN_WIDTH, SCREEN_HEIGHT), components=4, filter=linear)
        self.world_fbo = ctx.framebuffer(color_attachments=[self.world_texture])
        self.small_texture = ctx.texture(SMALL_SIZE, components=4, filter=linear)
        self.small_fbo = ctx.framebuffer(color_attachments=[self.small_texture])
        self.frame_texture = ctx.texture((SCREEN_WIDTH, SCREEN_HEIGHT), components=4, filter=linear)
        self.frame_fbo = ctx.framebuffer(color_attachments=[self.frame_texture])
        self.quad = geometry.quad_2d_fs()
        self.small_program = ctx.program(vertex_shader=VERTEX, fragment_shader=SMALL)
        self.world_program = ctx.program(vertex_shader=VERTEX, fragment_shader=WORLD)
        self.final_program = ctx.program(vertex_shader=VERTEX, fragment_shader=FINAL)

    @property
    def active(self):
        """Whether to draw through the shaders this frame."""
        if not self.enabled:
            return False
        if self.available is None:
            try:
                self._setup()
                self.available = True
            except Exception as error:
                print(f"kitchen shaders unavailable ({error}) - drawing without them.")
                self.available = False
        return self.available

    # -- every frame -----------------------------------------------------------------
    def flash(self, amount, seconds):
        """A burst of extra glow that fades over `seconds`."""
        self._flash = max(self._flash, amount)
        self._flash_decay = amount / max(seconds, 0.01)

    def update(self, dt):
        self.time += dt
        self._flash = max(0.0, self._flash - self._flash_decay * dt)

    def make_small_copy(self):
        """Step 2. Call after the room is drawn into world_fbo."""
        with self.small_fbo.activate():
            self.world_texture.use(0)
            program = self.small_program
            program.set_uniform_safe("scene", 0)
            program.set_uniform_safe("texel", (1.0 / SCREEN_WIDTH, 1.0 / SCREEN_HEIGHT))
            self.quad.render(program)

    def draw_world(self):
        """Step 3. Draws the finished room into the bound frame_fbo."""
        self.world_texture.use(0)
        self.small_texture.use(1)
        p = self.world_program
        p.set_uniform_safe("scene", 0)
        p.set_uniform_safe("small", 1)
        p.set_uniform_safe("small_texel", (1.0 / SMALL_SIZE[0], 1.0 / SMALL_SIZE[1]))
        p.set_uniform_safe("tint", tuple(self.tint))
        p.set_uniform_safe("brightness", self.brightness)
        p.set_uniform_safe("vignette", self.vignette)
        p.set_uniform_safe("bloom", self.bloom + self._flash)
        p.set_uniform_safe("threshold", self.threshold)
        p.set_uniform_safe("blur", self.blur)
        p.set_uniform_safe("aspect", SCREEN_WIDTH / SCREEN_HEIGHT)
        lights = [(x / SCREEN_WIDTH, y / SCREEN_HEIGHT, radius / SCREEN_HEIGHT, strength)
                  for x, y, radius, strength, _colour in self.lights[:MAX_LIGHTS]]
        colours = [colour for *_rest, colour in self.lights[:MAX_LIGHTS]]
        p.set_uniform_safe("light_count", len(lights))
        p.set_uniform_safe("lights", _flat(lights, 4, MAX_LIGHTS))
        p.set_uniform_safe("light_colours", _flat(colours, 3, MAX_LIGHTS))
        self.quad.render(p)

    def draw_final(self):
        """Step 4. Draws the frame into the active viewport (the canvas)."""
        self.frame_texture.use(0)
        p = self.final_program
        p.set_uniform_safe("frame", 0)
        p.set_uniform_safe("time", self.time)
        p.set_uniform_safe("texel", (1.0 / SCREEN_WIDTH, 1.0 / SCREEN_HEIGHT))
        rects = [(left / SCREEN_WIDTH, bottom / SCREEN_HEIGHT,
                  (left + width) / SCREEN_WIDTH, (bottom + height) / SCREEN_HEIGHT)
                 for left, bottom, width, height, _strength in self.heat[:MAX_HEAT]]
        strengths = [(strength,) for *_rest, strength in self.heat[:MAX_HEAT]]
        p.set_uniform_safe("heat_count", len(rects))
        p.set_uniform_safe("heat", _flat(rects, 4, MAX_HEAT))
        p.set_uniform_safe("heat_strength", _flat(strengths, 1, MAX_HEAT))
        self.quad.render(p)

    # -- without shaders ---------------------------------------------------------------
    def draw_stand_ins(self):
        """Lights as soft additive glows and the evening as a dark wash. Call
        with the canvas camera active, after the room is drawn."""
        if self.brightness < 0.98:
            shade = int(255 * min(0.75, 1.0 - self.brightness))
            colour = tuple(int(40 * c) for c in self.tint)
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (*colour, shade))
        if not self.lights:
            return
        sprites = self._glow_list()
        for sprite, (x, y, radius, strength, colour) in zip(sprites, self.lights[:MAX_LIGHTS]):
            sprite.position = (x, y)
            sprite.width = sprite.height = radius * 2
            sprite.color = (*(int(255 * c) for c in colour), int(255 * min(1.0, strength * 2)))
            sprite.visible = True
        for sprite in sprites[len(self.lights):]:
            sprite.visible = False
        sprites.draw(blend_function=self.window.ctx.BLEND_ADDITIVE)

    def _glow_list(self):
        if self._glow_sprites is None:
            size = 128
            image = Image.new("RGBA", (size, size))
            pixels = image.load()
            for y in range(size):
                for x in range(size):
                    d = math.hypot(x - size / 2 + 0.5, y - size / 2 + 0.5) / (size / 2)
                    fall = max(0.0, 1.0 - d) ** 2
                    pixels[x, y] = (255, 255, 255, int(255 * fall))
            texture = arcade.Texture(image, hash="kitchen-light-glow")
            self._glow_sprites = arcade.SpriteList()
            for _ in range(MAX_LIGHTS):
                self._glow_sprites.append(arcade.Sprite(texture))
        return self._glow_sprites
