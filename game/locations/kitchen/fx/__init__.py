"""The kitchen's effects, behind one switch (F5).

Two particle layers: `world` is drawn over the room and moves with the
camera; `screen` is drawn over panels and banners. Plus screen shake, a
hit freeze and pop-up text. With effects switched off nothing new is made
and nothing shakes or freezes, but the game plays exactly the same.
"""

from game.locations.kitchen.fx.juice import HitStop, PopTexts, Shake
from game.locations.kitchen.fx.particles import ParticleSystem


class KitchenFX:
    def __init__(self):
        self.enabled = True
        self.world = ParticleSystem()
        self.screen = ParticleSystem()
        self.shake = Shake()
        self.hitstop = HitStop()
        self.pops = PopTexts()

    def toggle(self):
        self.enabled = not self.enabled
        self.world.active = self.screen.active = self.enabled
        if not self.enabled:
            self.world.clear()
            self.screen.clear()
            self.pops.clear()
            self.shake.left = self.hitstop.left = 0.0
        return self.enabled

    # -- things that happen -----------------------------------------------------
    def pop(self, text, x, y, colour=(250, 238, 210)):
        if self.enabled:
            self.pops.add(text, x, y, colour)

    def shake_screen(self, strength, seconds=0.15):
        if self.enabled:
            self.shake.start(strength, seconds)

    def freeze(self, seconds):
        if self.enabled:
            self.hitstop.freeze(seconds)

    @property
    def offset(self):
        return self.shake.offset if self.enabled else (0.0, 0.0)

    # -- every frame ----------------------------------------------------------------
    def update(self, dt):
        """Move everything on. Returns the dt the gameplay should use, which
        is 0 during a hit freeze."""
        game_dt = self.hitstop.advance(dt) if self.enabled else dt
        self.shake.update(dt)
        self.world.update(game_dt)
        self.screen.update(game_dt)
        self.pops.update(dt)
        return game_dt

    def draw_world(self):
        self.world.draw()

    def draw_screen(self):
        self.screen.draw()
        self.pops.draw()
