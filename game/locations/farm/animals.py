"""
Livestock that wanders a fenced area, animated, and solid while it does.

The hens and the rooster in Scene 3's coop pen, and whatever the barn keeper's
cattle turn out to need. Deliberately not an NPC subclass: game/shared/world/npc.py models
somebody who stands still, talks, and breathes on the spot, and its idle bob is
exactly the thing that makes a small sprite look like it is hovering. An animal
needs the opposite - to sit flat on the ground and move.

THE STATE MACHINE
-----------------
    IDLE  -> WALK        after a random pause
    WALK  -> STOP        on arriving, on being blocked, or on giving up
    STOP  -> PECK/CROW   sometimes; a brief settling beat first
    PECK  -> IDLE        when the one-shot clip finishes
    CROW  -> IDLE        likewise, rooster only

Every duration is drawn from a range and every bird seeds its own timers, so a
flock never falls into step. An animal is stationary for the whole of PECK and
CROW - a bird that walked while pecking would look like it was mowing.

WHAT IT REUSES
--------------
Nothing here draws the map or knows what a farm is. The scene supplies the pen,
the art and the ground test, so the animals are held to exactly the same
collision the player is: see FarmIslandScene._animal_can_stand.
"""

import math
import random

import arcade

from game.shared.animation import ActionSet

# The states, as plain strings so a debug overlay can print them.
IDLE = "idle"
WALK = "walk"
STOP = "stop"
PECK = "peck"
CROW = "crow"


