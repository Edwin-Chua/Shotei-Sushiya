"""Player movement, facing, hopping and animation playback."""

import math
import random
import arcade
from game.shared.particles import ParticleField
from game.shared.player.art import DIRECTION_VECTORS


def direction_from_vector(dx, dy, available, default="south"):
    """Pick whichever of the 8 rotations best matches a facing vector."""
    length = math.hypot(dx, dy)
    if length == 0 or not available:
        return default
    dx, dy = dx / length, dy / length
    return max(available,
               key=lambda d: dx * DIRECTION_VECTORS[d][0] + dy * DIRECTION_VECTORS[d][1])


class DirectionalCharacter(arcade.Sprite):
    """A character drawn from an 8-way pose set. It turns to whichever
    rotation best matches where it is walking or looking, changes stance for
    what it is doing - stood about empty-handed, standing with the rod out,
    walking (or running, Shift held), in the air mid-hop - and bobs so no
    stance feels frozen.

    base_x/base_y are where he actually stands; center_x/center_y are that
    plus the bob, so the bob never accumulates into his real position."""

    WALK_SPEED = 165     # pixels per second
    RUN_FACTOR = 1.8     # running (Shift held): this many times the walking pace
    IDLE_BOB = 2.5       # slow breathing while standing still
    STEP_BOB = 5.0       # bouncier lilt while walking
    HOP_TIME = 0.55      # seconds from leaving the ground to landing
    HOP_HEIGHT = 34      # and how far up he gets

    def __init__(self, art, x, y, facing="south"):
        self.art = art
        self.facing = facing if facing in art.directions else next(iter(art.directions))
        self.held = None          # a stance or pose forced for held_timer seconds
        self.held_timer = self.held_length = 0.0
        self.rod_out = False      # whether the player has asked for the rod
        self.is_walking = False
        self.pace = 1.0           # 1 walking, RUN_FACTOR running: the legs keep time
        self.step = 0             # which drawing of the current pose is showing
        self.dust = ParticleField(max_count=24)   # footstep dust behind the boots
        self._dust_timer = 0.0
        # What a footfall sounds like: None for the shared grass footsteps,
        # or a function a scene with other ground sets, handing back the
        # sound for wherever his boots are (the fishing island's boards).
        self.footstep = None
        super().__init__(self.current.texture(0), center_x=x, center_y=y)
        self.base_x, self.base_y = x, y
        self.bob_phase = random.uniform(0, math.tau)

    # -- what is on screen right now -----------------------------------------
    @property
    def stance(self):
        """Stood about empty-handed unless he is doing something else. The
        rod is a thing he is handed rather than a thing he is born holding:
        a man permanently posed mid-cast looks like he is fishing even while
        he is stood in the dunes with his back to the sea."""
        if self.held and self.held not in self.art.extras:
            return self.held
        if self.is_walking:
            return "walk"
        return "rod" if self.rod_out else "idle"

    @property
    def current(self):
        """The Pose being drawn, whichever of the three ways it was chosen."""
        if self.held in self.art.extras:
            return self.art.extras[self.held]
        return self.art.stance(self.stance)[self.facing]

    @property
    def holding_rod(self):
        """Whether the drawing on screen actually has the rod in his hands.
        Empty-handed, walking and hopping it is not in the frame at all, so
        there is nothing to hang a fishing line off.

        Asked of the resolved stance rather than the name, so art drawn with
        only one stance - the older 48x48 export, which has him holding the
        rod in every direction - still gets its line."""
        if self.held in self.art.extras:
            return False
        return self.art.stance(self.stance) is self.art.stance("rod")

    def _refresh(self):
        self.texture = self.current.texture(self.step)

    # -- turning, holding a pose, standing -----------------------------------
    def face(self, direction):
        if direction in self.art.directions and direction != self.facing:
            self.facing = direction
            self._refresh()

    def hold(self, name, seconds):
        """Force a stance or a one-off pose for a beat, whatever else he is
        doing: the hop, or the drawing of him holding his catch up by the
        gills. Ignored if he is already holding one."""
        if not self.held:
            self.held, self.held_timer, self.held_length = name, seconds, seconds
            self._refresh()

    def jump(self):
        """A hop, to the sound of one - unless he is already in the air or
        holding a pose, which hold() would ignore it for, and which is no
        hop to hear."""
        if self.held:
            return
        self.hold("jump", self.HOP_TIME)
        from game.shared.audio import get_hop_sound
        get_hop_sound().play()

    def carry_rod(self, out):
        """Put the rod in his hands, or stow it. Returns what changed to,
        so a caller can say so."""
        if self.rod_out != out:
            self.rod_out = out
            self._refresh()
        return self.rod_out

    def place_feet(self, x, y):
        """Stand him with his boots on (x, y) rather than his middle."""
        self.base_x = x - self.current.boot_offset
        self.base_y = y + self.current.foot_drop
        if hasattr(self, 'dust'):
            self.dust.clear()       # a teleport leaves no trail behind

    # -- moving ---------------------------------------------------------------
    def walk(self, dx, dy, dt, can_stand=None, running=False):
        """Move along an input vector, turning to face where he is going.
        `can_stand(x, y)` says whether his boots may land on a spot.
        Returns True if he actually moved this frame.

        `running` (Shift held, PlayerControls.running) goes RUN_FACTOR times
        the pace. Handing the step a longer slice of time is all a run is:
        the step, the footfalls and the dust behind the boots all count off
        that slice, so they quicken together - and update_animation() turns
        the legs over faster to match."""
        self.pace = self.RUN_FACTOR if running else 1.0
        dt *= self.pace
        self._footstep_wait = max(0.0, getattr(self, '_footstep_wait', 0.0) - dt)
        self.is_walking = not (dx == 0 and dy == 0)
        if not self.is_walking:
            self._footstep_wait = 0.0
            return False
        # Normalise, or holding W+D would be ~1.4x faster than W alone.
        length = math.hypot(dx, dy)
        dx, dy = dx / length, dy / length
        self.face(direction_from_vector(dx, dy, self.art.directions, self.facing))

        # The whole step first, then one axis at a time: walking into the
        # shoreline at an angle should slide him along it, not stop him dead.
        step = self.WALK_SPEED * dt
        for step_x, step_y in ((dx * step, dy * step), (dx * step, 0), (0, dy * step)):
            if (step_x or step_y) and self._step(step_x, step_y, can_stand):
                if self.held != 'jump':
                    self._emit_dust(dx, dy, dt)
                    if self._footstep_wait <= 0:
                        from game.shared.audio import get_footstep_sound
                        step = self.footstep() if self.footstep else get_footstep_sound()
                        step.play(stop_after=0.24)
                        self._footstep_wait = math.pi / 11.0
                return True
        self._footstep_wait = 0.0
        return False

    def _emit_dust(self, dx, dy, dt):
        """Emit tiny dust motes behind the boots while walking."""
        self._dust_timer -= dt
        if self._dust_timer <= 0.0:
            self._dust_timer = random.uniform(0.12, 0.16)
            fx, fy = self.feet
            bx = fx - dx * 7.0 + random.uniform(-2.5, 2.5)
            by = fy - dy * 7.0 + random.uniform(1.0, 3.5)
            vx = -dx * random.uniform(10.0, 20.0) + random.uniform(-5.0, 5.0)
            vy = -dy * random.uniform(8.0, 16.0) + random.uniform(3.0, 10.0)
            size = random.uniform(2.2, 3.4)
            life = random.uniform(0.24, 0.35)
            colour = (235, 226, 208, 175)
            self.dust.emit(bx, by, vx, vy, life, size, colour, grow=0.8, soft=True)
            if random.random() < 0.45:
                bx2 = bx + random.uniform(-3.0, 3.0)
                by2 = by + random.uniform(-1.5, 1.5)
                self.dust.emit(bx2, by2, vx * 0.7, vy * 0.7, life * 0.8,
                               random.uniform(1.4, 2.2), colour, grow=0.6, soft=True)

    def _step(self, step_x, step_y, can_stand):
        x, y = self.base_x + step_x, self.base_y + step_y
        if can_stand and not can_stand(x + self.current.boot_offset,
                                       y - self.current.foot_drop):
            return False
        self.base_x, self.base_y = x, y
        return True

    def update_animation(self, dt):
        """Where the art gives two strides they alternate on the step; where
        it gives one, the bob does the work - a quick lilt while walking
        (abs(sin) never dips below the ground line), a slow sway standing."""
        if self.held:
            self.held_timer -= dt
            if self.held_timer <= 0:
                self.held = None

        if self.is_walking:
            # Quicker running, so the legs keep up with the ground covered.
            self.bob_phase += dt * 11.0 * self.pace
            lift = abs(math.sin(self.bob_phase)) * self.STEP_BOB
        else:
            self.bob_phase += dt * 2.4
            lift = math.sin(self.bob_phase) * self.IDLE_BOB
        # A stride per half-bob, so a swapped leg lands with the lilt.
        self.step = int(self.bob_phase / math.pi)

        if self.held == "jump":
            # A plain parabola from the ground and back to it, which beats
            # the walking lilt for as long as he is off the ground.
            through = 1.0 - max(self.held_timer, 0.0) / self.held_length
            lift = 4.0 * self.HOP_HEIGHT * through * (1.0 - through)

        self._refresh()
        self.center_x = self.base_x
        self.center_y = self.base_y + lift
        self.dust.update(dt)

    # -- where the game hangs things off him ---------------------------------
    @property
    def feet(self):
        """Screen position of the ground under his boots. Read off base_y,
        not center_y, so it stays put while a bob or a hop lifts him."""
        return (self.base_x + self.current.boot_offset,
                self.base_y - self.current.foot_drop)

    def draw_dust(self):
        """Draw any dust particles kicked up behind the boots."""
        self.dust.draw()

    def draw_shadow(self):
        """A shadow pinned to the ground while he moves above it. Without
        one the hop reads as floating rather than jumping, and there is no
        cue for how far down the beach he is standing. It tightens and fades
        the higher he gets, which is what sells the height."""
        self.draw_dust()
        x, y = self.feet
        height = max(self.center_y - self.base_y, 0.0)
        close = 1.0 - min(height / (self.HOP_HEIGHT * 1.6), 0.55)
        arcade.draw_ellipse_filled(x, y + 3, self.current.shadow_width * close,
                                   12 * close, (30, 45, 55, int(85 * close)))

    @property
    def rod_tip(self):
        """Where the rod he is holding ends for the current pose - the anchor
        point for the fishing line."""
        anchor_x, anchor_y = self.current.rod_anchor
        return (self.center_x + anchor_x, self.center_y + anchor_y)
