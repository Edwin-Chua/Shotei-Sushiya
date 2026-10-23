
"""
[Member 3] Scene 3 - the farming island's hand-authored collision footprints.

Collision DATA only: no drawing, no arcade import, nothing that loads a
texture. The scene reads these to answer "may the boots stand here?", and the
F3 debug overlay reads the same numbers to draw them - so what is drawn is
always what is enforced, and there is no second copy to keep in step.

WHY THIS EXISTS ALONGSIDE FarmBackdrop.OBSTACLES
------------------------------------------------
game/shared/art.py derives most of the island's collision from the painting itself:
the sea, the shoreline and the pond all come out of the pixels, and
FarmBackdrop.OBSTACLES blocks whole buildings with one rectangle each. That
is too blunt for a building the player is meant to walk behind. A rectangle
over the barn's whole image blocks its roof, and the roof is drawn over grass
the player should be able to walk on.

So the barn is taken out of OBSTACLES and described here instead, at ground
level only: the narrow band where its walls actually meet the ground. The
roof above that band is left walkable, which is what lets the player walk
"behind" the barn. (Redrawing the barn over the player while he is back there
is the next stage's job - until then he is simply drawn on top of it.)

THE COORDINATE SYSTEM
---------------------
Canvas pixels, 1920x1080, with y measured DOWNWARDS - the same convention as
FarmBackdrop.OBSTACLES, and the same as the reference grid written by
tools/farm_grid.py, so a rectangle can be read straight off that image and
pasted in here. `Footprint.lrbt` converts to Arcade's y-up for drawing.

The farm map is 1672x941, exactly 16:9, so it scales onto the canvas with
nothing cropped: canvas = native * (1920 / 1672) = native * 1.1483. The barn
numbers below were measured from assets/items/barn_overlay.png's alpha
channel, which is drawn to that same 1672x941 layout.

TUNING
------
Edit the numbers below, run the scene, press F3 and look. Nothing else needs
to change - the scene reads this module at construction.
"""

import math
from typing import NamedTuple

from game.app.constants import SCREEN_HEIGHT


class Footprint(NamedTuple):
    """One solid rectangle of ground, in canvas pixels with y DOWNWARDS.

    `label` is only for the debug overlay and for reading the list, but it is
    worth having: a bare tuple of four numbers tells the next person nothing
    about which building it belongs to."""

    label: str
    left: int
    top: int
    right: int
    bottom: int

    def contains(self, x, y):
        """Whether an Arcade point (y counted UP) is inside this rectangle."""
        down = SCREEN_HEIGHT - y
        return self.left <= x <= self.right and self.top <= down <= self.bottom

    @property
    def lrbt(self):
        """(left, right, bottom, top) in Arcade's coordinates, which is the
        argument order arcade.draw_lrbt_rectangle_* takes."""
        return (self.left, self.right,
                SCREEN_HEIGHT - self.bottom, SCREEN_HEIGHT - self.top)


# ---------------------------------------------------------------------------
# The barn
#
# Measured off barn_overlay.png and checked against a x3 crop of the map:
#   - the art as a whole covers canvas x 1107-1453, y 294-576
#   - the red wall's left corner is at x ~1140; the roof overhangs right to
#     x ~1455, and at ground level the right wall and its recessed side
#     opening end around x ~1450
#   - the doors span x ~1205-1320, and every wall, door sill and barrel meets
#     the ground at y ~575
#
# So the solid band is the bottom ~75px of the building. Its top edge at 505
# is a little above the true contact line, which stops the boots being drawn
# over the lower courses of the wall; drop it towards 545 for a shallower
# footprint, or raise it towards 430 to make the whole wall face solid.
# ---------------------------------------------------------------------------
BARN_BODY = Footprint("barn", 1140, 505, 1452, 578)

# The hay bales stacked against the barn's left end. Their own rectangle
# rather than part of the body, because they stick out further west than the
# wall does and squaring the body off around them would block the path.
BARN_HAY = Footprint("hay bales", 1105, 492, 1200, 576)
BARN = (BARN_BODY, BARN_HAY)