class WanderingAnimal:
    """One animal, pacing about inside a rectangle."""

    # -- animation timings, seconds per frame ---------------------------------
    TIMINGS = {IDLE: 0.15, WALK: 0.12, PECK: 0.15, CROW: 0.15}

    # -- behaviour, all ranges so no two birds match -------------------------
    IDLE_SECONDS = (0.9, 3.6)      # standing about before setting off
    STOP_SECONDS = (0.25, 0.7)     # settling on arrival, before deciding
    WALK_SECONDS = (1.2, 3.2)      # longest one walk lasts, whatever the target
    PECK_CHANCE = 0.55             # chance of a peck after stopping
    SPECIAL_CHANCE = 0.0           # chance of the special action (rooster crow)
    SPECIAL_ACTION = None

    # How close counts as arrived, and how far a new target may be.
    ARRIVED = 3.0
    STEP_MIN = 40
    STEP_MAX = 150

    def __init__(self, actions, x, y, height, area, can_stand=None,
                 speed=30.0, name="animal"):
        """`x, y` is where it stands, in Arcade coordinates - its FEET, not the
        middle of the sprite. `area` is (left, bottom, right, top) in Arcade
        coordinates, the ground it is allowed on. `height` is how tall to draw
        it, in canvas pixels."""
        self.name = name
        self.actions = actions
        self.x = float(x)
        self.y = float(y)
        self.area = area
        self.can_stand = can_stand
        self.speed = float(speed)

        frame_w, frame_h = actions.frame_size()
        self.scale = height / frame_h if frame_h else 1.0
        self.drawn_width = frame_w * self.scale
        self.drawn_height = frame_h * self.scale

        # The ground it occupies. Measured off the BIRD, not the frame: the
        # frames are padded well wider than the animal so that a mirrored pose
        # lines up, and a footprint the width of the canvas would stop the
        # player a body away from the bird.
        self.foot_width = self.drawn_height * 0.52
        self.foot_behind = self.drawn_height * 0.08
        self.foot_ahead = self.drawn_height * 0.13

        self.facing = "right"
        self.state = IDLE
        self.anim = IDLE
        self.clip = self.actions.clip(IDLE, self.facing) or \
            self.actions.clip(WALK, self.facing)
        self.sprite = arcade.Sprite(scale=self.scale)
        self.sprite.texture = self.clip.texture if self.clip else None
        self.sprites = arcade.SpriteList()
        self.sprites.append(self.sprite)

        self.target = None
        self.walked = 0.0
        self.walk_limit = 0.0
        # Seeded per bird, so a flock created in one loop still scatters.
        self.timer = random.uniform(*self.IDLE_SECONDS)
        self._settle()

    # -- where it is ----------------------------------------------------------
    @property
    def _centre_y(self):
        """Sprite centre for feet on the ground: half the drawn height up.

        No bob is added anywhere. The sprite's bottom edge and the shadow are
        always on the same line, which is the whole trick to not floating."""
        return self.y + self.drawn_height / 2

    @property
    def feet(self):
        return (self.x, self.y)

    @property
    def walking(self):
        return self.state == WALK

    @property
    def footprint(self):
        return self.footprint_at(self.x, self.y)

    def footprint_at(self, x, y):
        """The footprint it WOULD have standing at a point.

        Needed because two animals of different sizes cannot be kept apart by
        asking whether one's feet land inside the other's box: the larger one
        can stop just short of that and still swallow the smaller one's feet in
        its own footprint. Comparing the two boxes is symmetric, so neither can
        end up inside the other."""
        half = self.foot_width / 2
        return (x - half, y - self.foot_behind,
                x + half, y + self.foot_ahead)

    def blocks(self, x, y):
        left, bottom, right, top = self.footprint
        return left <= x <= right and bottom <= y <= top

    # -- interaction range ----------------------------------------------------
    # Lifted up from Hen so a Rooster can be talked to as well as a Hen can
    # be collected from - the rooster has nothing to give, but the player
    # still needs a way to walk up and get told so (see farm_island.py's
    # cooldown/rooster dialogue). Mirrors NPC.in_range's shape, not its
    # implementation: an NPC's range is read off a fixed stand point, an
    # animal's off wherever it currently is.
    INTERACT_RADIUS = 70

    def distance_to(self, x, y):
        return math.hypot(x - self.x, y - self.y)

    def in_range(self, x, y):
        """Whether a point (the player's feet) is close enough to interact
        with this particular animal."""
        return self.distance_to(x, y) <= self.INTERACT_RADIUS

    @staticmethod
    def boxes_overlap(a, b):
        """Whether two (left, bottom, right, top) rectangles meet."""
        return (a[0] <= b[2] and a[2] >= b[0]
                and a[1] <= b[3] and a[3] >= b[1])

    # -- the state machine ----------------------------------------------------
    def _enter(self, state, action=None, loop=True):
        """Move to a behaviour state, and start the clip that goes with it.

        The state and the animation are separate on purpose. STOP is a beat of
        behaviour - settling on arrival, deciding what to do next - and there is
        no 'stop' artwork; it stands still on the idle clip. Collapsing the two
        is what made the machine skip STOP entirely, and with it every peck and
        every crow: asking for a 'stop' clip returned None, the fallback reset
        the state to IDLE, and _after_stop() was never reached."""
        self.state = state
        self.anim = action or state
        clip = self.actions.clip(self.anim, self.facing, loop=loop)
        if clip is None:
            # No art for this action at all: stand about rather than freeze on
            # whatever frame happened to be showing.
            self.anim = IDLE
            clip = self.actions.clip(IDLE, self.facing, loop=True)
        self.clip = clip
        self._settle()

    def _face(self, facing):
        """Turn, keeping the clip's position so a walk cycle does not restart
        mid-stride every time the bird changes direction."""
        if facing == self.facing:
            return
        self.facing = facing
        index, elapsed = (self.clip.index, self.clip.elapsed) if self.clip \
            else (0, 0.0)
        clip = self.actions.clip(self.anim, facing,
                                 loop=self.clip.loop if self.clip else True)
        if clip is not None:
            clip.index = min(index, max(0, len(clip) - 1))
            clip.elapsed = elapsed
            self.clip = clip

    def update(self, dt):
        if self.clip is not None:
            done = self.clip.advance(dt)
        else:
            done = True

        if self.state in (PECK, CROW):
            # Rooted to the spot until the clip has played out.
            if done:
                self._enter(IDLE)
                self.timer = random.uniform(*self.IDLE_SECONDS)
        elif self.state == IDLE:
            self.timer -= dt
            if self.timer <= 0.0:
                self._begin_walk()
        elif self.state == STOP:
            self.timer -= dt
            if self.timer <= 0.0:
                self._after_stop()
        elif self.state == WALK:
            self._continue_walk(dt)

        self._settle()

    def _begin_walk(self):
        target = self._pick_target()
        if target is None:
            # Boxed in for the moment; wait and try again rather than shuffling
            # against whatever is in the way.
            self.timer = random.uniform(0.3, 1.0)
            return
        self.target = target
        self.walked = 0.0
        self.walk_limit = random.uniform(*self.WALK_SECONDS)
        self._enter(WALK)

    def _continue_walk(self, dt):
        target_x, target_y = self.target
        apart = math.hypot(target_x - self.x, target_y - self.y)
        self.walked += dt
        if apart <= self.ARRIVED or self.walked >= self.walk_limit:
            self._stop()
            return
        step = min(self.speed * dt, apart)
        dx = (target_x - self.x) / apart * step
        dy = (target_y - self.y) / apart * step
        if not self._step(dx, dy):
            self._stop()

    def _stop(self):
        self.target = None
        self.timer = random.uniform(*self.STOP_SECONDS)
        # Stands on the idle clip: settling is behaviour, not a drawing.
        self._enter(STOP, action=IDLE)

    def _after_stop(self):
        """What a bird does once it has settled: sometimes its special call,
        sometimes a peck, otherwise just stand there."""
        roll = random.random()
        if self.SPECIAL_ACTION and roll < self.SPECIAL_CHANCE:
            self._enter(self.SPECIAL_ACTION, loop=False)
            return
        if self.actions.has(PECK) and roll < self.SPECIAL_CHANCE + self.PECK_CHANCE:
            self._enter(PECK, loop=False)
            return
        self._enter(IDLE)
        self.timer = random.uniform(*self.IDLE_SECONDS)

    # -- moving ---------------------------------------------------------------
    def _pick_target(self):
        """Somewhere nearby inside the pen. Tried a handful of times rather
        than solved: a few random guesses is plenty for an open yard, and it
        cannot loop for ever if the pen is crowded."""
        left, bottom, right, top = self.area
        for _ in range(12):
            angle = random.uniform(0, math.tau)
            reach = random.uniform(self.STEP_MIN, self.STEP_MAX)
            x = self.x + math.cos(angle) * reach
            y = self.y + math.sin(angle) * reach
            if not (left <= x <= right and bottom <= y <= top):
                continue
            if self.can_stand and not self.can_stand(self, x, y):
                continue
            return (x, y)
        return None

    def _step(self, dx, dy):
        """Move if the ground allows it, sliding along one axis if the other is
        refused - the same both-then-either-axis order the player's own walk
        uses, so an animal brushing a fence follows it instead of stopping.

        Returns False when there is nowhere to go, which the caller turns into
        a stop and a new destination."""
        left, bottom, right, top = self.area
        for try_x, try_y in ((dx, dy), (dx, 0.0), (0.0, dy)):
            if not (try_x or try_y):
                continue
            x, y = self.x + try_x, self.y + try_y
            if not (left <= x <= right and bottom <= y <= top):
                continue
            if self.can_stand and not self.can_stand(self, x, y):
                continue
            self.x, self.y = x, y
            if abs(try_x) > 0.01:
                self._face("left" if try_x < 0 else "right")
            return True
        return False

    def _settle(self):
        if self.clip is not None and self.clip.texture is not None:
            self.sprite.texture = self.clip.texture
        self.sprite.center_x = self.x
        self.sprite.center_y = self._centre_y

    # -- drawing --------------------------------------------------------------
    def draw_shadow(self):
        """A contact shadow, always on the ground line under the feet."""
        arcade.draw_ellipse_filled(self.x, self.y + 2,
                                   self.foot_width * 0.95,
                                   self.drawn_height * 0.17,
                                   (30, 45, 55, 95))

    def draw(self):
        self.sprites.draw()


