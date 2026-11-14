"""Pixel particles: steam, smoke, sparks, rice grains and the rest.

Each particle is a sprite with simple physics: velocity, gravity, drag, a
push from the wind, and an optional floor to bounce on. Its position snaps
to the pixel grid, so the effect looks like part of the pixel art rather
than a smooth blob on top of it.
"""

import math
import random
from dataclasses import dataclass

import arcade

from game.locations.kitchen.fx.textures import particle_texture


@dataclass(frozen=True)
class Preset:
    """How one kind of particle looks and moves. Angles are in degrees,
    90 is straight up; speeds in canvas px per second."""

    frames: tuple                 # particle art names
    animate: bool = True          # play the frames over its life, else pick one
    life: tuple = (0.6, 1.0)      # seconds, random between
    speed: tuple = (20, 60)
    angle: float = 90
    spread: float = 30            # either side of `angle`
    gravity: float = 0            # px/s^2 pulling down (negative floats up)
    drag: float = 0               # share of speed lost per second
    wind: float = 0               # how much the wind pushes it, 0-1
    fade: str = "out"             # "out" fades away, "inout" fades in then out
    opacity: float = 1.0
    tint: tuple = (255, 255, 255)
    pixel: int = 3                # canvas px per art pixel
    additive: bool = False        # glow: brightens what is under it
    bounce: float = 0.0           # how much it bounces off the floor
    count: int = 10               # a burst's size unless told otherwise
    jitter: float = 4             # random start offset, px


class Particle(arcade.Sprite):
    def __init__(self, preset, x, y, floor, tint):
        textures = [particle_texture(name, preset.pixel) for name in preset.frames]
        if not preset.animate:
            textures = [random.choice(textures)]
        super().__init__(textures[0])
        self.preset = preset
        self.frames = textures
        self.px = x + random.uniform(-preset.jitter, preset.jitter)
        self.py = y + random.uniform(-preset.jitter, preset.jitter)
        heading = math.radians(preset.angle + random.uniform(-preset.spread, preset.spread))
        speed = random.uniform(*preset.speed)
        self.vx = math.cos(heading) * speed
        self.vy = math.sin(heading) * speed
        self.life = random.uniform(*preset.life)
        self.age = 0.0
        self.floor = floor
        self.color = (*(tint or preset.tint), 0)
        self.advance(0.0, 0.0)

    def advance(self, dt, wind):
        """Move one frame. False once the particle has lived its life."""
        self.age += dt
        if self.age >= self.life:
            return False
        p = self.preset
        self.vy -= p.gravity * dt
        if p.drag:
            keep = max(0.0, 1.0 - p.drag * dt)
            self.vx *= keep
            self.vy *= keep
        self.px += (self.vx + wind * p.wind) * dt
        self.py += self.vy * dt
        if self.floor is not None and self.py < self.floor and self.vy < 0:
            self.py = self.floor
            self.vy = -self.vy * p.bounce
            self.vx *= 0.6

        t = self.age / self.life
        if len(self.frames) > 1:
            self.texture = self.frames[min(len(self.frames) - 1, int(t * len(self.frames)))]
        fade = math.sin(math.pi * t) if p.fade == "inout" else 1.0 - t
        self.alpha = int(255 * p.opacity * fade)
        self.center_x = round(self.px / p.pixel) * p.pixel
        self.center_y = round(self.py / p.pixel) * p.pixel
        return True


class Emitter:
    """A steady stream of one preset from a point that can move."""

    def __init__(self, system, preset, x, y, rate, floor=None, tint=None):
        self.system = system
        self.preset = preset
        self.x, self.y = x, y
        self.rate = rate            # particles per second
        self.floor = floor
        self.tint = tint
        self.stopped = False
        self._carry = 0.0

    def move(self, x, y):
        self.x, self.y = x, y

    def stop(self):
        self.stopped = True

    def update(self, dt):
        self._carry += self.rate * dt
        count = int(self._carry)
        self._carry -= count
        if count:
            self.system.burst(self.preset, self.x, self.y, count, self.floor, self.tint)


class ParticleSystem:
    """All the particles of one layer, drawn in one go."""

    CAP = 600    # past this, new particles are simply not made

    def __init__(self):
        self.normal = arcade.SpriteList()
        self.glowing = arcade.SpriteList()
        self.emitters = []
        self.wind = 0.0
        self.active = True          # False: nothing new is made

    def __len__(self):
        return len(self.normal) + len(self.glowing)

    def burst(self, preset, x, y, count=None, floor=None, tint=None):
        if not self.active:
            return
        for _ in range(preset.count if count is None else count):
            if len(self) >= self.CAP:
                return
            particle = Particle(preset, x, y, floor, tint)
            (self.glowing if preset.additive else self.normal).append(particle)

    def stream(self, preset, x, y, rate, floor=None, tint=None):
        emitter = Emitter(self, preset, x, y, rate, floor, tint)
        self.emitters.append(emitter)
        return emitter

    def gust(self, strength):
        """A puff of wind (px/s, + is right) that dies away over a second."""
        self.wind += strength

    def update(self, dt):
        self.wind *= math.exp(-2.5 * dt)
        self.emitters = [e for e in self.emitters if not e.stopped]
        for emitter in self.emitters:
            emitter.update(dt)
        for sprites in (self.normal, self.glowing):
            for particle in [p for p in sprites if not p.advance(dt, self.wind)]:
                particle.remove_from_sprite_lists()

    def draw(self):
        self.normal.draw(pixelated=True)
        if len(self.glowing):
            ctx = arcade.get_window().ctx
            self.glowing.draw(pixelated=True, blend_function=ctx.BLEND_ADDITIVE)

    def clear(self):
        self.normal.clear()
        self.glowing.clear()
        self.emitters = []
        self.wind = 0.0
