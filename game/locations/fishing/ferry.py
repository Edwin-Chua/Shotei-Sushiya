"""
[Member 2] Scene 2 - Captain Hook's boat: once the boat ticket is the
player's, he sails them to whichever island they pick on his chart.

The chart is the shared journal's travel map (game/shared/journal/), the
same one the restaurant's dock opens in Scene 1: click an island (or A/D and
ENTER), say yes to "Sail to ...?", and the two of them walk down the
gangplank into his boat, moored below the jetty (Boarding). Then the sailing
cutscene (game/screens/sailing.py) takes the player there - in his boat
rather than the postman's, with him at the tiller.

Every boat ties up at that jetty, his or anyone's: it is Momoshima's dock on
the sailing map (sailing.DOCKS["fishing"]), and a player arriving steps
ashore at the head of its gangplank (LANDING). The journal and the
cutscene are each subclassed here, with only the boat swapped.
"""

import math

from game.app.travel import focus, snapshot
from game.locations.fishing.captain import (
    get_captain_boat,
    get_captain_textures,
    get_captain_walk,
)
from game.screens.sailing import SailingScene
from game.shared.journal.documents import MAP
from game.shared.journal.hotkeys import SAIL, Journal
from game.shared.player.character import DirectionalCharacter


# Where a player arriving by boat steps ashore: on the jetty at the head of
# the gangplank, by the moored boat - Arcade coordinates, y up. The island
# puts them down here unless told otherwise (FishIslandScene's spawn_at).
LANDING = (1575, 288)


class CaptainsBoat(SailingScene):
    """The sailing cutscene with Captain Hook's boat in the postman's place,
    setting out from his jetty (Momoshima's dock on the sailing map). His
    drawings face east, so they are mirrored for a trip heading west; if the
    sheet will not give them, the cutscene's own boat sails."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        boat = get_captain_boat(facing_right=self.heading_right)
        if boat:
            self.boat = boat


def sail_with_captain(scene, destination):
    """Leave `scene` for the island `destination` in Captain Hook's boat:
    travel_to() (game/app/travel.py), with his boat in the cutscene."""
    origin = getattr(scene.state, "island", "home")
    scene.window.show_view(CaptainsBoat(scene.state, origin, destination,
                                        snapshot(scene), focus(scene)))


# -- going aboard ------------------------------------------------------------
# His boat is the fishing boat moored below the jetty, with a gangplank
# running down into it a little west of where he stands. Arcade coordinates,
# y up: the head of the gangplank on the jetty, its foot in the boat, and
# where each of them stops once aboard - the player towards the bow, him by
# the tiller in the stern.
GANGPLANK_TOP = (1606, 275)
GANGPLANK_FOOT = (1606, 165)
ABOARD = {"player": (1552, 126), "captain": (1692, 114)}
WALK_SPEED = DirectionalCharacter.WALK_SPEED    # he keeps the player's pace
FOLLOW_GAP = 70        # how far the second of them keeps behind the first
STRIDE = 14            # canvas pixels he walks for each drawing of his walk
ABOARD_PAUSE = 0.4     # seconds the two of them stand aboard before it sails


def _facing(dx, dy):
    """Which of his four ways a step of (dx, dy), y up, faces."""
    if abs(dx) >= abs(dy):
        return "east" if dx > 0 else "west"
    return "north" if dy > 0 else "south"


def _place(npc, x, y, texture):
    """Stand an NPC (game/shared/world/npc.py) with his boots on (x, y),
    drawn as `texture`. The shared NPC is built to stand where it is put;
    this is all it takes to move one."""
    npc.x, npc.y = x, y
    npc.texture = npc.sprite.texture = texture
    npc.base_y = y + texture.height / 2
    npc.sprite.center_x = x
    npc.sprite.center_y = npc.base_y


class Boarding:
    """After "Set sail" on his chart: the two of them walk down the gangplank
    into his boat - whichever of them stands nearer its head going first,
    the other a few paces behind - and once both are aboard, it sails.

    The island (FishIslandScene.board) hands this its frames while it runs
    and takes nothing from the keys or the mouse meanwhile. The player walks
    as they always do, footsteps and all; he walks through his drawings,
    one for every STRIDE pixels covered."""

    def __init__(self, scene, destination):
        self.scene = scene
        self.destination = destination
        self.walk = get_captain_walk()
        self.standing = get_captain_textures()
        self.paths = {who: [GANGPLANK_TOP, GANGPLANK_FOOT, spot]
                      for who, spot in ABOARD.items()}
        self.order = sorted(self.paths,
                            key=lambda who: math.dist(self._feet(who), GANGPLANK_TOP))
        self.facing = "south"     # his
        self.travelled = 0.0      # how far he has walked, for his stride
        self.aboard_for = 0.0
        self.sailed = False

    def _feet(self, who):
        return (self.scene.character if who == "player" else self.scene.captain).feet

    @property
    def aboard(self):
        return not any(self.paths.values())

    def update(self, dt):
        if self.sailed:
            return
        first, second = self.order
        for who in self.order:
            # The second waits while the first is still close ahead of them,
            # rather than walking into the back of them.
            waiting = (who == second and self.paths[first]
                       and math.dist(self._feet(who), self._feet(first)) < FOLLOW_GAP)
            if self.paths[who] and not waiting:
                self._step(who, dt)
            else:
                self._stand(who, dt)
        if self.aboard:
            self.aboard_for += dt
            if self.aboard_for >= ABOARD_PAUSE:
                self.sailed = True
                sail_with_captain(self.scene, self.destination)

    def _step(self, who, dt):
        """On towards the next point of their way, at walking pace, and on
        past it to the one after once it is reached."""
        path = self.paths[who]
        x, y = self._feet(who)
        to_x, to_y = path[0]
        dx, dy = to_x - x, to_y - y
        distance = math.hypot(dx, dy)
        reach = WALK_SPEED * dt
        if who == "player":
            # His own walk, short of the step if the point is nearer than
            # that. Nothing stops his boots: the gangplank and the boat are
            # out of bounds to walk on any other time.
            self.scene.character.walk(dx, dy, min(dt, distance / WALK_SPEED))
        else:
            if distance > 0:
                self.facing = _facing(dx, dy)
                moved = min(distance, reach)
                x, y = x + dx / distance * moved, y + dy / distance * moved
                self.travelled += moved
            frames = self.walk[self.facing]
            _place(self.scene.captain, x, y,
                   frames[int(self.travelled / STRIDE) % len(frames)])
        if distance <= reach:
            path.pop(0)

    def _stand(self, who, dt):
        """Stood still: waiting on the gangplank's head for the first to get
        on, or aboard - and aboard, turned to face the camera."""
        aboard = not self.paths[who]
        if who == "player":
            character = self.scene.character
            character.walk(0, 0, dt)
            if aboard:
                character.face("south")
        else:
            if aboard:
                self.facing = "south"
            captain = self.scene.captain
            _place(captain, captain.x, captain.y, self.standing[self.facing])


class IslandJournal(Journal):
    """The island's journal: M and Tab/I as everywhere else - with the map
    one only to look at, since the way off the island is the captain - and
    his chart, the same map in travel mode, opened by him."""

    def __init__(self, scene):
        super().__init__(scene, travel=False)

    def open_chart(self):
        self.travel = True
        self.open(MAP)

    def close(self):
        super().close()
        self.travel = False      # M goes back to a map to look at

    def _confirmed(self, label):
        """The shared journal's answer to "Sail to ...?": down to his boat
        with him (FishIslandScene.board), and away in it."""
        destination = self._destination
        self.close()
        if label == SAIL:
            self.scene.board(destination)
