"""
Bounded, time-based particle fields for scene special effects.

Two small reusable pieces, both driven purely by elapsed time (dt) so they
run at the same speed at any frame rate and freeze with the scene when it is
paused (the scene simply stops calling update()):

  ParticleField - round, fading motes: water splashes, waterfall mist,
                  paper sparkles. Each particle has a fixed lifetime and the
                  field has a hard cap, so an emitter left running for an hour
                  cannot grow without bound - once the cap is reached new
                  particles are dropped rather than queued.
  RippleField   - expanding, fading rings laid flat on the water: a boat's
                  wake, the ripples round a dock.

Coordinates are Arcade canvas coordinates (y counted UP), the same ones the
characters and NPCs use.

Scene 1 uses these for S1-V01 .. S1-V03 and S1-V06 (docs/Scene1_Req.md).
Scene-owned fields should be clear()ed when the scene is left.
"""

import math
import random

import arcade


class ParticleField:
    """A capped pool of short-lived circular particles."""

    __slots__ = ("max_count", "items")

    def __init__(self, max_count=160):
        self.max_count = int(max_count)
        # Each item: [x, y, vx, vy, age, life, size, grow, gravity, colour, soft]
        self.items = []

    def __len__(self):
        return len(self.items)

    def emit(self, x, y, vx, vy, life, size, colour, *, grow=0.0, gravity=0.0,
             soft=False):
        """Add one particle. Returns False (and does nothing) if the field is
        full.

        `grow` is the fraction of its size a particle gains over its life.
        `gravity` is a downward acceleration in pixels/s^2. `soft` fades a
        particle in and out (mist) instead of only out (splashes, sparkles)."""
        if len(self.items) >= self.max_count:
            return False
        self.items.append([x, y, vx, vy, 0.0, max(life, 0.05), size, grow,
                           gravity, colour, soft])
        return True

    def burst(self, x, y, count, speed, life, size, colour, *, spread=math.tau,
              direction=math.pi / 2, gravity=0.0, soft=False, grow=0.0):
        """`count` particles leaving (x, y) in a fan around `direction`."""
        for _ in range(count):
            angle = direction + random.uniform(-spread / 2, spread / 2)
            velocity = speed * random.uniform(0.4, 1.0)
            self.emit(x, y, math.cos(angle) * velocity,
                      math.sin(angle) * velocity,
                      life * random.uniform(0.7, 1.1),
                      size * random.uniform(0.6, 1.2), colour,
                      gravity=gravity, soft=soft, grow=grow)

    def update(self, dt):
        alive = []
        for p in self.items:
            p[4] += dt
            if p[4] >= p[5]:
                continue
            p[3] -= p[8] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            alive.append(p)
        self.items = alive

    def clear(self):
        self.items = []

    def draw(self):
        for x, y, _vx, _vy, age, life, size, grow, _g, colour, soft in self.items:
            fraction = age / life
            fade = math.sin(math.pi * fraction) if soft else 1.0 - fraction
            base = colour[3] if len(colour) > 3 else 255
            alpha = int(max(0.0, min(1.0, fade)) * base)
            if alpha <= 0:
                continue
            arcade.draw_circle_filled(x, y, size * (1.0 + grow * fraction),
                                      (colour[0], colour[1], colour[2], alpha))


class RippleField:
    """Expanding elliptical rings on the water (an ellipse, not a circle,
    because the view is top-down with a slight tilt)."""

    __slots__ = ("max_count", "items")

    SQUASH = 0.42   # ring height as a fraction of its width

    def __init__(self, max_count=40):
        self.max_count = int(max_count)
        # Each item: [x, y, age, life, max_radius, colour, width]
        self.items = []

    def __len__(self):
        return len(self.items)

    def add(self, x, y, life=1.6, max_radius=70, colour=(240, 252, 255, 170),
            width=3):
        if len(self.items) >= self.max_count:
            return False
        self.items.append([x, y, 0.0, life, max_radius, colour, width])
        return True

    def update(self, dt):
        alive = []
        for r in self.items:
            r[2] += dt
            if r[2] < r[3]:
                alive.append(r)
        self.items = alive

    def clear(self):
        self.items = []

    def draw(self):
        for x, y, age, life, max_radius, colour, width in self.items:
            fraction = age / life
            radius = max_radius * (0.15 + 0.85 * fraction)
            alpha = int(colour[3] * (1.0 - fraction) ** 1.5)
            if alpha <= 0:
                continue
            arcade.draw_ellipse_outline(x, y, radius * 2, radius * 2 * self.SQUASH,
                                        (colour[0], colour[1], colour[2], alpha),
                                        width)
