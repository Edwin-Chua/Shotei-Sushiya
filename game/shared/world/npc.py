"""
Standing entities and characters the player can interact with.

A shared, reusable base class for any non-player character (NPC) across all
scenes: the Postman in Scene 1, Captain Hook on the dock in Scene 2, the
Barn Keeper in Scene 3, or the Parents in Scene 4.

Core responsibilities:
  - `feet`: ground anchor point (x, y) where the boots rest.
  - `footprint`: collision box subtracted from walkable area so the player
    cannot walk through them.
  - `in_range(x, y)`: proximity detection for interaction prompts.
  - `label_point`: coordinate where floating interaction prompts hang.
  - `update(dt)`: subtle idle breathing.
  - `draw_shadow()`: contact drop shadow pinned to the ground.
  - `draw()`: sprite rendering via Arcade 3 SpriteList.
"""

import math

import arcade

from game.shared.art import make_sprite


class NPC:
    """A generic interactable character or entity standing on the ground."""

    INTERACT_RADIUS = 150
    BOB_HEIGHT = 1.5
    BOB_SPEED = 1.6

    def __init__(self, x, y, name, voice, lines, texture,
                 interact_radius=INTERACT_RADIUS,
                 foot_width=None, foot_behind=None, foot_ahead=None):
        self.x = float(x)
        self.y = float(y)
        self.name = name
        self.voice = voice
        self.lines = list(lines)
        self.texture = texture
        self.interact_radius = interact_radius

        # Default footprint scales automatically from texture if not specified
        self.foot_width = float(foot_width if foot_width is not None else texture.width * 0.7)
        self.foot_behind = float(foot_behind if foot_behind is not None else texture.height * 0.1)
        self.foot_ahead = float(foot_ahead if foot_ahead is not None else texture.height * 0.15)

        # Ground anchoring: place base on feet, sprite extends upwards
        self.base_y = self.y + self.texture.height / 2
        self.sprite = make_sprite(self.texture, self.x, self.base_y)

        self.sprites = arcade.SpriteList()
        self.sprites.append(self.sprite)
        self.bob_phase = 0.0

    @property
    def feet(self):
        """Ground contact point (x, y)."""
        return (self.x, self.y)

    @property
    def footprint(self):
        """Bounding box (left, bottom, right, top) of ground occupied."""
        half = self.foot_width / 2
        return (self.x - half, self.y - self.foot_behind,
                self.x + half, self.y + self.foot_ahead)

    def blocks(self, x, y):
        """Returns True if (x, y) falls inside this NPC's footprint."""
        left, bottom, right, top = self.footprint
        return left <= x <= right and bottom <= y <= top

    def distance_to(self, x, y):
        return math.hypot(x - self.x, y - self.y)

    def in_range(self, x, y):
        """Whether a point (e.g. player's feet) is close enough to interact."""
        return self.distance_to(x, y) <= self.interact_radius

    @property
    def label_point(self):
        """Anchor point where the interaction prompt floats above the head."""
        return (self.x, self.y + self.texture.height + 25)

    def update(self, dt):
        """Subtle idle breathing animation."""
        self.bob_phase += dt * self.BOB_SPEED
        self.sprite.center_y = self.base_y + math.sin(self.bob_phase) * self.BOB_HEIGHT

    def draw_shadow(self):
        """Soft grounded contact shadow."""
        arcade.draw_ellipse_filled(
            self.x, self.y + 4,
            self.foot_width * 0.9, 18,
            (30, 45, 55, 90)
        )

    def draw(self):
        self.sprites.draw()
