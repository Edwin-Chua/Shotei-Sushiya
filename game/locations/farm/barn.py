"""
[Member 3] The barn's interior.

Reached by holding E at FarmIslandScene's barn doors (see
FarmIslandScene._enter_barn). A small enclosed room, drawn from
assets/backgrounds/inside_barn.png, with the shared player, controls and pause
overlay, with one way out.

Deliberately NOT reusing FarmBackdrop: that class derives its masks from the
outdoor island's own pixels (sea, shoreline, obstacles measured against that
picture). The barn uses a rectangular walkable area measured for its interior.

Leaving: walk to the door zone at the bottom of the room and hold E, the same
gesture that opened it. FarmIslandScene puts the player back at the barn doors
outside rather than at his original spawn, so the round trip reads as walking
through one door rather than teleporting home.

Camera: the room is small and mostly wall at zoom 1, so this scene zooms its
own camera in and pans it to follow the player around - see barn_camera below.
That camera is owned entirely by this scene (never the shared
self.window.canvas_camera that every other scene draws through), so leaving
the barn needs no cleanup step to "put the camera back" - the next scene never
sees this one's camera at all. UI (the prompt, the "Barn" label, the footer,
the pause overlay) is drawn through the shared, always-zoom-1 canvas_camera
instead, so it reads at a fixed, legible size no matter how the room's own
camera is zoomed or panned.
"""

import os
import json
import math
import random

import arcade

from game.gameplay import GameplayScene

from game.app.travel import leave_barn
from game.shared.art import make_sprite
from game.shared.audio import get_barn_door_sound, get_click_sound, get_farm_music
from game.shared.audio import LoopingSoundEffect, sound_scaled
from game.app.constants import (
    BACKGROUNDS_DIR, COW_BROWN_FRAMES, COW_HOLSTEIN_FRAMES, SCREEN_HEIGHT,
    SCREEN_WIDTH, DATA_DIR, SOUND_EFFECT_DIR,
)
from game.app.render import make_canvas_camera
from game.shared.player.controls import JUMP, ROD
from game.shared.player.art import get_character_art
from game.app.session import GameState
from game.shared.interaction import HoldPrompt
from game.shared.journal.hotkeys import Journal
from game.shared.text import draw_location_title
from game.shared.widgets.hints import draw_key_hints

from game.locations.farm.animals import WanderingAnimal, action_set
from game.locations.farm.barn_character import BarnCharacter
from game.locations.farm.cow_care import CowCarePopup
from game.locations.farm.objective import FarmObjective
from game.locations.farm.barn_keeper import (
    ACCEPT_OPTION, BEEF_LABEL, DECLINE_OPTION, OFFER, REPEAT, SPEAKER,
    TALK_RADIUS, THANKS, VOICE, beef_texture, get_barn_keeper_texture,
)
from game.shared.dialogue.box import DialogueBox
from game.shared.dialogue.voice import get_voice
from game.shared.widgets.collection import CollectionPopup
from game.shared.world.npc import NPC

BARN_INTERIOR_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR),
                                        "inside_barn.png")

# The two stalls' own fence rail/post/gate, cropped out of inside_barn.png
# onto a transparent background and drawn back over the room as background
# dressing, underneath the cow - the same "second copy of pixels already
# painted into the background" idea game/shared/world/overlays.py's
# OverlayLibrary uses for the outdoor barn/rice-mill buildings
# (BARN_OVERLAY/RICE_MILL_OVERLAY in game/app/constants.py), kept as this
# file's own plain sprites instead of going through that library: a
# building's overlay has to be sorted against the player's own current
# position every frame (in front of him on one side of the ground line,
# behind him on the other), which is what that machinery's depth-line
# testing is for. A stall's fence has no such question to answer - the cow
# is confined to its own stall by WanderingAnimal's own area the whole
# time, so the rail sits behind it unconditionally, every frame, with
# nothing to depth-sort against: the cow's own art always renders fully on
# top of it. Each is a full 1920x1080 canvas, mostly transparent, loaded and
# sized exactly like self.background above so it lands pixel for pixel on
# the copy of the same fence already painted into the room.
LEFT_FENCE_OVERLAY = os.path.join(str(BACKGROUNDS_DIR), "barn_fence_left.png")
RIGHT_FENCE_OVERLAY = os.path.join(str(BACKGROUNDS_DIR), "barn_fence_right.png")