class Hen(WanderingAnimal):
    """A hen: wanders, pecks at the ground when she stops, and lays an egg the
    player can collect by walking up and holding E.

    Each hen keeps her OWN cooldown (egg_ready / egg_cooldown), the same shape
    NPC.in_range uses for interaction range - distance_to, in_range(x, y) - so
    a scene with several hens can offer the prompt at whichever one the player
    is actually standing next to, and the others keep laying independently."""

    PECK_CHANCE = 0.6

    # How long after being collected before she has another egg ready. Short
    # on purpose: this replaces a single shared nest with a 45s wait, and the
    # point of walking hen to hen is that it should not feel like the same
    # wait moved somewhere else.
    EGG_COOLDOWN_SECONDS = 8.0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.egg_ready = True
        self.egg_cooldown = 0.0

    def collect_egg(self):
        """Take her egg and start her cooldown. Callers should check
        egg_ready first; this does not check it itself, the same way
        WanderingAnimal's other state changes trust their own caller."""
        self.egg_ready = False
        self.egg_cooldown = self.EGG_COOLDOWN_SECONDS

    def update(self, dt):
        super().update(dt)
        if not self.egg_ready:
            self.egg_cooldown -= dt
            if self.egg_cooldown <= 0.0:
                self.egg_ready = True


class Rooster(WanderingAnimal):
    """A rooster: the same, but crows now and then instead of pecking."""

    SPECIAL_ACTION = CROW
    SPECIAL_CHANCE = 0.3
    PECK_CHANCE = 0.0          # no peck frames were drawn for him
    IDLE_SECONDS = (0.7, 2.8)  # a little more restless than the hens


_ACTION_SETS = {}


def action_set(root, timings, report=None):
    """Load one animal kind's frames once and share them.

    Four hens are four state machines over one set of textures; loading per
    bird would read the same PNGs four times."""
    if root not in _ACTION_SETS:
        _ACTION_SETS[root] = ActionSet(root, timings, missing=report)
    return _ACTION_SETS[root]
