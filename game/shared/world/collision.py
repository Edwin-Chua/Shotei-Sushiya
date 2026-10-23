"""
Static obstacle collision as editable data.

The third and last of this project's collision sources, alongside the two in
game/shared/art.py and the per-building footprints a scene hand-writes:

  1. Backdrop's painted masks     - the sea, the shoreline, the pond. Read out
                                    of the artwork's own pixels.
  2. Backdrop.OBSTACLES           - a rectangle per large building, coarse and
                                    written in code.
  3. a scene's own Footprints     - a building's ground contact band, written
                                    in code because there are only a few.
  4. ColliderLayer, here          - the long tail: tree trunks, fence
                                    sections, crates. Dozens of small
                                    rectangles, so they live in a JSON file
                                    and are drawn with the mouse rather than
                                    typed as literals.

Nothing here replaces the others. A scene asks all of its sources and they
all have to agree before the boots may land - see FarmIslandScene._standable.

WHY A FILE AND NOT MORE CODE
----------------------------
A tree trunk is about 30x30 pixels on a 1920x1080 map, and this island has
some forty trees and a fenced pen. Measuring that many rectangles by eye off
a screenshot is slow and, in practice, wrong: it is the one job in this
project that has needed redoing most often. Drawing them with the mouse in
the running game and saving them to a file gets the artwork itself to answer
the question, and makes a boundary adjustable in a second rather than an
edit-rerun cycle.

COORDINATES
-----------
Canvas pixels - the 1920x1080 space the map is drawn into - with y measured
DOWNWARDS, matching Backdrop.OBSTACLES and the scenes' Footprints so there is
one convention across every collision source in the project.

These are MAP coordinates, not screen coordinates. The map is drawn through
the window's canvas camera, so a point here means the same spot on the island
whether the window is 1280x720, fullscreen, or later moved by a scrolling
camera. The mouse is already translated into this space for every view by
GameWindow.dispatch_event, which is what lets the editor store what the
mouse reports without any conversion of its own.
"""

import json
import os
from dataclasses import dataclass, replace

from game.app.constants import SCREEN_HEIGHT

# ---------------------------------------------------------------------------
# The object-type registry
#
# A label is not just a name: it decides what an obstacle DOES. A tree blocks
# at its trunk and may have a canopy to draw over the player; a fence only
# blocks. Rather than scatter `if kind == "tree"` through the scene, each kind
# declares its behaviour once, here, and the scene asks the registry.
#
# Adding a kind is adding a line to OBJECT_TYPES. Nothing else needs to know.
# ---------------------------------------------------------------------------
TREE = "tree"
FENCE = "fence"
BUILDING = "building"
PROP = "prop"
# Not an obstacle at all but its opposite: a box that opens the ground back up
# where the painted mask or a built-in rectangle blocks it too much. A scene
# opts in by asking ColliderLayer.opens(); a scene that never asks (the farm
# island) treats these as inert.
WALKABLE = "walkable"


@dataclass(frozen=True)
class ObjectType:
    """What a kind of obstacle does."""

    name: str
    collides: bool          # does it stop the boots?
    supports_overlay: bool  # may it be redrawn over the player from behind?
    note: str = ""

    def __str__(self):
        return self.name


OBJECT_TYPES = {
    TREE: ObjectType(TREE, collides=True, supports_overlay=True,
                     note="trunk collision, canopy drawn over the player"),
    FENCE: ObjectType(FENCE, collides=True, supports_overlay=False,
                      note="collision only - a rail is too thin to hide anyone"),
    BUILDING: ObjectType(BUILDING, collides=True, supports_overlay=True,
                         note="ground-level collision, walls drawn over the player"),
    PROP: ObjectType(PROP, collides=True, supports_overlay=False,
                     note="collision only - crates, rocks, loose gear"),
    WALKABLE: ObjectType(WALKABLE, collides=False, supports_overlay=False,
                         note="opens ground the mask blocks (see opens())"),
}

KINDS = tuple(OBJECT_TYPES)

# An unknown kind still blocks - losing collision is worse than losing a
# canopy - but it gets no overlay, and the editor paints it a loud colour.
UNKNOWN_TYPE = ObjectType("unknown", collides=True, supports_overlay=False,
                          note="not in the registry")


def type_of(kind):
    """The registry entry for a kind, never None."""
    return OBJECT_TYPES.get(kind, UNKNOWN_TYPE)


# How an overlay is laid out. A full-map overlay is a transparent copy of the
# whole 1672x941 map with one object painted at its own position, so it needs
# no placing - it lines up by construction. A sprite overlay is just that
# object, cropped, and carries its own position.
FULL_MAP = "full_map"
SPRITE = "sprite"


