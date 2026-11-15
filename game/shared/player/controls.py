"""
Player movement controls - WASD to walk (Shift held with them to run), SPACE
to hop, Q to toggle the rod, E to interact with whatever is in front of him.

Kept as its own module so this input scheme can be dropped into any scene that
needs player movement, without dragging the rest of a scene's own logic
along with it. Anything that can walk(dx, dy, dt), jump() and carry a rod
can be driven by a PlayerControls.

Shared by exploration scenes; menu views use their own navigation input.

E is the odd one out, and the reason this class has an update(dt) at all.
The other two action keys are instants - SPACE hops, Q swaps what is in his
hands - and a press is the whole of what the scene needs to know. Talking
to somebody is a hold, so the scene needs to know not just that E is down
but for how long, and the only place that can be counted honestly is a
per-frame tick: key presses arrive when the player acts, frames arrive on a
clock, and a progress ring has to fill on the clock.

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
        controls.update(dt)              # counts up interact_seconds
        dx, dy = controls.direction
        self.fisherman.walk(dx, dy, dt, can_stand=self._can_stand,
                            running=controls.running)
"""

import arcade

# WASD and nothing else. +y is up, the way Arcade's coordinates run.
WALK_KEYS = {
    arcade.key.W: (0, 1),
    arcade.key.S: (0, -1),
    arcade.key.A: (-1, 0),
    arcade.key.D: (1, 0),
}
# Tab or I opens the ingredient checklist, M the archipelago map (the map
# binding was pending in the Scene 1 requirements; M is advertised in the
# scene footers). Both are instants, like the hop.
CHECKLIST_KEYS = (arcade.key.TAB, arcade.key.I)
MAP_KEY = arcade.key.M
JUMP_KEY = arcade.key.SPACE
ROD_KEY = arcade.key.Q       # take the rod out, or put it away again
INTERACT_KEY = arcade.key.E  # held down to talk to whatever is in reach
# Either Shift, held with the walk keys, runs. Held, like the walk keys, so
# kept track of the same way: down from its press until its release, and
# dropped with them by clear().
RUN_KEYS = (arcade.key.LSHIFT, arcade.key.RSHIFT)

# What on_key_press() hands back for the keys that are not movement.
JUMP = "jump"
ROD = "rod"
INTERACT = "interact"
CHECKLIST = "checklist"
MAP = "map"


class PlayerControls:
    """Tracks which walk keys are currently held, how long the interact key
    has been held, and turns a SPACE, Q or E press into a named action for
    the caller to act on.

    Held-key bookkeeping lives here rather than as a bare set on the scene,
    because summing several keys at once - W+D reading as one north-east
    input instead of whichever was pressed last - is a detail belonging to
    the controls, not to whatever they end up driving. The interact timer is
    here for the same reason: how long a key has been down is a property of
    the keyboard, not of the thing being talked to."""

    def __init__(self, walk_keys=WALK_KEYS, jump_key=JUMP_KEY, rod_key=ROD_KEY,
                 interact_key=INTERACT_KEY, run_keys=RUN_KEYS):
        self.walk_keys = walk_keys
        self.jump_key = jump_key
        self.rod_key = rod_key
        self.interact_key = interact_key
        self.run_keys = run_keys
        self.held_keys = set()
        self.run_held = set()
        self.interact_held = False
        self.interact_seconds = 0.0

    def on_key_press(self, key):
        """Feed a key press in. Returns JUMP, ROD or INTERACT if that is what
        it was; a walk key is added to what is held down and returns None,
        and so does any key this controller does not know about.

        E returns INTERACT on the press as well as starting the hold clock,
        so a scene is free to react to the tap - dialogue advances on a tap,
        conversations start on a hold, and both are the same key."""
        if key in self.walk_keys:
            self.held_keys.add(key)
            return None
        if key in self.run_keys:
            self.run_held.add(key)
            return None
        if key in CHECKLIST_KEYS:
            return CHECKLIST
        if key == MAP_KEY:
            return MAP
        if key == self.jump_key:
            return JUMP
        if key == self.rod_key:
            return ROD
        if key == self.interact_key:
            # Guarded, because a key repeat or a second press without a
            # release in between must not restart a hold already in progress.
            if not self.interact_held:
                self.interact_held = True
                self.interact_seconds = 0.0
            return INTERACT
        return None

    def on_key_release(self, key):
        self.held_keys.discard(key)
        self.run_held.discard(key)
        if key == self.interact_key:
            self.interact_held = False
            self.interact_seconds = 0.0

    def update(self, dt):
        """Count up how long E has been held. Called once a frame by the
        scene, before it reads interact_seconds."""
        if self.interact_held:
            self.interact_seconds += dt
        else:
            self.interact_seconds = 0.0

    def clear(self):
        """Drop everything held down - for handing keyboard focus to a
        message box, or anywhere else a key held from before should not
        carry over.

        The interact hold goes with it, and that matters more than the walk
        keys do: the hold that opened a conversation is still physically
        down when the first line appears, and left running it would complete
        again the instant the conversation closed."""
        self.held_keys.clear()
        self.run_held.clear()
        self.interact_held = False
        self.interact_seconds = 0.0

    @property
    def running(self):
        """Whether a Shift key is held: walking, the player runs. Handed to
        DirectionalCharacter.walk() along with the direction."""
        return bool(self.run_held)

    @property
    def direction(self) -> tuple[int, int]:
        """Sum of the directions currently held down, so W+D reads as one
        north-east input instead of the last key pressed winning."""
        dx = dy = 0
        for key in self.held_keys:
            key_x, key_y = self.walk_keys[key]
            dx += key_x
            dy += key_y
        return dx, dy
