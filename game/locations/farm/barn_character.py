"""The player inside the barn: the shared character, drawn half as large again.

The shared art is sized for walking the farm and the islands at its normal
scale. Next to the barn's own hay stalls, fences and double doors that reads
as too small for the room, the same way game/locations/kitchen/character.py
found its own counters and table dwarfed the shared art at 1x - so this draws
the same frames at a larger scale, the same way the kitchen scene already
does for its own room.

`_ScaledPose` is duplicated here rather than imported from kitchen/character.py:
no location in this codebase reaches into another location's internals (the
kitchen scene does not import farm's code either), so each location that
needs its character enlarged grows its own small copy of the wrapper, the way
kitchen's own file does. It is not registered as a shared utility in
game/shared/player/ (checked character.py and art.py - neither exposes a
generic pose-scaling helper), so this follows the existing precedent of
duplicating it rather than inventing a new cross-location dependency.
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


class BarnCharacter(DirectionalCharacter):
    """DirectionalCharacter drawn at SCALE.

    Draw its SpriteList with pixelated=True so the pixel art stays crisp."""

    SCALE = 1.85  # bumped again from 1.5 ("can we make the character
                  # bigger?") - checked against the room's own furniture at
                  # the new size (see barn.py's wall-cut comments for the
                  # measurements that check): at 1.85 he still reads smaller
                  # than the Barn Keeper (HEIGHT=180 vs. the shared art's
                  # ~86px frame * 1.85 =~159px here), and the stalls' fence
                  # rails and hay piles he walks past are measured in
                  # WALK_AREA/LEFT_STALL/RIGHT_STALL independently of his own
                  # size, so growing him again does not need any of those
                  # rectangles to move.
    # A little quicker than on the islands, so crossing the room does not
    # drag. The bob and the hop grow with the sprite.
    WALK_SPEED = DirectionalCharacter.WALK_SPEED * 1.25
    IDLE_BOB = DirectionalCharacter.IDLE_BOB * SCALE
    STEP_BOB = DirectionalCharacter.STEP_BOB * SCALE
    HOP_HEIGHT = DirectionalCharacter.HOP_HEIGHT * SCALE
    SHADOW_COLOUR = (40, 24, 14)    # warm, for the barn's own wooden floor -
                                    # the same tone the kitchen's wood floor uses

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
        """The shared shadow, scaled, in a warm brown that suits the barn's
        floorboards."""
        self.draw_dust()
        x, y = self.feet
        height = max(self.center_y - self.base_y, 0.0)
        close = 1.0 - min(height / (self.HOP_HEIGHT * 1.6), 0.55)
        arcade.draw_ellipse_filled(x, y + 3 * self.SCALE,
                                   self.current.shadow_width * close,
                                   12 * self.SCALE * close,
                                   (*self.SHADOW_COLOUR, int(85 * close)))