@dataclass(frozen=True)
class Collider:
    """One solid rectangle of ground, in canvas pixels with y DOWNWARDS.

    Frozen, so moving or resizing one in the editor produces a new value
    rather than mutating the one the collision code may be part-way through
    reading. `replace()` from dataclasses does the copying."""

    kind: str
    label: str
    left: int
    top: int
    right: int
    bottom: int

    # Identity. Stable across edits and reloads, because the overlay art is
    # attached to the object rather than to its position in a list - move a
    # tree in the editor and its canopy follows it. Blank means "not assigned
    # yet"; ColliderLayer fills those in on load.
    obj_id: str = ""

    # The overlay art, if this object has any: a file name resolved against
    # assets/items/, plus how it is laid out and where it goes.
    #
    # An overlay belongs to ONE object. A full-map overlay containing a
    # particular tree is referenced by that tree's collider and no other -
    # handing the same file to every tree would draw the same canopy for all
    # of them.
    overlay: str = ""
    overlay_mode: str = FULL_MAP
    # Sprite mode only: where its centre sits, in canvas pixels with y
    # DOWNWARDS like every other coordinate here, and how much to scale it.
    overlay_x: int = 0
    overlay_y: int = 0
    overlay_scale: float = 1.0

    # -- type ------------------------------------------------------------------
    @property
    def type(self):
        return type_of(self.kind)

    @property
    def collides(self):
        return self.type.collides

    @property
    def has_overlay(self):
        """Whether this object both may have and does have overlay art."""
        return bool(self.overlay) and self.type.supports_overlay

    # -- geometry -------------------------------------------------------------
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

    @property
    def width(self):
        return self.right - self.left

    @property
    def height(self):
        return self.bottom - self.top

    @property
    def ground_y(self):
        """The Arcade y of the rectangle's front edge - where whatever stands
        here meets the ground.

        This is the number a foreground overlay sorts against: a player whose
        boots are above it is behind the object and should be drawn under its
        canopy. Trees have no overlay art yet, but the sorting boundary they
        will need is already here, and it is the same edge collision uses, so
        the two cannot drift apart."""
        return SCREEN_HEIGHT - self.bottom

    def behind(self, feet_y):
        """Whether boots at this Arcade y are behind this obstacle.

        Asked of the feet, never the sprite's centre, for the reason the
        buildings' own tests give: the centre floats half a body above the
        ground and would flip too early."""
        return feet_y > self.ground_y

    def normalised(self):
        """The same rectangle with left<=right and top<=bottom.

        Dragging a new box up and to the left produces a backwards rectangle,
        which would then contain nothing at all. Straightened once here,
        rather than guarded for at every point that reads a bound."""
        return replace(self,
                       left=min(self.left, self.right),
                       right=max(self.left, self.right),
                       top=min(self.top, self.bottom),
                       bottom=max(self.top, self.bottom))

    def moved_by(self, dx, dy):
        """Shifted by a screen delta. dy is negated because the mouse moves in
        Arcade's y-up while these rectangles are stored y-down."""
        return replace(self,
                       left=round(self.left + dx), right=round(self.right + dx),
                       top=round(self.top - dy), bottom=round(self.bottom - dy))

    # -- persistence ----------------------------------------------------------
    def to_dict(self):
        """The overlay fields are left out when unset, so a fence stays four
        numbers and a name in the file rather than carrying empty overlay
        machinery it can never use."""
        data = {"id": self.obj_id, "kind": self.kind, "label": self.label,
                "left": self.left, "top": self.top,
                "right": self.right, "bottom": self.bottom}
        if self.overlay:
            data["overlay"] = self.overlay
            data["overlay_mode"] = self.overlay_mode
            if self.overlay_mode == SPRITE:
                data["overlay_x"] = self.overlay_x
                data["overlay_y"] = self.overlay_y
                if self.overlay_scale != 1.0:
                    data["overlay_scale"] = self.overlay_scale
        return data

    @classmethod
    def from_dict(cls, raw):
        return cls(kind=raw.get("kind", PROP),
                   label=raw.get("label", ""),
                   left=int(raw["left"]), top=int(raw["top"]),
                   right=int(raw["right"]), bottom=int(raw["bottom"]),
                   obj_id=str(raw.get("id", "")),
                   overlay=str(raw.get("overlay", "")),
                   overlay_mode=str(raw.get("overlay_mode", FULL_MAP)),
                   overlay_x=int(raw.get("overlay_x", 0)),
                   overlay_y=int(raw.get("overlay_y", 0)),
                   overlay_scale=float(raw.get("overlay_scale", 1.0)))


