"""The player in the kitchen: the shared character, drawn half as large again.

The shared art is sized for the islands, about 86 px tall. Next to the
kitchen's counters and table that reads as child-sized, so the kitchen draws
the same frames at 1.5x.
"""

import arcade

from game.shared.player.character import DirectionalCharacter


class _ScaledPose:
    """A shared Pose seen at another scale: the same frames, with every
    measurement multiplied."""

    __slots__ = ("_pose", "boot_offset", "foot_drop", "shadow_width", "rod_anchor")

    def __init__(self, pose, scale):
        self._pose = pose
        self.boot_offset = pose.boot_offset * scale
        self.foot_drop = pose.foot_drop * scale
        self.shadow_width = pose.shadow_width * scale
        self.rod_anchor = (pose.rod_anchor[0] * scale, pose.rod_anchor[1] * scale)

    @property
    def frames(self):
        return self._pose.frames

    def texture(self, step):
        return self._pose.texture(step)


class KitchenCharacter(DirectionalCharacter):
    """DirectionalCharacter drawn at SCALE.

    Draw its SpriteList with pixelated=True so the pixel art stays crisp."""

    SCALE = 1.5
    # A little quicker than on the islands, so crossing the room does not
    # drag. The bob and the hop grow with the sprite.
    WALK_SPEED = DirectionalCharacter.WALK_SPEED * 1.25
    IDLE_BOB = DirectionalCharacter.IDLE_BOB * SCALE
    STEP_BOB = DirectionalCharacter.STEP_BOB * SCALE
    HOP_HEIGHT = DirectionalCharacter.HOP_HEIGHT * SCALE
    SHADOW_COLOUR = (40, 24, 14)    # warm, for a wooden floor

    def __init__(self, art, x, y, facing="south"):
        super().__init__(art, x, y, facing)
        self.scale = self.SCALE

    @property
    def current(self):
        """The shared class's pose, seen at SCALE.

        Built once per pose and kept, keyed by the pose itself. Poses live as
        long as the character art does."""
        pose = super().current
        cache = self.__dict__.setdefault("_scaled_poses", {})
        scaled = cache.get(pose)
        if scaled is None:
            scaled = cache[pose] = _ScaledPose(pose, self.SCALE)
        return scaled

    def draw_shadow(self):
        """The shared shadow, scaled, in a warm brown that suits the
        floorboards."""
        self.draw_dust()
        x, y = self.feet
        height = max(self.center_y - self.base_y, 0.0)
        close = 1.0 - min(height / (self.HOP_HEIGHT * 1.6), 0.55)
        arcade.draw_ellipse_filled(x, y + 3 * self.SCALE,
                                   self.current.shadow_width * close,
                                   12 * self.SCALE * close,
                                   (*self.SHADOW_COLOUR, int(85 * close)))
