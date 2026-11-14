"""The two ways the fishing island hands the window over.

Fade is a flat trip through black: time passing, or coming home. Iris closes
the screen to a circle around somebody: look at him. The island leaves for an
encounter through the iris and comes back through the fade.

Both are drawn in canvas coordinates, inside the scene's canvas camera, over
everything else the scene draws - pause overlay excepted.
"""

import math

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH


class Fade:
    """The screen going to black and coming back.

    Used to hand the player from one scene to the next: the one being left
    darkens and only then gives the window away, and the one arriving
    starts black and lightens. Cutting between two full-screen paintings
    with no black in between is a jolt."""

    def __init__(self, seconds=0.45):
        self.seconds = seconds
        self.dark = 0.0     # 0 clear, 1 fully black
        self.pace = 0.0     # +1 darkening, -1 lightening, 0 sat still
        self.then = None

    @property
    def busy(self):
        return self.pace != 0.0

    def to_black(self, then=None):
        """Take the screen down, and do `then` once it is dark. Ignored if
        one is already under way, so a second click cannot start a second."""
        if self.pace > 0:
            return
        self.pace = 1.0
        self.then = then

    def from_black(self):
        """Start dark and come up. For a scene that has just been shown."""
        self.dark = 1.0
        self.pace = -1.0
        self.then = None

    def update(self, dt):
        if not self.pace:
            return
        self.dark = min(max(self.dark + self.pace * dt / self.seconds, 0.0), 1.0)
        if self.pace > 0 and self.dark >= 1.0:
            self.pace = 0.0
            # Cleared before it is run, because what it does is usually to
            # show the next view, and that view fades in on its own.
            then, self.then = self.then, None
            if then:
                then()
        elif self.pace < 0 and self.dark <= 0.0:
            self.pace = 0.0

    def draw(self):
        """Over everything else, including whatever is being said."""
        if self.dark > 0:
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                              (0, 0, 0, int(255 * self.dark)))


class Iris:
    """The screen closing to a black circle around a point, and then to
    nothing at all.

    A flat fade says time passed. A circle closing on somebody says look at
    him: it hands the next scene its subject before that scene has drawn a
    single pixel, which is why the handheld games have opened an encounter
    this way for thirty years.

    Drawn as one enormous ring rather than as a hole cut in a black sheet,
    which is not something a drawing library will do for you. Arcade lays a
    ring's band inwards from its radius, so a ring whose radius reaches
    past the furthest corner of the canvas and whose band stops at the hole
    covers every pixel outside the hole and nothing inside it."""

    # The ring is really a many-sided polygon, so its outer edge cuts very
    # slightly inside a true circle. A few per cent of slack puts that
    # error safely off-screen instead of at the corners.
    SLACK = 1.06

    def __init__(self, seconds=0.6):
        self.seconds = seconds
        self.through = 0.0      # 0 wide open, 1 shut
        self.closing = False
        self.at = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self.then = None

    @property
    def busy(self):
        return self.closing

    def close(self, at, then=None):
        """Shut the screen around `at`, and do `then` once it is dark.

        The point is taken once, here, rather than followed every frame:
        whoever it closes on is usually still breathing, and a circle that
        tracks a bob wobbles instead of closing."""
        if self.closing:
            return
        self.at = at
        self.through = 0.0
        self.closing = True
        self.then = then

    def open(self):
        """Wide open, with nothing drawn over anything.

        A shut iris stays shut - it is a black screen, and it has no idea
        the scene under it has been away and come back. Whoever shows a
        scene again has to say so."""
        self.through = 0.0
        self.closing = False
        self.then = None

    def update(self, dt):
        if not self.closing:
            return
        self.through = min(self.through + dt / self.seconds, 1.0)
        if self.through >= 1.0:
            self.closing = False
            # Cleared before it is run, because what it does is show the
            # next view, and that view opens itself.
            then, self.then = self.then, None
            if then:
                then()

    def draw(self):
        if self.through <= 0.0:
            return
        x, y = self.at
        reach = self.SLACK * max(
            math.hypot(x - corner_x, y - corner_y)
            for corner_x in (0, SCREEN_WIDTH) for corner_y in (0, SCREEN_HEIGHT)) + 8
        hole = reach * (1.0 - self.through)
        if hole < 1.0:
            # Shut. A ring with no hole left is not a ring - once the band
            # is as wide as the radius the shader stops reaching the
            # corners - so the last of it is simply a black screen.
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                              (0, 0, 0))
            return
        arcade.draw_circle_outline(x, y, reach, (0, 0, 0), reach - hole)