# ---------------------------------------------------------------------------
# The rice mill
#
# Measured the same way as the barn, but read straight off
# rice_mill_overlay.png's alpha per-column contact row (tools/_mill_full.py
# and tools/_mill_post.py) rather than judged from a picture - the stall's
# barrel-grinder-wheel cluster and its right post sit at different heights,
# so eyeballing one crop kept mis-placing the post.
#
#   - the cluster (barrel, grinder hopper, tub, grinding wheel) sits on a
#     contact plateau of canvas y ~545-573 across x 718-888
#   - the right post is its own column, canvas x 856-888, holding at
#     y ~540-550 - a shallower box than the cluster, and further right
#   - everything right of x~888 (the hanging rice sheaf) and the lantern
#     above the post never touches the ground, so neither is collision
#
# The stone-paved forecourt in front (extending south of y_down 578, same
# ground line as the barn's paving) is deliberately left out, matching
# FarmBackdrop's open dirt/paving path leading up to the stall.
# ---------------------------------------------------------------------------
RICE_MILL_BODY = Footprint("rice mill", 718, 540, 888, 578)
RICE_MILL_POST = Footprint("rice mill post", 856, 505, 888, 550)

RICE_MILL = (RICE_MILL_BODY, RICE_MILL_POST)

# Everything the scene treats as solid. One tuple so the scene has a single
# thing to ask, and so later buildings can be appended without touching the
# scene at all.
FARM_FOOTPRINTS = BARN + RICE_MILL


# ---------------------------------------------------------------------------
# Interaction zones - NOT collision
#
# Kept here because it is the same kind of hand-measured map data, but it is
# never fed to can_stand: the player has to be able to stand in it. The strip
# of paving directly in front of the barn doors, which is where a "Hold E"
# prompt will be offered once the barn has something to offer.
# ---------------------------------------------------------------------------
BARN_DOOR_ZONE = Footprint("barn doors", 1195, 578, 1330, 645)

# The paved forecourt in front of the rice mill's grinding cluster - the
# same reasoning as BARN_DOOR_ZONE's own comment: RICE_MILL_BODY's collision
# stops at y_down 578, the ground line its barrel-and-wheel cluster sits on,
# and the paving south of that line (matching RICE_MILL_BODY's own x-span) is
# where a "Hold E to grind paddy" prompt is offered, a fixed approach rather
# than the plot's any-side proximity check, since the mill (like the barn
# doors) only has one face a player would ever stand in front of.
RICE_MILL_ZONE = Footprint("rice mill forecourt", 718, 578, 888, 645)

# The egg nest at the coop, just outside FarmIslandScene.COOP_YARD (x 400-686,
# y 216-340) so the interaction point is not also inside the rectangle the
# flock wanders in - a hen standing on the exact spot would otherwise block
# the player from ever reaching it. Sat against the south fence rail, by the
# gate gap, so it reads as a basket left just inside the pen entrance.
EGG_NEST_ZONE = Footprint("egg nest", 478, 300, 570, 340)

# The tilled plot, drawn in with the F4 collider editor as its own obstacle
# ("tree-06" in assets/data/farm_obstacles.json, kind "tree" only because
# that is the nearest existing OBJECT_TYPES entry - it blocks like any other
# bed or fence). PLOT_BODY is that same rectangle, read back out of the
# editor's own numbers rather than measured independently, so retuning the
# collider in game and re-reading it here can never disagree.
#
# The bed is SOLID, the same as the barn's walls or a tree trunk - nobody
# stands inside it. Unlike the barn door, though, there is no single paved
# approach: the plot has open grass on every side, so a one-sided
# "BARN_DOOR_ZONE"-style strip would only let the player tend it by walking
# up from that one direction. Proximity is asked instead - the same shape
# game/locations/farm/animals.py's Hen.in_range uses - measured against the REVISED
# rectangle's nearest edge rather than its centre, so standing next to any
# side (or corner) of the bed counts, not just being close to its middle.
PLOT_BODY = Footprint("tilled plot", 482, 449, 626, 557)

PLOT_APPROACH_RADIUS = 45

# The four tiles the tending-mode cursor moves between - PLOT_BODY split
# evenly into a 2x2 grid, the same layout the art itself rows into.
_plot_mid_x = (PLOT_BODY.left + PLOT_BODY.right) / 2
_plot_mid_y = (PLOT_BODY.top + PLOT_BODY.bottom) / 2
PLOT_TILES = (
    Footprint("plot tile nw", PLOT_BODY.left, PLOT_BODY.top, _plot_mid_x, _plot_mid_y),
    Footprint("plot tile ne", _plot_mid_x, PLOT_BODY.top, PLOT_BODY.right, _plot_mid_y),
    Footprint("plot tile sw", PLOT_BODY.left, _plot_mid_y, _plot_mid_x, PLOT_BODY.bottom),
    Footprint("plot tile se", _plot_mid_x, _plot_mid_y, PLOT_BODY.right, PLOT_BODY.bottom),
)