class ColliderLayer:
    """A file's worth of static obstacles, asked one point at a time.

    Deliberately a plain list rather than a spatial index. The whole layer is
    a few dozen rectangles and collision asks about five points per attempted
    step, so a loop costs microseconds; an index would be faster in principle
    and harder to trust in practice. If this ever grows into the hundreds,
    bucket by x here and nothing outside this class needs to know."""

    def __init__(self, path=None, colliders=()):
        self.path = path
        self.colliders = [c.normalised() for c in colliders]
        self._assign_ids()

    def _assign_ids(self):
        """Give every object a unique id, filling blanks and breaking ties.

        Ids matter because overlay art is attached to an object rather than to
        a row in a file: two trees sharing an id would share a canopy. Existing
        ids are kept so a file edited by hand keeps its names; only blanks and
        genuine duplicates are reassigned."""
        seen = set()
        for index, collider in enumerate(self.colliders):
            wanted = collider.obj_id
            if not wanted or wanted in seen:
                wanted = self._free_id(collider.kind, seen)
                self.colliders[index] = replace(collider, obj_id=wanted)
            seen.add(wanted)

    def _free_id(self, kind, taken):
        number = 1
        while f"{kind}-{number:02d}" in taken:
            number += 1
        return f"{kind}-{number:02d}"

    def by_id(self, obj_id):
        for collider in self.colliders:
            if collider.obj_id == obj_id:
                return collider
        return None

    # -- reading and writing --------------------------------------------------
    @classmethod
    def load(cls, path):
        """The layer on disk, or an empty one if the file is not there yet.

        A missing file is normal, not an error: it is what a scene looks like
        before anybody has drawn an obstacle, and the editor writes it on the
        first save. Malformed JSON is reported and then also treated as empty,
        because a scene that refuses to open is harder to fix than one that
        opens with no tree collision."""
        if not path or not os.path.isfile(path):
            return cls(path)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
            colliders = [Collider.from_dict(item)
                         for item in raw.get("colliders", ())]
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as broken:
            print(f"{path}: cannot read collision data ({broken}) - "
                  "carrying on with none.")
            return cls(path)
        return cls(path, colliders)

    def save(self, path=None):
        """Write the layer back out, sorted so a diff stays readable.

        Sorted by kind then position rather than by drawing order: the file is
        meant to be reviewed in version control, and a list that reshuffles
        every time a box is nudged makes that impossible."""
        target = path or self.path
        if not target:
            raise ValueError("no path to save collision data to")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        self._assign_ids()
        ordered = sorted(self.colliders,
                         key=lambda c: (c.kind, c.left, c.top))
        payload = {
            "note": ("Static obstacles for the farming island. Canvas pixels "
                     "(1920x1080), y measured DOWNWARDS. Each object has a "
                     "stable id; overlay art is attached to that id. Edited "
                     "in game with F4 - see game/shared/world/collision.py."),
            "colliders": [c.to_dict() for c in ordered],
        }
        with open(target, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
        return target

    # -- collision ------------------------------------------------------------
    def blocks(self, x, y):
        """Whether any solid obstacle contains this Arcade point (y up).

        Asks the registry rather than assuming: a kind declared
        collides=False would be scenery only, and this is where that takes
        effect."""
        return any(c.contains(x, y) for c in self.colliders if c.collides)

    def opens(self, x, y):
        """Whether an Arcade point (y up) is inside a WALKABLE box - ground
        the scene should treat as standable whatever the painted mask says.
        Only a scene that calls this gives WALKABLE boxes any effect."""
        return any(c.contains(x, y) for c in self.colliders
                   if c.kind == WALKABLE)

    def with_overlays(self):
        """Every object that has overlay art, nearest last.

        Sorted by ground line so that when two canopies overlap, the one
        further up the map is drawn first and the nearer one lands on top -
        the same back-to-front order a scene would sort sprites in."""
        return sorted((c for c in self.colliders if c.has_overlay),
                      key=lambda c: c.bottom)

    def behind_any(self, feet_y, x=None):
        """Whether the feet are behind any obstacle, for foreground sorting.

        `x` narrows it to obstacles the player is actually standing at, which
        matters for trees in a way it does not for the buildings: a building
        overlay is one sprite covering the whole canvas and transparent except
        over itself, so its test can ignore x, but a tree canopy will be sorted
        per tree."""
        return any(c.behind(feet_y) for c in self.colliders
                   if x is None or c.left <= x <= c.right)

    # -- editing --------------------------------------------------------------
    def add(self, collider):
        self.colliders.append(collider.normalised())
        return self.colliders[-1]

    def remove(self, collider):
        if collider in self.colliders:
            self.colliders.remove(collider)

    def replace(self, old, new):
        """Swap one collider for an edited copy, keeping its place in the list
        so the selection does not jump around while being dragged."""
        try:
            self.colliders[self.colliders.index(old)] = new.normalised()
        except ValueError:
            self.colliders.append(new.normalised())
        return new.normalised()

    def pick(self, x, y):
        """The topmost obstacle under an Arcade point, or None.

        Last match wins, so the most recently drawn box is the one picked up
        when several overlap - which is what a person expects after stacking
        two rectangles."""
        found = None
        for collider in self.colliders:
            if collider.contains(x, y):
                found = collider
        return found

    def of_kind(self, kind):
        return [c for c in self.colliders if c.kind == kind]

    def count_by_kind(self):
        return {kind: len(self.of_kind(kind)) for kind in KINDS}

    def __iter__(self):
        return iter(self.colliders)

    def __len__(self):
        return len(self.colliders)