class BarnCow(WanderingAnimal):
    """Anchor the padded cow frames by their visible hooves."""

    STEP_MIN = 12
    STEP_MAX = 45

    def __init__(self, *args, **kwargs):
        self._hoof_bounds = {}
        super().__init__(*args, **kwargs)

    def _bounds(self):
        texture = self.clip.texture if self.clip else None
        if texture is None:
            return None
        key = id(texture)
        if key not in self._hoof_bounds:
            # Ignore the faint matte remnants below and beside the animal.
            self._hoof_bounds[key] = texture.image.getchannel('A').point(
                lambda alpha: 255 if alpha >= 128 else 0).getbbox()
        return self._hoof_bounds[key]

    @property
    def _centre_y(self):
        bounds = self._bounds()
        padding = self.clip.texture.height - bounds[3] if bounds else 0
        return self.y + self.drawn_height / 2 - padding * self.scale

    def _settle(self):
        super()._settle()
        bounds = self._bounds()
        if bounds:
            self.sprite.center_x = self.x + (
                self.clip.texture.width / 2 - (bounds[0] + bounds[2]) / 2) * self.scale

    def draw_shadow(self):
        bounds = self._bounds()
        width = (bounds[2] - bounds[0]) * self.scale if bounds else self.drawn_width
        arcade.draw_ellipse_filled(self.x, self.y + 3, width * .62, 10,
                                   (60, 40, 19, 65))