def plot_tile_center(tile):
    """A Footprint's middle, in Arcade coordinates - where the tending-mode
    cursor and its highlight are drawn for that tile."""
    left, right, bottom, top = tile.lrbt
    return ((left + right) / 2, (bottom + top) / 2)


def plot_in_range(x, y):
    """Whether an Arcade point (the player's feet) is close enough to the
    plot to tend it - from any side, not just one paved approach.

    Distance is to the NEAREST point on PLOT_BODY's own rectangle, not to
    its centre: clamping x and y into the rectangle's own span before
    measuring is what makes a player standing level with one edge read as
    close even though the centre is much further off across the bed's
    width. A point already inside the rectangle (which should not happen,
    since the bed is solid, but costs nothing to handle) measures as
    distance zero either way."""
    left, right, bottom, top = PLOT_BODY.lrbt
    nearest_x = min(max(x, left), right)
    nearest_y = min(max(y, bottom), top)
    return math.hypot(x - nearest_x, y - nearest_y) <= PLOT_APPROACH_RADIUS


FARM_ZONES = (BARN_DOOR_ZONE, EGG_NEST_ZONE, PLOT_BODY, RICE_MILL_ZONE)


# ---------------------------------------------------------------------------
# Depth sorting - NOT collision either
#
# Which side of the barn the player is on, so the scene knows whether to draw
# him under barn_overlay.png or over it.
#
# The line is the barn's GROUND contact line, not anything about the screen or
# the sprite: the same y the footprint's bottom edge sits on, which is where
# the walls meet the ground at y_down 578. Standing north of that line the
# player is behind the building and the barn should cover him; standing south
# of it he is out front on the paving and should cover the barn.
#
# Taken from BARN_BODY.bottom rather than written out again, so retuning the
# footprint moves the sorting line with it and the two can never disagree.
# ---------------------------------------------------------------------------

# Shifts the sorting line without moving the collision. Positive pushes it
# DOWN the screen (south), so the player has to stand further forward before
# he is drawn in front of the barn; negative lifts it north. A few pixels
# either way is the usual adjustment - the contact line is a diagonal in this
# artwork and this is a single horizontal y.
BARN_DEPTH_NUDGE = 0


def barn_depth_line():
    """The sorting boundary as an Arcade y (counted UP from the bottom)."""
    return SCREEN_HEIGHT - (BARN_BODY.bottom + BARN_DEPTH_NUDGE)


def behind_barn(feet_y):
    """Whether boots at this Arcade y are behind the barn.

    Asked of the feet only, never the sprite's centre: the centre sits about
    half a body above the ground, so a player walking up to the barn's front
    wall would flip to "behind" while still clearly standing in front of it.

    Deliberately ignores x. It costs nothing to treat a player on the far side
    of the island as "behind" the barn, because barn_overlay.png is
    transparent everywhere except the barn - so the draw order only changes
    anything where the barn actually is."""
    return feet_y > barn_depth_line()


# The rice mill's own ground line, same reasoning as the barn's: taken from
# its footprint rather than written out again, and ignoring x for the same
# reason - rice_mill_overlay.png is transparent everywhere but the stall.
RICE_MILL_DEPTH_NUDGE = 0


def rice_mill_depth_line():
    """The sorting boundary as an Arcade y (counted UP from the bottom)."""
    return SCREEN_HEIGHT - (RICE_MILL_BODY.bottom + RICE_MILL_DEPTH_NUDGE)


def behind_rice_mill(feet_y):
    """Whether boots at this Arcade y are behind the rice mill."""
    return feet_y > rice_mill_depth_line()


def blocks(x, y):
    """Whether any footprint contains this Arcade point (y counted UP).

    The scene's can_stand asks this for a handful of points around the
    player's boots, so it is called a few times per frame per axis - a plain
    loop over a short tuple is the right shape for that."""
    return any(footprint.contains(x, y) for footprint in FARM_FOOTPRINTS)
