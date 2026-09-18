"""
Player movement controls - WASD to walk, SPACE to hop, Q to toggle the rod.

Pulled out of run.py so this input scheme can be dropped into a different
scene, or handed to someone else's project, without dragging the rest of
the game along with it. Anything that can walk(dx, dy, dt), jump() and
carry a rod can be driven by a PlayerControls - see FishingScene in run.py
for the reference wiring.

Usage:
    controls = PlayerControls()

    def on_key_press(self, key, modifiers):
        action = controls.on_key_press(key)
        if action == JUMP:
            self.fisherman.jump()
        elif action == ROD:
            self._toggle_rod()

    def on_key_release(self, key, modifiers):
        controls.on_key_release(key)

    def on_update(self, dt):
        dx, dy = controls.direction
        self.fisherman.walk(dx, dy, dt, can_stand=self._can_stand)
"""

import arcade

# WASD and nothing else. +y is up, the way Arcade's coordinates run.
WALK_KEYS = {
    arcade.key.W: (0, 1),
    arcade.key.S: (0, -1),
    arcade.key.A: (-1, 0),
    arcade.key.D: (1, 0),
}
JUMP_KEY = arcade.key.SPACE
ROD_KEY = arcade.key.Q       # take the rod out, or put it away again

# What on_key_press() hands back for the two keys that are not movement.
JUMP = "jump"
ROD = "rod"


class PlayerControls:
    """Tracks which walk keys are currently held, and turns a SPACE or Q
    press into a named action for the caller to act on.

    Held-key bookkeeping lives here rather than as a bare set on the scene,
    because summing several keys at once - W+D reading as one north-east
    input instead of whichever was pressed last - is a detail belonging to
    the controls, not to whatever they end up driving."""

    def __init__(self, walk_keys=WALK_KEYS, jump_key=JUMP_KEY, rod_key=ROD_KEY):
        self.walk_keys = walk_keys
        self.jump_key = jump_key
        self.rod_key = rod_key
        self.held_keys = set()

    def on_key_press(self, key):
        """Feed a key press in. Returns JUMP or ROD if that is what it was;
        a walk key is added to what is held down and returns None, and so
        does any key this controller does not know about."""
        if key in self.walk_keys:
            self.held_keys.add(key)
            return None
        if key == self.jump_key:
            return JUMP
        if key == self.rod_key:
            return ROD
        return None

    def on_key_release(self, key):
        self.held_keys.discard(key)

    def clear(self):
        """Drop everything held down - for handing keyboard focus to a
        message box, or anywhere else a key held from before should not
        carry over."""
        self.held_keys.clear()

    @property
    def direction(self):
        """Sum of the directions currently held down, so W+D reads as one
        north-east input instead of the last key pressed winning."""
        dx = dy = 0
        for key in self.held_keys:
            key_x, key_y = self.walk_keys[key]
            dx += key_x
            dy += key_y
        return dx, dy