class BarnInteriorScene(GameplayScene):
    """One room: the inside of the barn."""

    FOOTER = ("WASD walk - Hold SHIFT to run - Hold E at the doors to leave - M map - "
              "TAB/I checklist - ESCAPE pause")

    FLOOR = (58, 44, 30)      # shown if the background art is missing

    # Where the boots may go. Re-measured against the current
    # inside_barn.png (a wider room with two fenced hay stalls flanking an
    # open centre aisle) by stretching the art to the full 1920x1080 canvas
    # exactly as __init__ does below, overlaying a canvas-pixel grid, and
    # colour-thresholding the warm wood-plank brown to read its actual
    # bounds - the floor runs from the back wall (behind the hay stack/
    # window/barrel) down to the double-door threshold, inset a little on
    # both counts so the walls still read as solid at the floor's edges.
    WALK_AREA = (330, 100, 1590, 640)

    # Re-checked WALK_AREA's own top edge (the back wall, behind the hay
    # stack/window/barrel+pitchfork) the same way: at y=640 the hay bale and
    # the barrel both sample as still-above-the-line wood planking (e.g.
    # (217,141,97) a few pixels below the bale's own base at x=730) rather
    # than the floor already running under them, so nothing there needs its
    # own exclusion - the props sit entirely on the far side of this edge,
    # the same way the Barn Keeper's own footprint already does.

    # WALK_AREA's own left/right edges, re-checked against the current
    # inside_barn.png: the back wall's top corners angle inward (the room is
    # drawn as an octagon, matching the exterior roofline), and that angle
    # turns out not to pinch back out again lower down either - sampling the
    # stretched art at x 330-430 and x 1490-1590 reads as grass or painted
    # wall for WALK_AREA's whole height, not just a sliver at the very top
    # corners, so these two cuts span WALK_AREA[1]-WALK_AREA[3] rather than a
    # small triangle at the top alone.
    #
    # Re-verified fresh against the current art rather than trusted from the
    # prior pass: at x=420/1500 (just outside each cut) the stretched canvas
    # still reads as grass or the exterior corner post's cream trim the
    # whole way up (e.g. (235,174,128) at x=420,y=440), and at x=440/1480
    # (just inside) it reads as the stall's own fence/hay or the open aisle,
    # never grass or trim - so 430/1490 are still the right lines, neither
    # too conservative nor too lax.
    LEFT_WALL_CUT = (WALK_AREA[0], WALK_AREA[1], 430, WALK_AREA[3])
    RIGHT_WALL_CUT = (1490, WALK_AREA[1], WALK_AREA[2], WALK_AREA[3])

    # The two fenced hay stalls flanking the centre aisle (see WALK_AREA's
    # own comment above) - each rectangle covers one stall's fenced-off floor
    # (the fence rail, its post/gate, and the hay pile behind it), measured
    # the same way WALK_AREA was: stretch inside_barn.png to the full
    # 1920x1080 canvas and read the fence/hay pixels back. Nothing previously
    # stopped the boots walking straight through the open gate graphic and
    # into either pile of hay, so these are excluded from WALK_AREA like the
    # Barn Keeper's own footprint already is.
    LEFT_STALL = (410, 410, 790, 640)
    RIGHT_STALL = (1130, 410, 1510, 640)

    # Below each stall (y < 410, down to the door threshold at the bottom
    # of WALK_AREA) is that same stall's own closed front door, seen from
    # outside - a solid wall, not floor, flanked by grass that is visible
    # through the gap where the double doors stand open (the room is drawn
    # as if looked at from in front of those open doors, so the ground
    # either side of the doorway is still outside, not the barn's own
    # floor). Measured the same way as the rest of this file's cuts -
    # stretch inside_barn.png to the full 1920x1080 canvas and sample it
    # back - stepping a canvas-pixel grid down from y=410 (where LEFT_STALL/
    # RIGHT_STALL already take over) to WALK_AREA's own bottom edge: at
    # arcade y=100-220, x 330-800 (left) and 1120-1590 (right) read as grass
    # (green dominant, e.g. (96,155,13) at x=1100,y=100) rather than floor,
    # and from about y=220 up to 410 the same x columns read as the closed
    # door's red planks/cream cross-brace (e.g. (188,11,2) at x=420,y=400) -
    # never the open aisle's warm wood brown. The open aisle itself (the
    # door threshold EXIT_ZONE sits in) measures as real floor the whole way
    # down to y=100 inside roughly x 830-1090, comfortably either side of
    # EXIT_ZONE's own 840-1080 span, which is why these two cuts stop at
    # x=830/1090 rather than meeting in the middle - closing in any further
    # would start eating into EXIT_ZONE/ENTRY_AT.
    LEFT_DOOR_CUT = (410, WALK_AREA[1], 830, 410)
    RIGHT_DOOR_CUT = (1090, WALK_AREA[1], 1510, 410)

    # The doorway home, at the south wall - the same edge the player walks in
    # through, so leaving retraces the way in. The new double doors are still
    # centred on SCREEN_WIDTH / 2 and a similar width to the old art's, so this
    # keeps the same relative-to-WALK_AREA formula rather than hard-coding a
    # new rectangle; sized like FarmIslandScene's own BARN_DOOR_ZONE so the
    # "Hold E" gesture feels identical on both sides. Based on DOOR_THRESHOLD
    # rather than WALK_AREA[1] directly so it sits a bit further into the
    # room than the bare floor edge - nudged up off of it so the player
    # doesn't appear to be standing right in the doorway's own threshold.
    DOOR_THRESHOLD = WALK_AREA[1] + 40

    EXIT_ZONE = (SCREEN_WIDTH / 2 - 120, DOOR_THRESHOLD - 20,
                 SCREEN_WIDTH / 2 + 120, DOOR_THRESHOLD + 60)

    # Just inside the doorway, facing out - where the player appears on
    # entry, and where he is stood back at when leaving is decided.
    ENTRY_AT = (SCREEN_WIDTH / 2, DOOR_THRESHOLD + 40)

    # Where he stands: on the open aisle floor directly below the back wall's
    # centre window, between the two stalls rather than inside either one.
    # Measured the same way WALK_AREA above was - stretch inside_barn.png to
    # the full 1920x1080 canvas exactly as __init__ does, then read the
    # actual pixel colours back - rather than trusted to WALK_AREA's own
    # rectangle, because that rectangle is a simplified bound and the art
    # under the centre window is drawn with the same back-wall perspective
    # WALK_AREA's own comment warns about: a point inside the rectangle there
    # can still land on the wall instead of the floor if picked by eye alone.
    # Canvas (960, 560) - directly under the window's own centre, which
    # samples to the warm wood-plank brown (~(165, 77, 19)) rather than the
    # wall's red or the window's sky-blue - converts to this Arcade y via
    # SCREEN_HEIGHT - 560 = 520; x is unchanged since the canvas is only
    # flipped vertically. At that spot he clears the hay stack and the
    # barrel+pitchfork (both well to the sides, against the wall above the
    # floor line) and both stalls' fences (their nearest posts are roughly
    # 120px further out on either side at this depth) by a comfortable
    # margin, and clears ENTRY_AT (960, 180) and EXIT_ZONE (centred on y 140)
    # by a wide margin on the y axis alone - well past the ~150px margin his
    # original spot kept.
    # This is the only Barn-Keeper-related constant BarnInteriorScene itself
    # declares: his interaction radius (TALK_RADIUS) is a property of the
    # character, not the room, so it lives in barn_keeper.py next to his
    # other lookup constants and is imported from there (see the __init__
    # additions below) - the same split captain.py/FishIslandScene keep for
    # JETTY_SPOT vs. TALK_RADIUS.
    BARN_KEEPER_AT = (960, 520)

    FOOT_HALF_WIDTH = 15
    FOOT_AHEAD = 9
    FOOT_BEHIND = 4

    # The two stall cows, one per LEFT_STALL/RIGHT_STALL (see that pair's own
    # comment above). Tall enough to read as a big, solid animal next to the
    # 1.85x-scaled player (~159px) and the Barn Keeper (NPC HEIGHT=180),
    # clearly bigger than the coop's own chickens (FarmIslandScene's
    # CHICKEN_HEIGHT=52/ROOSTER_HEIGHT=60) - but still well short of either
    # stall's ~380x230px floor, so it can wander about inside one without
    # forever clipping the fence rails. Raised from 120: at that height,
    # standing at the stall's own vertical middle (the old start_y below) put
    # the cow's head only a little above its own feet-level hay, reading as
    # small for an animal meant to anchor a fenced pen. 150 was checked
    # against a one-off PIL composite (the real cow_holstein idle frame
    # pasted over inside_barn.png at the new start_y below, matching exactly
    # how WanderingAnimal/__init__ positions and scales it): the cow reads
    # as a solid, clearly-visible animal with its back and head rising
    # naturally above the hay toward the rail without its head poking out
    # past the fence's own top rail the way 165 did in the same composite.
    COW_HEIGHT = 150

    # Feet stay over the hay bedding, below the rear rail. Inset by
    # half the rendered frame width so the entire cow clears the side wall
    # and the aisle gate, including mirrored walking/grazing frames.
    COW_SETTINGS = DATA_DIR / "barn_cows.json"
    # Hoof-centre limits keep even the widest walking pose clear of gates.
    COW_SAFE_AREAS = {"holstein": (520, 435, 575, 485),
                      "brown": (1320, 435, 1420, 485)}
    COW_DEFAULT_AREAS = {"holstein": (525, 440, 575, 470),
                         "brown": (1330, 440, 1390, 470)}

    # Canvas pixels a second - slower than either chicken (CHICKEN_SPEED=26,
    # ROOSTER_SPEED=32): a cow pacing a small pen reads as shifting its
    # weight and grazing, not striding somewhere.
    COW_SPEED = 12.0
    MOO_FIRST_WAIT = (6.0, 12.0)
    MOO_WAIT = (14.0, 28.0)
    MOO_SECONDS = 2.5

    @classmethod
    def cow_settings(cls):
        try:
            with open(cls.COW_SETTINGS, encoding="utf-8") as source:
                settings = json.load(source)
        except (OSError, ValueError):
            settings = {}
        result = {}
        for name, fallback in cls.COW_DEFAULT_AREAS.items():
            entry = settings.get(name, {}) if isinstance(settings, dict) else {}
            try:
                area = tuple(float(v) for v in entry.get("area", fallback))
                left, bottom, right, top = area
                safe = cls.COW_SAFE_AREAS[name]
                if (not all(math.isfinite(v) for v in area)
                        or not (safe[0] <= left < right <= safe[2]
                                and safe[1] <= bottom < top <= safe[3])):
                    raise ValueError("area crosses a fence")
                start = tuple(float(v) for v in entry.get("start", ((left+right)/2, (bottom+top)/2)))
                if len(start) != 2 or not (left <= start[0] <= right and bottom <= start[1] <= top):
                    raise ValueError("start outside area")
                speed = float(entry.get("speed", cls.COW_SPEED))
                if not math.isfinite(speed) or not 0 <= speed <= 20:
                    raise ValueError("invalid speed")
            except (TypeError, ValueError, AttributeError):
                print(f"Invalid {name} cow settings; using its safe stall defaults.")
                area = fallback
                start = ((area[0]+area[2])/2, (area[1]+area[3])/2)
                speed = cls.COW_SPEED
            result[name] = (area, start, speed)
        return result

    # Matches the shared canvas camera's own zoom (1.0). The barn's own camera
    # still exists as a separate instance (see the class docstring) so it can
    # pan if a future background needs it to, but zooming in was tried and did
    # not suit the room's artwork, so this sits at parity with every other
    # scene's camera for now.
    CAMERA_ZOOM = 1.0

    @staticmethod
    def _load_fence_overlay(path):
        """One stall's fence overlay, sized onto the canvas exactly like
        self.background above - see LEFT_FENCE_OVERLAY's own comment.

        An empty SpriteList, not None, when the file is missing: on_draw can
        draw() it unconditionally either way, the same convention
        FarmIslandScene's own _load_overlay uses for the barn/rice-mill
        buildings."""
        sprites = arcade.SpriteList()
        if os.path.isfile(path):
            sprite = make_sprite(arcade.load_texture(path),
                                 SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
            sprite.width = SCREEN_WIDTH
            sprite.height = SCREEN_HEIGHT
            sprites.append(sprite)
        else:
            print(f"{os.path.relpath(path)} not found - that stall will "
                  "show a plain floor instead of its fence dressing.")
        return sprites

    def __init__(self, state: GameState = None, return_to=None):
        """`return_to` is the position (Arcade x, y) FarmIslandScene should
        stand the player at when he walks back out - the barn doors he
        entered through, not his original spawn, so the round trip reads as
        one doorway rather than a teleport."""
        super().__init__(state)
        self.return_to = return_to

        self.background = arcade.SpriteList()
        if os.path.isfile(BARN_INTERIOR_BACKGROUND):
            sprite = make_sprite(arcade.load_texture(BARN_INTERIOR_BACKGROUND),
                                 SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
            sprite.width = SCREEN_WIDTH
            sprite.height = SCREEN_HEIGHT
            self.background.append(sprite)
        else:
            print(f"{os.path.relpath(BARN_INTERIOR_BACKGROUND)} not found - "
                  "showing a plain floor instead.")

        # The two stalls' own fence overlays (see LEFT_FENCE_OVERLAY's own
        # comment above) - loaded and sized exactly like self.background
        # itself, each its own small SpriteList so on_draw can draw them
        # before the cows without touching self.background's own list.
        self.left_fence = self._load_fence_overlay(LEFT_FENCE_OVERLAY)
        self.right_fence = self._load_fence_overlay(RIGHT_FENCE_OVERLAY)

        art = get_character_art(self.state.character)
        self.character = BarnCharacter(art, *self.ENTRY_AT)
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)
        self.character.place_feet(*self.ENTRY_AT)
        self.character.face("south")
        self.character.update_animation(0.0)

        # The room's own camera - built the same way the shared canvas camera
        # is (pinned to the 1920x1080 canvas, viewport synced to the window),
        # but kept as a separate instance so zooming and panning it can never
        # leak into any other scene. Nothing outside this file ever reads or
        # writes self.barn_camera, so there is nothing to restore when the
        # player leaves - the camera simply goes away with the scene.
        self.barn_camera = make_canvas_camera(self.window)
        self.barn_camera.zoom = self.CAMERA_ZOOM
        self._update_barn_camera()

        self.prompt = HoldPrompt(label="Hold E to leave")
        self.music = get_farm_music()
        # M opens the travel map (sail to another island), Tab/I the checklist.
        self.journal = Journal(self, travel=True)

        # The Barn Keeper, standing to one side of the room
        # (game/locations/farm/barn_keeper.py has his art and lines). Built as an
        # NPC - the same shared base class Captain Hook and the Postman already
        # use - rather than a one-off sprite, so his footprint, idle breathing and
        # interaction radius come for free instead of being reinvented here.
        self.barn_keeper = NPC(*self.BARN_KEEPER_AT, name=SPEAKER, voice=VOICE,
                               lines=(), texture=get_barn_keeper_texture(),
                               interact_radius=TALK_RADIUS)
        self.cattle_prompt = HoldPrompt(label="Hold E to talk to the Barn Keeper")

        # Two cows, one per stall - the same WanderingAnimal state machine
        # the farm's own hens and rooster already use (game/locations/farm/animals.py),
        # confined to each stall's own fenced floor (LEFT_STALL/RIGHT_STALL,
        # already excluded from the player's own _can_stand) so neither cow
        # can ever collide with the player - no can_stand callback is needed
        # the way the farm's coop yard needs one, since the player can never
        # set foot in either stall to begin with.
        self.cows = []
        missing = []
        cow_settings = self.cow_settings()
        for root, name in (
            (COW_HOLSTEIN_FRAMES, "holstein"),
            (COW_BROWN_FRAMES, "brown"),
        ):
            frames = action_set(root, WanderingAnimal.TIMINGS, report=missing)
            if not frames.actions:
                print(f"no animation frames under {root} - expected "
                      "<action>/<action>_<facing>_<n>.png")
                continue
            wander_area, (start_x, start_y), speed = cow_settings[name]
            self.cows.append(BarnCow(
                frames, start_x, start_y, self.COW_HEIGHT, wander_area,
                can_stand=None, speed=speed, name=name))
        self.collection_popup = CollectionPopup()
        # self.dialogue is None exactly when nobody is talking - the same
        # convention farm/scene.py's own self.dialogue/talking uses, newly needed
        # here because this scene has never had a conversation before.
        self.dialogue = None
        self.cow_care = None
        self.beef_pending = False
        self.objective = FarmObjective()
        self.objective.update(0, self.state, inside_barn=True)
        self.ambient_moo = LoopingSoundEffect(str(SOUND_EFFECT_DIR / "cow_moo.mp3"), sound_scaled(50))
        self._moo_wait = random.uniform(*self.MOO_FIRST_WAIT)
        self._moo_remaining = 0.0

    def on_show_view(self):
        arcade.set_background_color(self.FLOOR)
        self.music.start()
        get_click_sound().load()

    # -- where the boots may go ------------------------------------------------
    @staticmethod
    def _inside(rect, x, y):
        left, bottom, right, top = rect
        return left <= x <= right and bottom <= y <= top

    def _can_stand(self, x, y):
        if self.barn_keeper.blocks(x, y):
            return False
        if any(cow.blocks(x, y) for cow in self.cows):
            return False
        if (self._inside(self.LEFT_STALL, x, y)
                or self._inside(self.RIGHT_STALL, x, y)
                or self._inside(self.LEFT_WALL_CUT, x, y)
                or self._inside(self.RIGHT_WALL_CUT, x, y)
                or self._inside(self.LEFT_DOOR_CUT, x, y)
                or self._inside(self.RIGHT_DOOR_CUT, x, y)):
            return False
        return self._inside(self.WALK_AREA, x, y)

    def _at_exit(self, x, y):
        left, bottom, right, top = self.EXIT_ZONE
        return left <= x <= right and bottom <= y <= top

    # -- talking to the Barn Keeper ---------------------------------------
    @property
    def talking(self):
        return self.dialogue is not None

    def _dismissed(self, _label):
        if self.beef_pending:
            self._collect_beef(_label)
            return
        self.dialogue = None

    def _talk_to_barn_keeper(self):
        """Hold-E completed near the Barn Keeper. First time: the offer, with
        its own Yes/Not-now choice. After he has been helped once
        (state.cattle_cared): a short acknowledgement with no choices - the
        beef has already been paid out, so there is nothing left to ask for."""
        self.controls.clear()
        if self.state.cattle_cared:
            self.dialogue = DialogueBox(REPEAT, (), self._dismissed,
                                        speaker=SPEAKER, voice=get_voice(VOICE))
            return
        self.dialogue = DialogueBox(OFFER, [ACCEPT_OPTION, DECLINE_OPTION],
                                    self._barn_keeper_chosen,
                                    speaker=SPEAKER, voice=get_voice(VOICE))

    def _barn_keeper_chosen(self, label):
        """Accepting opens the interactive cow-care popup."""
        self.dialogue = None
        self.controls.clear()
        if label == ACCEPT_OPTION and not self.state.cattle_cared:
            self.cow_care = CowCarePopup(self.cows, self._care_finished)

    def _care_finished(self, completed):
        self.cow_care = None
        self.controls.clear()
        if completed and not self.state.cattle_cared and not self.beef_pending:
            self.beef_pending = True
            self.dialogue = DialogueBox(THANKS, (), self._collect_beef,
                                        speaker=SPEAKER, voice=get_voice(VOICE))

    def _collect_beef(self, _label):
        """Hand over the reward after the keeper's thanks are dismissed."""
        self.dialogue = None
        self.controls.clear()
        if self.beef_pending and not self.state.cattle_cared:
            self.beef_pending = False
            self.state.cattle_cared = True
            self.state.inventory.beef += 1
            self.collection_popup.show(beef_texture(), BEEF_LABEL)

    # -- the room's own camera -------------------------------------------------
    def _update_barn_camera(self):
        """Follow the player, but never let the zoomed view show outside the
        room's own walk area - the room has no painted mask to clamp against,
        so WALK_AREA (the floor the boots are already fenced into) stands in
        for "the barn interior" here."""
        # width/height already divide out the zoom, so these are the true
        # world-space span currently visible, not the raw pixel viewport.
        half_width = self.barn_camera.width / 2
        half_height = self.barn_camera.height / 2

        target_x, target_y = self.character.feet

        left, bottom, right, top = self.WALK_AREA
        min_x, max_x = left + half_width, right - half_width
        min_y, max_y = bottom + half_height, top - half_height

        # If the zoomed view is wider/taller than the room along an axis,
        # min ends up past max - rather than let that inverted clamp fight
        # itself, centre the camera on the canvas's own middle along that
        # axis, matching where the background art and the shared
        # canvas_camera are both centred. WALK_AREA isn't necessarily
        # centred on the canvas itself, so centring on it instead would
        # leave the camera off from where the room is actually drawn.
        if min_x <= max_x:
            cam_x = min(max(target_x, min_x), max_x)
        else:
            cam_x = SCREEN_WIDTH / 2
        if min_y <= max_y:
            cam_y = min(max(target_y, min_y), max_y)
        else:
            cam_y = SCREEN_HEIGHT / 2

        self.barn_camera.position = (cam_x, cam_y)

    # -- leaving -----------------------------------------------------------
    def _leave(self):
        get_barn_door_sound().play()
        leave_barn(self)

    # -- input ----------------------------------------------------------------
    def on_key_press(self, key, modifiers):
        if self.cow_care:
            self.cow_care.on_key_press(key)
            return
        if self.talking:
            if self.dialogue.options:
                if key == arcade.key.E:
                    self.dialogue.choose(self.dialogue.picked)
                else:
                    self.dialogue.on_key_press(key)
            else:
                if key == arcade.key.ESCAPE:
                    self._dismissed(None)
                elif key in (arcade.key.E, arcade.key.ENTER, arcade.key.RETURN):
                    if self.dialogue.finished:
                        self._dismissed(None)
                    else:
                        self.dialogue.skip()
            return
        if not self.pause.active and self.journal.on_key_press(key):
            return
        if self.pause.on_key_press(key, modifiers):
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == ROD:
            self.character.carry_rod(not self.character.rod_out)


    def on_mouse_motion(self, x, y, dx, dy):
        if self.cow_care:
            self.cow_care.on_mouse_motion(x, y)
            return
        if self.journal.on_mouse_motion(x, y):
            return
        if self.talking:
            self.dialogue.on_mouse_motion(x, y)
            return
        self.pause.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.cow_care:
            self.cow_care.on_mouse_press(x, y, button)
            return
        if self.journal.on_mouse_press(x, y, button):
            return
        if self.talking and self.dialogue.options:
            self.dialogue.on_mouse_press(x, y, button)
            return
        if self.talking:
            if button == arcade.MOUSE_BUTTON_LEFT:
                if self.dialogue.finished:
                    self._dismissed(None)
                else:
                    self.dialogue.skip()
            else:
                self.dialogue.on_mouse_press(x, y, button)
            return
        self.pause.on_mouse_press(x, y, button, modifiers)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.cow_care:
            self.cow_care.on_mouse_drag(x, y)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.cow_care:
            self.cow_care.on_mouse_release(x, y, button)

    def on_hide_view(self):
        self.ambient_moo.stop()
        self._moo_remaining = 0.0
        if self.cow_care:
            self.cow_care.stop_brushing()

    def _update_ambient_moo(self, dt):
        if (not self.cows or self.pause.active or self.journal.active
                or self.talking or self.cow_care):
            self.ambient_moo.stop()
            if self._moo_remaining:
                self._moo_wait = random.uniform(*self.MOO_WAIT)
            self._moo_remaining = 0.0
            return
        if self._moo_remaining > 0:
            self._moo_remaining = max(0, self._moo_remaining - dt)
            if self._moo_remaining == 0:
                self.ambient_moo.stop()
            return
        self._moo_wait -= dt
        if self._moo_wait <= 0:
            self.ambient_moo.volume = sound_scaled(random.uniform(40, 55))
            self.ambient_moo.set_active(True)
            self._moo_remaining = self.MOO_SECONDS
            self._moo_wait = random.uniform(*self.MOO_WAIT)

    # -- the frame ------------------------------------------------------------
    def on_update(self, dt):
        self.music.keep_going(dt)
        self.objective.update(dt, self.state, inside_barn=True, beef_pending=self.beef_pending)
        self._update_ambient_moo(dt)
        if self.cow_care:
            self.cow_care.update(dt)
            return
        if self.journal.active:
            self.journal.update(dt)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return
        if self.pause.active:
            return
        if self.talking:
            self.dialogue.update(dt)
            self.barn_keeper.update(dt)        # he still breathes while spoken to
            for cow in self.cows:
                cow.update(dt)                 # ...and the cows keep wandering/grazing
            self.collection_popup.update(dt)   # ...and the banner keeps playing
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return
        self.controls.update(dt)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self._can_stand,
                            running=self.controls.running)
        self.character.update_animation(dt)
        # React to this frame's movement, the same order FarmIslandScene
        # already updates its own dependents in after moving the character.
        self._update_barn_camera()
        self.barn_keeper.update(dt)
        for cow in self.cows:
            cow.update(dt)
        self.collection_popup.update(dt)   # keep the banner playing out here too

        near = self._at_exit(*self.character.feet)
        if self.prompt.update(dt, near, self.controls.interact_seconds):
            self._leave()

        near_keeper = (not self.collection_popup.active
                       and self.barn_keeper.in_range(*self.character.feet))
        if self.cattle_prompt.update(dt, near_keeper, self.controls.interact_seconds):
            self._talk_to_barn_keeper()

    def on_draw(self):
        self.clear()
        # World content - the background and the player - goes through the
        # room's own zoomed, player-following camera.
        with self.barn_camera.activate():
            if self.background:
                self.background.draw()
            # The fence overlays, underneath the cows unconditionally (see
            # LEFT_FENCE_OVERLAY's own comment) - background-level dressing
            # drawn before self.characters too, since the player can never
            # set foot in either stall to begin with (LEFT_STALL/RIGHT_STALL's
            # own exclusion from _can_stand) and so never needs to be drawn
            # behind this rail at all.
            self.left_fence.draw()
            self.right_fence.draw()
            self.barn_keeper.draw_shadow()
            for cow in self.cows:
                cow.draw_shadow()
            self.character.draw_shadow()
            self.barn_keeper.draw()
            for cow in self.cows:
                cow.draw()
            self.characters.draw()

        # UI goes through the shared, always-zoom-1, always-centred canvas
        # camera instead, so it stays a fixed, legible size and position on
        # screen regardless of how the room's own camera is zoomed or panned.
        with self.window.canvas_camera.activate():
            if not (self.cow_care or self.talking or self.journal.active or self.pause.active):
                self.objective.draw()
            if not self.journal.active:
                self.prompt.draw(SCREEN_WIDTH / 2, self.EXIT_ZONE[3] + 30)
                if not self.talking:
                    screen_point = self.barn_camera.project(self.barn_keeper.label_point)
                    canvas_point = self.window.canvas_camera.unproject(
                        (screen_point.x, screen_point.y))
                    self.cattle_prompt.draw(canvas_point.x, canvas_point.y)
            draw_location_title("Barn")
            draw_key_hints(self.FOOTER)
            self.journal.draw()
            if self.talking:
                self.dialogue.draw()
            self.collection_popup.draw()
            self.pause.draw()
            if self.cow_care:
                self.cow_care.draw()
