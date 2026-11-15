"""
[Member 3] Scene 3 - the farming island.

Per the planned location workload, this scene is where Shotei comes ashore to
collect rice, vegetables, eggs and beef. This is the opening slice of it: the
island itself, with the player walking its paths.

What is here:
  - the painted map and most of its collision, from game/shared/art.py's
    FarmBackdrop. The sea, the shoreline and the pond are read out of the
    picture's own pixels, and the other buildings are blocked by rectangle.
  - the barn's collision, taken at ground level only from
    game/locations/farm/colliders.py, so the player can walk on the grass behind it
    without being stopped by its roof.
  - a small hitbox around the player's boots rather than a single point, so he
    cannot clip a shoulder into a wall.
  - depth sorting against the barn and the rice mill: assets/items/overlays/
    barn_overlay.png and rice_mill_overlay.png are laid over the map, and the
    player is drawn either under or over each one depending on which side of
    that building's own ground line his boots are on. Walk up behind either
    building and it hides him; come round the front and he passes before it.
    Each building is tested independently, so he can be behind one and in
    front of the other in the same frame.
  - the shared player, controls and pause overlay from game/shared/

  - the static obstacles - tree trunks and fence sections - from
    assets/data/farm_obstacles.json via game/shared/world/collision.py. Trunks only, so a
    canopy never blocks the grass under it, and the coop fence is a rectangle
    per section with its gateway left open. What each kind does is declared
    once in that module's OBJECT_TYPES registry, not branched on here.
  - the flock: three hens and a rooster from game/locations/farm/animals.py, wandering the
    coop yard. Solid, so the player bumps into them, and depth sorted per bird
    off its current feet rather than a fixed line, because they move.
  - per-object foreground overlays, from game/shared/world/overlays.py. Any tree or
    building carrying overlay art gets its own depth layer sorting against its
    own ground line, so a canopy hides the player only when he is behind that
    particular tree. The art is attached to an object's id, never to its kind.
  - entering the barn: hold E at farm_colliders.BARN_DOOR_ZONE, the paving
    strip in front of its doors, to switch to game/locations/farm/barn.py. Leaving
    there returns here with the player stood back at the same doors, via
    spawn_at, rather than back at his original spawn point.
  - the Barn Keeper, inside the barn (game/locations/farm/barn_keeper.py,
    built as a game/shared/world/npc.py NPC the same way Captain Hook is):
    hold E near him and choose Brush the cows to open the care popup.
    Brush both cows to completion to receive one state.inventory.beef;
    cancelling gives no reward. Returning after completion gets a short
    acknowledgement instead of the offer again.
  - collecting eggs: walk up to a hen and hold E to add one to
    state.inventory.eggs and play the "Egg Collected!" banner
    (game/shared/widgets/collection.py). Each Hen has her own ready/cooldown state
    (game/locations/farm/animals.py, Hen.EGG_COOLDOWN_SECONDS) - collecting from one does
    not affect the others, and the prompt tracks whichever hen the player is
    currently in range of.
  - grinding rice: hold E at farm_colliders.RICE_MILL_ZONE, the mill's own
    paved forecourt (a fixed approach, the same shape as the barn door's
    zone), to turn one state.inventory.paddy_rice into one
    state.inventory.processed_rice right away. A vibrate-and-dust "machine
    running" effect (_update_mill_vibrate/_spawn_mill_dust) plays for
    MILL_RUN_DURATION first, its SFX cut to match, and only once that has
    finished does the "Rice Collected!" banner show - the grind is
    guaranteed the moment the hold completes, but its celebration waits for
    the animation. Holding E with no paddy in hand gets a one-line flavour
    message instead, and touches nothing.

Debug keys:
  F1  tint everywhere the painted mask forbids (the whole-island view)
  F3  outline every collider: the building footprints, the door zone, the
      static obstacles coloured by kind, the player's foot hitbox and each
      building's depth sorting line
  F4  open the collider editor - draw, move, resize, retype, assign overlay
      art and save, all with the mouse (dev/collider_editor.py)
  F6  the object view: every object's collision rectangle, its id and type,
      which ones carry overlay art, their sorting boundaries, and which the
      player is currently behind

What is deliberately NOT here yet:
  - canopy art for the other trees. One test tree is wired up
    (tree_overlay.png); the rest are collision-only until their art exists.
    Attaching it is an F4 job, not a code change - select the tree, press O.
  - additional minigames for the plot, rice mill and coop. The rice mill
    currently processes paddy directly; the barn has its own interactive
    brushing minigame in cow_care.py.
  - collision on the rocks and crates. Draw them in with F4.

Launched directly by run_farm.py, and constructed with the shared GameState
so it can also be reached from the scene before it.
"""

import math
import os
import random

import arcade

from game.gameplay import GameplayScene

from game.app.travel import enter_barn
from game.locations.farm.animals import Hen, Rooster, WanderingAnimal, action_set
from game.locations.farm.backdrop import get_farm_backdrop
from game.locations.farm.waterfall import FarmWaterfalls
from game.locations.farm.butterflies import FarmButterflies
from game.locations.farm.birds import DistantBirds
from game.locations.farm.objective import FarmObjective
from game.locations.farm.surf import FarmSurf
from game.locations.farm.lighting import FarmSunRays
from game.locations.farm.captain import make_captain, captain_line, SAIL_OPTION, STAY_OPTION
from game.shared.art import make_sprite
from game.shared.audio import (
    get_click_sound,
    get_farm_music,
    get_water_sound,
    get_rice_mill_sound,
    get_barn_door_sound,
)
from game.shared.world.collision import ColliderLayer
from game.shared.world.overlays import OverlayLibrary
from game.app.constants import (
    BARN_OVERLAY,
    HEN_FRAMES,
    ROOSTER_FRAMES,
    FARM_OBSTACLES_JSON,
    RICE_MILL_OVERLAY,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from game.shared.player.controls import INTERACT, JUMP, ROD
from game.locations.farm.farming import (
    CROPS,
    PlotTile,
    harvested_texture,
    rice_texture,
    water_hint_texture,
)
from game.shared.widgets.sparkle import draw_sparkle
from game.shared.player.character import DirectionalCharacter
from game.shared.player.art import get_character_art
from game.app.session import GameState
from game.locations.farm import colliders as farm_colliders
from game.locations.farm.art import egg_texture
from game.shared.dialogue.voice import get_voice
from game.shared.widgets.collection import CollectionPopup
from dev.collider_editor import ColliderEditor
from game.shared.dialogue.box import DialogueBox
from game.shared.text import draw_location_title
from game.shared.widgets.hints import draw_key_hints
from game.shared.journal.hotkeys import Journal
from game.shared.interaction import HoldPrompt
from game.shared.widgets.menu import (
    draw_dithered_ground,
    draw_gradient_sky,
    draw_readable_text,
)


class FarmIslandScene(GameplayScene):
    """Momoshima's neighbour: the farming island, walked end to end."""

    FOOTER = ("WASD walk - Hold SHIFT to run - Hold E at the barn/nest/plot - SPACE hop - "
              "M map - TAB/I checklist - "
              "F1 mask - F3 colliders - F4 edit - F6 objects - ESCAPE pause")

    # The sea the map is painted on, used as the clear colour so the edges
    # match if the picture ever fails to load.
    SEA = (38, 122, 150)

    # Only used if the painting is missing: with no mask to ask, the boots
    # need some bound or they walk off the canvas.
    FALLBACK_AREA = (250, 130, 1660, 900)

    # Where the player comes ashore, in Arcade coordinates (y up). The
    # backdrop's own START is the dirt crossroads by the rice mill and is
    # known to be walkable, so it doubles as the spawn.
    START_AT = (975, 480)

    # The player's collision hitbox: a small rectangle about his boots, not
    # his sprite. His drawing is ~100px tall and includes a straw hat; testing
    # all of that against a wall would stop him a hat's height short of it.
    # Measured out from the feet point game/shared/player/art.py reports.
    FOOT_HALF_WIDTH = 15   # either side of the boots
    FOOT_AHEAD = 9         # in front of them (downhill, towards the camera)
    FOOT_BEHIND = 4        # and behind

    MASK_KEY = arcade.key.F1
    FOOTPRINT_KEY = arcade.key.F3
    EDITOR_KEY = arcade.key.F4
    OBJECT_KEY = arcade.key.F6

    # Debug colours.
    FOOTPRINT_INK = (255, 40, 40)
    ZONE_INK = (90, 220, 255)
    HITBOX_INK = (255, 232, 90)
    DEPTH_INK = (170, 120, 255)
    OBJECT_INK = (150, 200, 235)        # a registered object
    OBJECT_ART_INK = (120, 240, 170)    # ...one that also has overlay art
    ANIMAL_INK = (255, 200, 120)

    # The coop pen's open yard, in canvas pixels with y DOWNWARDS: the ground
    # the birds are allowed to wander. Taken from the fence colliders - inside
    # the west rail (x>400) and the east rail (x<686), below the north rail
    # (y>216) and above the south rails (y<340) - and kept a little inside them
    # so a bird's whole body stays in the pen rather than its feet only.
    #
    # It deliberately stops short of the gate gap, so the flock mills about in
    # the yard instead of escaping down the path.
    COOP_YARD = (412, 280, 676, 336)

    # Where each bird starts, and what it is. Feet, y DOWNWARDS. The coop
    # building is blocked out to y 272, so these all sit south of it.
    # Add a line to put another bird in the pen; "hen" and "rooster" are the
    # kinds wired up in _add_flock().
    FLOCK = (
        ("hen", 470, 300),
        ("rooster", 610, 330),
    )
    # Drawn heights in canvas pixels. Shotei is about 96 tall, so a hen at 52
    # is knee-high and the rooster stands a little over her knee - big enough
    # to read as an animal rather than a detail.
    CHICKEN_HEIGHT = 52
    ROOSTER_HEIGHT = 60
    # Canvas pixels a second. An unhurried pecking pace; the rooster struts
    # slightly faster.
    CHICKEN_SPEED = 26.0
    ROOSTER_SPEED = 32.0

    def __init__(self, state: GameState = None, spawn_at=None):
        """`spawn_at` overrides START_AT with an Arcade (x, y) - used when
        coming back out of the barn, so the player reappears at its doors
        rather than back at his original spawn point."""
        super().__init__(state)
        self._spawn_override = spawn_at

        # One player per track for the whole run, so the music survives this
        # scene being rebuilt - which happens on every trip out and back.
        self.music = get_farm_music()

        # The map, its sea/land masks and its surf, read once per run.
        # None if the picture is missing, which drops the scene back to the
        # painted backdrop and the rectangular bound above.
        self.island = get_farm_backdrop()
        self.captain = make_captain()
        self.captain_prompt = HoldPrompt(label="Hold E to talk to Captain Hook")
        self.waterfalls = FarmWaterfalls() if self.island else None
        self.farm_surf = FarmSurf(self.island) if self.island else None
        self.butterflies = FarmButterflies()
        self.objective = FarmObjective()
        self.objective.update(0, self.state)
        self.distant_birds = DistantBirds()
        self.sun_rays = FarmSunRays()
        # The falls, animated out of the map's own pixels rather than from new
        self.mask_overlay = None    # built the first time F1 is pressed
        self.show_mask = False
        self.show_footprints = False
        self.show_objects = False

        # The barn on its own, transparent everywhere else, drawn either under
        # or over the player depending on which side of its ground line he is
        # standing. The background already contains the barn, so this is a
        # second copy of the same pixels laid exactly on top of the first -
        # which is why it is invisible until the player walks behind it.
        #
        # Alignment: the overlay is 1672x941, the same layout as the map, and
        # that is exactly 16:9. Sized to the canvas it therefore lands pixel
        # for pixel on the copy already painted into the background, which
        # cover-crops to the same 1920x1080 with nothing trimmed. Drawn inside
        # the canvas camera like everything else, so it follows the map under
        # window scaling, fullscreen, or a camera move.
        self.barn = self._load_overlay(BARN_OVERLAY, "the barn")
        self.rice_mill = self._load_overlay(RICE_MILL_OVERLAY, "the rice mill")

        # Every overlay, paired with the test that says whether the player's
        # feet are behind it. Order does not matter between entries - each
        # overlay is transparent everywhere but its own subject, so two never
        # fight over the same pixel - only between an overlay and the player
        # standing at it.
        #
        # A list, not a tuple, so tree canopies can be registered here when
        # their art arrives: see add_depth_layer() below. The sorting boundary
        # trees will need already exists - every Collider knows its own
        # ground_y - so that is a one-line addition rather than new machinery.
        self._manual_layers = []
        self.object_overlays = []
        self.add_depth_layer(self.barn, farm_colliders.behind_barn)
        self.add_depth_layer(self.rice_mill, farm_colliders.behind_rice_mill)

        # The long tail of small obstacles - tree trunks, fence sections,
        # crates - as editable data rather than code. See game/shared/world/collision.py
        # for why these are a file and the buildings are not.
        self.obstacles = ColliderLayer.load(FARM_OBSTACLES_JSON)

        # Whichever of those objects carry overlay art get the same treatment
        # the barn and the mill already have, one object at a time. Each sorts
        # against its OWN ground line, so a canopy hides the player only when
        # he is behind that particular tree - which is why an overlay is
        # attached to a tree's id and not to the kind "tree".
        self.overlay_art = OverlayLibrary()
        self.reload_object_overlays()

        # The editor tells the scene when it has attached or removed overlay
        # art, so a canopy starts working the moment it is assigned rather
        # than on the next run.
        self.editor = ColliderEditor(
            self.obstacles,
            on_overlay_changed=self.reload_object_overlays,
            overlay_art=self.overlay_art)

        # The flock. Each bird is solid, wanders the yard, and is depth sorted
        # off its own feet - which move, so the sort is read live rather than
        # captured.
        self.animals = []
        self._add_flock()

        art = get_character_art(self.state.character)
        # Put the boots down somewhere they are actually allowed to be: the
        # spawn is snapped onto the mask rather than trusted, so a retuned
        # obstacle list can never strand the player inside a building.
        start = self._spawn_override or self.START_AT
        if self.island:
            start = self.island.nearest_land(*start)
        self.character = DirectionalCharacter(art, *start)
        # Through a SpriteList: a bare Sprite has no draw() of its own in
        # Arcade 3, so a character outside a list simply never appears.
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)
        self.character.place_feet(*start)
        self.character.update_animation(0.0)


        # The barn's front door: a "Hold E" prompt over BARN_DOOR_ZONE, the
        # paving strip that zone has been reserved for since the barn's
        # collision was first measured (see game/locations/farm/colliders.py).
        self.barn_door_prompt = HoldPrompt(label="Hold E to enter the barn")

        # The rice mill's own forecourt: the same fixed Hold-E shape as the
        # barn door, offered over farm_colliders.RICE_MILL_ZONE rather than
        # the plot's any-side proximity check - like the barn, the mill only
        # has one face a player would ever approach from.
        self.mill_prompt = HoldPrompt(label="Hold E to grind paddy")

        # Eggs come from the hens directly now: walk up to one and hold E.
        # Each Hen tracks her own egg_ready/egg_cooldown (game/locations/farm/animals.py), so
        # this is one prompt shared across however many hens are in the pen,
        # aimed at whichever one the player is currently in range of - not a
        # fixed nest with a single shared wait.
        self.egg_prompt = HoldPrompt(label="Hold E to collect egg")
        self._egg_target = None    # the Hen currently in range, if any
        self.collection_popup = CollectionPopup()

        # A tap of E at a bird that is not offering the hold prompt - a hen
        # still on her cooldown, or a rooster, who never lays at all - gets a
        # line of chatbox flavour instead of nothing. This is a modal
        # DialogueBox containing a single line with no choices:
        # self.dialogue is None exactly when nobody is talking.
        self.dialogue = None

        # The tilled plot: four beds (game/locations/farm/farming.py's PlotTile), tended
        # from a fixed standing spot rather than walked up to one at a time -
        # see _try_flavor_line's counterpart below, plot_prompt. Hold E at
        # the plot opens tending mode; walking is frozen and the movement
        # keys become a cursor moving between the four PLOT_TILES instead.
        self.plot_tiles = [PlotTile(tile.label)
                           for tile in farm_colliders.PLOT_TILES]
        self.plot_prompt = HoldPrompt(label="Hold E to tend the plot")
        # M opens the travel map (sail to another island), Tab/I the checklist.
        self.journal = Journal(self, travel=True)
        self.tending = False
        self.tile_cursor = 0     # index into plot_tiles / PLOT_TILES
        # What the open dialogue is FOR, since the same self.dialogue slot
        # now serves three different conversations (cooldown/rooster
        # flavour, a tile's action menu, and the crop picker) and each one's
        # on_choose needs to know which tile it was opened for.
        self._dialogue_tile = None

        # Droplets falling onto a tile just watered - one burst per Water
        # choice, gone by the time WATER_SFX_DURATION has played out. Each
        # entry is (cx, top_y, bottom_y, seed, born_at); position is only
        # ever read at the moment the burst starts, so a tile is still shown
        # being watered at the spot it was in even if the player has since
        # moved the cursor off it.
        self._water_splashes = []

        # The rice mill's own "machine running" effect: an elapsed-time
        # deadline rather than a bool, the same idea egg_ready's cooldown
        # timers use, so the vibrate/dust play for exactly MILL_RUN_DURATION
        # after a grind without a separate timer to tick down. _mill_dust
        # holds the dust puffs themselves, same shape as _water_splashes -
        # a list of dicts each carrying its own "born" timestamp read
        # against self.elapsed.
        self._milling_until = 0.0
        self._mill_dust = []
        # When the next dust burst is due while a grind is running - see
        # _spawn_mill_dust/on_update. A single burst faded out well before
        # MILL_RUN_DURATION ended once that was stretched past a couple of
        # dust puffs' own MILL_DUST_DURATION, so bursts are re-seeded on a
        # timer for as long as the machine keeps shaking rather than just
        # once at the start.
        self._mill_next_dust_at = 0.0
        # A second, finer layer over the big dust puffs above: tiny grit
        # specks that fly outward and settle, like sand/husk being thrown
        # off the grinding wheel rather than a soft cloud drifting up. Kept
        # as its own list rather than folded into _mill_dust because the
        # two move completely differently (an outward+falling arc here vs.
        # a straight rise there) and drawing them the same way would lose
        # that distinction.
        self._mill_sand = []
        # Whether a grind is currently waiting on its own vibrate/dust
        # effect to finish before the "Rice Collected!" banner shows - see
        # _use_rice_mill. Unlike the harvest/egg banners (which celebrate
        # something that already happened), the mill's effect is the
        # visible "machine working" beat and the banner is held back until
        # it has played out, so the grind reads as animation-then-reward
        # rather than reward-then-animation.
        self._mill_pending_popup = False

    def on_show_view(self):
        arcade.set_background_color(self.SEA)
        # Started here rather than in __init__ because on_show_view runs again
        # when the scene is resumed from the pause overlay's Settings or Guide
        # screens, and the music should pick back up on the way in. start() on
        # an already-running track is a no-op.
        self.music.start()
        # Read the click now, so the first button press is not the one that
        # waits for the disk.
        get_click_sound().load()

    def add_depth_layer(self, sprites, behind_test):
        """Register an overlay that is not driven by the obstacle file - the
        barn and the rice mill, whose footprints live in code."""
        self._manual_layers.append((sprites, behind_test))

    @property
    def _yard_area(self):
        """COOP_YARD in Arcade coordinates: (left, bottom, right, top)."""
        left, top, right, bottom = self.COOP_YARD
        return (left, SCREEN_HEIGHT - bottom, right, SCREEN_HEIGHT - top)

    def _animal_can_stand(self, animal, x, y):
        """Where a bird may put its feet.

        The same ground the player is held to - the painted mask, the building
        footprints, the fences - plus two rules of its own: it will not stand
        inside another bird, and it will not stand on the player.

        That last one matters because the birds are solid. Without it one could
        walk into the player and leave him inside its footprint, unable to step
        out of something that is also refusing to let him through."""
        if not self._ground_ok(x, y):
            return False
        # Footprint against footprint, not feet against footprint: a rooster is
        # wider than a hen, and the asymmetric test let it park close enough
        # that the hen's feet ended up inside its box.
        proposed = animal.footprint_at(x, y)
        for other in self.animals:
            if other is animal:
                continue
            if animal.boxes_overlap(proposed, other.footprint):
                return False
        # The player's own foot box, treated as occupied, so a bird cannot walk
        # into him and leave him standing inside something solid.
        feet_x, feet_y = self.character.feet
        player_box = (feet_x - self.FOOT_HALF_WIDTH,
                      feet_y - self.FOOT_AHEAD,
                      feet_x + self.FOOT_HALF_WIDTH,
                      feet_y + self.FOOT_BEHIND)
        return not animal.boxes_overlap(proposed, player_box)

    def _add_flock(self):
        """Put the birds in the yard.

        One depth layer per bird, and the test reads the bird's CURRENT feet
        rather than a captured line, because unlike a barn a hen moves - a fixed
        boundary would sort it by where it started.

        Frames are loaded once per kind and shared by every bird of that kind;
        each bird keeps only its own state machine and timers."""
        missing = []
        art = {
            "hen": (Hen, HEN_FRAMES, self.CHICKEN_HEIGHT, self.CHICKEN_SPEED),
            "rooster": (Rooster, ROOSTER_FRAMES, self.ROOSTER_HEIGHT,
                        self.ROOSTER_SPEED),
        }
        for kind, x, y_down in self.FLOCK:
            species, root, height, speed = art[kind]
            frames = action_set(root, WanderingAnimal.TIMINGS, report=missing)
            if not frames.actions:
                print(f"no animation frames under {root} - expected "
                      "<action>/<action>_<facing>_<n>.png")
                continue
            bird = species(frames, x, SCREEN_HEIGHT - y_down, height,
                           self._yard_area,
                           can_stand=self._animal_can_stand,
                           speed=speed, name=kind)
            # Said at load rather than discovered later: a starting position
            # inside another bird or off the walkable ground would look like a
            # wandering bug when it is really a typo in FLOCK.
            if self.island and not self.island.is_land(x, bird.y):
                print(f"{kind} at {x},{y_down} is not on walkable ground - "
                      "check FLOCK against the coop fence.")
            clash = next((other.name for other in self.animals
                          if bird.boxes_overlap(bird.footprint,
                                                other.footprint)), None)
            if clash:
                print(f"{kind} at {x},{y_down} starts inside the {clash} - "
                      "move one of them in FLOCK.")
            self.animals.append(bird)
            self.add_depth_layer(bird.sprites, lambda feet_y, b=bird:
                                 feet_y > b.y)

    def reload_object_overlays(self):
        """Rebuild the overlays taken from the obstacle file.

        Called at load, and again whenever the editor attaches or clears an
        object's art. Cheap: OverlayLibrary caches textures per file, so this
        rebuilds SpriteLists rather than re-reading PNGs."""
        self.object_overlays = self.overlay_art.layers_for(self.obstacles)

    @property
    def _depth_layers(self):
        """Every overlay, paired with the test that says the player's feet are
        behind it: the buildings written in code, then the objects read from
        the file.

        A property rather than a stored list so that editing an object's art
        cannot leave a stale layer behind. Order within the sequence does not
        matter - the draw method sorts by ground line - but objects come last
        so the file can never shadow a building."""
        return list(self._manual_layers) + [
            (sprites, collider.behind)
            for collider, sprites in self.object_overlays]

    @staticmethod
    def _load_overlay(path, name):
        """One building's overlay, sized onto the canvas exactly like the
        background it is drawn over.

        A building's overlay is a second copy of pixels already painted into
        the background, so it is invisible except where the player's draw
        order puts him between the two copies. Alignment is automatic: the
        overlay is drawn to the same 1672x941 layout as the map (this
        project's asset convention for anything meant to line up with it),
        and that is exactly 16:9, so sizing it to the canvas lands it pixel
        for pixel on the background's own copy, under window scaling,
        fullscreen, or a camera move - the same guarantee FarmBackdrop
        relies on for the map itself.

        An empty SpriteList, not None, when the file is missing: the caller
        can draw() and iterate it unconditionally either way."""
        sprites = arcade.SpriteList()
        if os.path.isfile(path):
            sprite = make_sprite(arcade.load_texture(path),
                                 SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
            sprite.width = SCREEN_WIDTH
            sprite.height = SCREEN_HEIGHT
            sprites.append(sprite)
        else:
            print(f"{os.path.relpath(path)} not found - "
                  f"the player will not pass behind {name}.")
        return sprites

    # -- where the boots may go ----------------------------------------------
    def _foot_box(self, x, y):
        """The corners and centre of the hitbox around a boots position.

        Five points rather than the full rectangle: a wall is never thinner
        than the gap between them, so testing the corners is enough, and it
        keeps this to five mask lookups per attempted step."""
        west, east = x - self.FOOT_HALF_WIDTH, x + self.FOOT_HALF_WIDTH
        south, north = y - self.FOOT_AHEAD, y + self.FOOT_BEHIND
        return ((x, y),
                (west, south), (east, south),
                (west, north), (east, north))

    def _standable(self, x, y):
        """One point, for the PLAYER: the static ground, plus the livestock.

        Split from _ground_ok so the birds can use the same ground rules
        without asking about each other through this method - they have their
        own, in _animal_can_stand."""
        if not self._ground_ok(x, y):
            return False
        return not any(animal.blocks(x, y) for animal in self.animals)

    def _ground_ok(self, x, y):
        """One point, asked of all three static collision sources; every one of
        them has to agree before the boots may land.

        They are kept apart on purpose, because they are authored differently
        and change for different reasons: the mask is read out of the artwork,
        the building footprints are written in code because there are a few,
        and the static obstacles are drawn with the mouse because there are
        dozens. Cheapest test first - the two rectangle lists are a handful of
        comparisons, the mask is an array lookup."""
        if farm_colliders.blocks(x, y):
            return False
        if self.obstacles.blocks(x, y):
            return False
        if self.island:
            return self.island.is_land(x, y)
        left, bottom, right, top = self.FALLBACK_AREA
        return left <= x <= right and bottom <= y <= top

    def _can_stand(self, x, y):
        """The callback DirectionalCharacter.walk() already expects, handed
        the boots' would-be position.

        Nothing in game/shared/player/art.py changes: walk() still tries the full step,
        then each axis on its own, so diagonal movement and sliding along a
        wall behave exactly as they did. All that is different is that this
        answers for a small box instead of a single pixel."""
        return all(not self.captain.blocks(px, py) and self._standable(px, py)
                   for px, py in self._foot_box(x, y))

    # -- input ----------------------------------------------------------------
    @property
    def talking(self):
        return self.dialogue is not None

    def _say(self, speaker, voice, text):
        """Open a single-line, no-choices DialogueBox - the chatbox flavour
        line for a hen still on her cooldown or a rooster who has no egg to
        give. controls.clear() matters because the E tap that opened this line is
        still physically down, and left alone it would let the player walk
        behind the box or re-trigger the moment it closes."""
        self.controls.clear()
        self.dialogue = DialogueBox(text, (), self._dismissed,
                                    speaker=speaker, voice=get_voice(voice))

    def _dismissed(self, _label):
        self.dialogue = None

    def _talk_to_captain(self):
        self.controls.clear()
        self.dialogue = DialogueBox(
            captain_line(self.state.inventory), [SAIL_OPTION, STAY_OPTION],
            self._captain_chosen, speaker=self.captain.name,
            voice=get_voice(self.captain.voice))

    def _captain_chosen(self, choice):
        self.dialogue = None
        self.controls.clear()
        if choice == SAIL_OPTION:
            # Reuse the existing destination picker, confirmation and sailing.
            from game.shared.journal.documents import MAP
            self.journal.open(MAP)

    def on_key_press(self, key, modifiers):
        # An open map or checklist is modal, ahead of everything else.
        if not (self.talking or self.tending or self.editor.active or self.pause.active) \
                and self.journal.on_key_press(key):
            return
        # Modal, ahead of everything else - even the editor and the pause
        # overlay: while a line is up, nothing else sees the key.
        if self.talking:
            if self.dialogue.options:
                # A real menu - the tile's own actions, or the crop picker -
                # so DialogueBox's own up/down/enter/escape navigation
                # answers this, the same as it would for any other box with
                # choices. E doubles as ENTER here (DialogueBox.TAKE_KEYS
                # does not include it, since E is the walk-key hold
                # elsewhere) - the plot is meant to be worked with one key.
                if key == arcade.key.E:
                    self.dialogue.choose(self.dialogue.picked)
                else:
                    self.dialogue.on_key_press(key)
                return
            # No options - the cooldown/rooster flavour line - where E is a
            # tap that advances the typewriter or dismisses the line once it
            # has finished, mirroring HoldPrompt's own E rather than
            # DialogueBox's TAKE_KEYS.
            if key == arcade.key.ESCAPE:
                self._dismissed(None)
            elif key in (arcade.key.E, arcade.key.ENTER, arcade.key.RETURN):
                if self.dialogue.finished:
                    self._dismissed(None)
                else:
                    self.dialogue.skip()
            return
        # Tending mode is the next layer down: no dialogue is open, but the
        # plot has the keyboard instead of the walk keys. ESCAPE leaves it
        # outright; the movement keys move the tile cursor instead of the
        # player; E opens that tile's own menu, which is a DialogueBox and so
        # drops into the branch above on the very next key press.
        if self.tending:
            if key == arcade.key.ESCAPE:
                self._end_tending()
            elif key in self.controls.walk_keys:
                self._move_cursor(*self.controls.walk_keys[key])
            elif key == arcade.key.E:
                self._open_tile_menu()
            return
        # The editor's own toggle comes first, before the editor is offered the
        # key at all. The editor swallows everything while it is open so that a
        # stray key cannot drive the player about behind it - which also means
        # it would swallow the very key meant to close it, leaving the only way
        # out as ESCAPE despite the on-screen help offering both.
        if key == self.EDITOR_KEY:
            self.editor.toggle()
            # The walk keys held when the editor opened would otherwise stay
            # latched down for as long as it is up.
            self.controls.clear()
            return
        # Otherwise the editor owns the keyboard while it is open, ahead of the
        # pause overlay, so ESCAPE closes the editor rather than pausing
        # underneath it, matching the dialogue box's input precedence.
        if self.editor.on_key_press(key, modifiers):
            return
        if self.pause.on_key_press(key, modifiers):
            return
        if key == self.MASK_KEY:
            self._toggle_mask()
            return
        if key == self.FOOTPRINT_KEY:
            self.show_footprints = not self.show_footprints
            return
        if key == self.OBJECT_KEY:
            self.show_objects = not self.show_objects
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == ROD:
            self.character.carry_rod(not self.character.rod_out)
        elif action == INTERACT:
            self._try_flavor_line()

    def _try_flavor_line(self):
        """A tap of E, checked against whichever bird is nearby but NOT
        currently offering the hold-to-collect prompt: a hen on cooldown, or
        a rooster, who never has an egg at all. Only fires when nothing else
        already has the player's attention - the egg prompt itself is a
        hold, tracked separately in on_update, so a tap next to a READY hen
        starts that hold rather than landing here.

        Checked on the press rather than in on_update like the egg hold is,
        because a flavour line is a one-shot reaction to a key press, not a
        state to track every frame the way "how long has E been down" is."""
        if (self.collection_popup.active or self.pause.active
                or self.editor.active or self._egg_target is not None):
            return
        feet = self.character.feet
        rooster = next((animal for animal in self.animals
                        if isinstance(animal, Rooster)
                        and animal.in_range(*feet)), None)
        if rooster is not None:
            self._say("Rooster", "rooster",
                     "Rooster is not going to lay you an egg.")
            return
        cooling_down = next((hen for hen in self.animals
                             if isinstance(hen, Hen) and not hen.egg_ready
                             and hen.in_range(*feet)), None)
        if cooling_down is not None:
            self._say("Hen", "hen",
                     "Not just yet! Give it a little time and try again soon.")

    # -- the tilled plot --------------------------------------------------
    def _begin_tending(self):
        """Enter tending mode: stand still, hand the movement keys to the
        tile cursor instead. controls.clear() for the usual reason - the
        hold that got here is still physically down, and left alone it
        would carry the player's last walking direction into a frame where
        WASD means something else entirely."""
        self.controls.clear()
        self.tending = True
        self.tile_cursor = 0
        self.plot_prompt.reset()

    def _end_tending(self):
        self.tending = False
        self.controls.clear()

    def _move_cursor(self, dx, dy):
        """Step the cursor to whichever tile is the nearest neighbour in the
        direction pressed, in the 2x2 grid PLOT_TILES lays out. Wrapped as a
        lookup rather than arithmetic on the index, because "the tile to the
        right" is a fact about the grid's layout, not about the list's
        order, and the two are only the same thing because PLOT_TILES
        happens to be written nw/ne/sw/se."""
        neighbours = {
            0: {(1, 0): 1, (0, -1): 2},   # nw -> ne, sw
            1: {(-1, 0): 0, (0, -1): 3},  # ne -> nw, se
            2: {(1, 0): 3, (0, 1): 0},    # sw -> se, nw
            3: {(-1, 0): 2, (0, 1): 1},   # se -> sw, ne
        }
        self.tile_cursor = neighbours[self.tile_cursor].get(
            (dx, dy), self.tile_cursor)

    def _open_tile_menu(self):
        """E on the highlighted tile: what can be done to it depends on its
        state - plant bare soil, water a seed that has not sprouted yet,
        wait out one already watered and growing, or harvest a finished
        one. Only the seed stage ever asks for water - see game/locations/farm/farming.py's
        own note on why "growing and not watered" only ever means stage 1."""
        tile = self.plot_tiles[self.tile_cursor]
        self._dialogue_tile = tile
        if tile.empty:
            self.dialogue = DialogueBox(
                "Bare soil. Plant something here?", ["Plant", "Cancel"],
                self._tile_menu_chosen)
        elif tile.growing and not tile.watered:
            self.dialogue = DialogueBox(
                f"{tile.crop_label()} needs water before it can sprout.",
                ["Water", "Cancel"], self._tile_menu_chosen)
        elif tile.growing:
            self.dialogue = DialogueBox(
                f"{tile.crop_label()} is growing. Give it time.",
                ["Cancel"], self._tile_menu_chosen)
        else:
            self.dialogue = DialogueBox(
                f"{tile.crop_label()} is ready to harvest.",
                ["Harvest", "Cancel"], self._tile_menu_chosen)

    def _tile_menu_chosen(self, label):
        """on_choose for a tile's own menu. "Plant" opens the crop picker
        next rather than closing; "Water" and "Harvest" act immediately -
        everything else (Cancel, or the box being backed out of with a
        right-click) drops straight back to tending."""
        if label == "Plant":
            self._open_crop_picker()
            return
        if label == "Water":
            self._dialogue_tile.water()
            get_water_sound().play(stop_after=self.WATER_SPLASH_DURATION)
            self._spawn_water_splash(self._dialogue_tile)
        elif label == "Harvest":
            self._harvest_tile(self._dialogue_tile)
        self.dialogue = None
        self._dialogue_tile = None

    def _spawn_water_splash(self, tile):
        """A burst of droplets over `tile`'s own footprint, right as it is
        watered. Looked up by identity against farm_colliders.PLOT_TILES
        rather than passed a position directly, so this stays in step with
        _draw_plot_crops's own idea of where a tile sits - the same index
        into both lists."""
        index = self.plot_tiles.index(tile)
        left, right, bottom, top = farm_colliders.PLOT_TILES[index].lrbt
        tile_height = top - bottom
        drop_top = bottom + tile_height * self.WATER_SPLASH_FALL_HEIGHT
        self._water_splashes.append({
            "left": left, "right": right,
            "bottom": bottom, "drop_top": drop_top,
            "tile_height": tile_height,
            "born": self.elapsed,
            # Each droplet's own x offset and fall delay, fixed at spawn so
            # the burst reads as several distinct drops rather than one
            # circle repeated in place.
            "drops": [(random.uniform(0.15, 0.85), random.uniform(0.0, 0.4))
                      for _ in range(self.WATER_SPLASH_COUNT)],
        })

    def _update_water_splashes(self):
        """Drop any burst that has run its full WATER_SPLASH_DURATION -
        called every frame the plot ticks, the same as _update_plot, so a
        finished splash does not sit in the list forever."""
        self._water_splashes = [
            splash for splash in self._water_splashes
            if self.elapsed - splash["born"] < self.WATER_SPLASH_DURATION]

    def _draw_water_splashes(self):
        """The droplets themselves: each one falls straight down from just
        above the soil to the bed, fading out as it lands. `delay` staggers
        a drop's start within the burst so they do not all fall in
        lockstep; a droplet whose delay has not yet elapsed simply is not
        drawn yet, rather than drawn sitting still at the top."""
        for splash in self._water_splashes:
            age = self.elapsed - splash["born"]
            span = splash["drop_top"] - splash["bottom"]
            for x_frac, delay in splash["drops"]:
                fall_age = age - delay
                if fall_age <= 0:
                    continue
                fall_duration = self.WATER_SPLASH_DURATION - delay
                if fall_duration <= 0:
                    continue
                progress = min(fall_age / fall_duration, 1.0)
                x = splash["left"] + (splash["right"] - splash["left"]) * x_frac
                y = splash["drop_top"] - span * progress
                alpha = int(self.WATER_SPLASH_COLOR[3] * (1.0 - progress))
                if alpha <= 0:
                    continue
                radius = splash["tile_height"] * self.WATER_SPLASH_RADIUS
                arcade.draw_circle_filled(
                    x, y, max(radius, 2),
                    (*self.WATER_SPLASH_COLOR[:3], alpha))

    def _open_crop_picker(self):
        """The second menu Plant opens: which crop to put in the ground.
        game/locations/farm/farming.CROPS is the single list both this and PlotTile.plant
        read, so a crop added there shows up here without another edit."""
        options = [crop.label for crop in CROPS] + ["Cancel"]
        self.dialogue = DialogueBox("Plant which crop?", options,
                                    self._crop_chosen)

    def _crop_chosen(self, label):
        if label and label != "Cancel":
            crop_key = next(crop.key for crop in CROPS if crop.label == label)
            self._dialogue_tile.plant(crop_key)
        self.dialogue = None
        self._dialogue_tile = None

    def _update_plot(self, dt):
        """Tick every tile's own growth timer. Called both from the normal
        walking frame and from tending mode's own early return - a tile
        should keep growing while the player is standing at the plot
        looking at it, not only while he is off doing something else."""
        for tile in self.plot_tiles:
            tile.update(dt)
        self._update_water_splashes()

    def _harvest_tile(self, tile):
        """Take a tile's finished crop: update the inventory, show the
        banner, reset the bed to empty. The inventory changes immediately,
        not when the banner finishes - the same take-then-celebrate order
        _collect_egg uses for eggs. tile.harvest() returns the CropInfo
        BEFORE resetting the tile, which is what makes reading its label and
        inventory_field afterwards safe."""
        crop = tile.harvest()
        if crop is None:
            return
        self.state.inventory.add_crop(crop.key)
        self.collection_popup.show(harvested_texture(crop.key), crop.label)

    def _toggle_mask(self):
        """Show or hide the painted-mask tint. Built on the first press rather
        than at load, since a scene that is never debugged should not pay for
        a full-screen overlay it never shows."""
        if self.island is None:
            return
        if self.mask_overlay is None:
            self.mask_overlay = self.island.blocked_overlay()
        self.show_mask = not self.show_mask


    def on_mouse_motion(self, x, y, dx, dy):
        if self.journal.on_mouse_motion(x, y):
            return
        if self.talking:
            self.dialogue.on_mouse_motion(x, y)
            return
        self.pause.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.journal.on_mouse_press(x, y, button):
            return
        if self.talking and self.dialogue.options:
            # A question (the tile menu, the crop picker, "Sail to ...?"):
            # a click picks the option under the mouse.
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
        if self.editor.on_mouse_press(x, y, button, modifiers):
            return
        self.pause.on_mouse_press(x, y, button, modifiers)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.editor.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_release(self, x, y, button, modifiers):
        self.editor.on_mouse_release(x, y, button, modifiers)

    # -- the frame ------------------------------------------------------------
    def on_update(self, dt):
        # Before the early returns below: the music carries on while the game
        # is paused or the editor is open, so its dead-stream watchdog has to
        # keep being fed in those frames too.
        self.music.keep_going(dt)
        self.objective.update(dt, self.state)
        if self.journal.active:
            self.journal.update(dt)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return
        if self.talking:
            # The typewriter and its voice keep going, everything else stands
            # still, and walk(0, 0) rather than skipping it so he settles
            # onto his idle stance instead of being left mid-stride.
            self.dialogue.update(dt)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return
        # Frozen while the editor is up: a box being dragged should not also
        # be walked away from.
        if self.pause.active or self.editor.active:
            return
        self.elapsed += dt
        self.captain.update(dt)
        self.butterflies.update(dt)
        self.distant_birds.update(dt)
        if self.farm_surf:
            self.farm_surf.update(dt)
        self.sun_rays.update(dt)
        if self.waterfalls:
            self.waterfalls.update(dt)
        # The mill's running effect only needs self.elapsed, not player
        # movement, so it is ticked once here rather than duplicated in
        # both the tending branch and the walking branch below - it keeps
        # animating whether the player is walking or tending the plot, and
        # stops with everything else gated by the pause/editor early return
        # above.
        self._update_mill_dust()
        self._update_mill_sand()
        self._update_mill_vibrate()
        # Keep seeding fresh dust bursts (and the grit specks alongside
        # them) for as long as the machine is still shaking - one burst
        # alone does not last MILL_RUN_DURATION, since each puff's own
        # life is MILL_DUST_DURATION, much shorter.
        if (self.elapsed < self._milling_until
                and self.elapsed >= self._mill_next_dust_at):
            self._spawn_mill_dust()
            self._spawn_mill_sand()
            self._mill_next_dust_at = self.elapsed + self.MILL_DUST_DURATION
        # The "Rice Collected!" banner waits for the vibrate/dust animation
        # to finish (self.elapsed reaching _milling_until) before showing -
        # see _use_rice_mill's own note on why this station celebrates
        # AFTER its animation rather than immediately like the others.
        if self._mill_pending_popup and self.elapsed >= self._milling_until:
            self._mill_pending_popup = False
            self.collection_popup.show(rice_texture(), "Rice")
        self.controls.update(dt)
        # Tending mode stands the player still at the plot rather than
        # walking him - the same walk(0, 0) idle-settle idea as the popup and
        # a conversation, just for a different reason: there is nowhere to
        # walk TO, the cursor is doing the moving instead.
        if self.tending:
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            self.plot_prompt.reset()
            self._update_plot(dt)
            # The collection banner has to animate here too - a harvest
            # happens FROM a tile's own menu, which is to say from inside
            # tending mode, so a popup that only ticked in the walking
            # branch below would sit frozen on its very first frame for as
            # long as the player stayed in tending mode.
            self.collection_popup.update(dt)
            return
        # Frozen for the length of the collection banner - walk(0, 0) rather
        # than skipping the call outright, so he settles onto his idle stance
        # rather than being left mid-stride, just as during a conversation.
        dx, dy = (0, 0) if self.collection_popup.active else self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self._can_stand,
                            running=self.controls.running)
        self.character.update_animation(dt)

        # The flock pecks about. Updated after the player has moved, so a bird
        # testing whether it may step somewhere sees where he actually is this
        # frame rather than where he was last.
        for animal in self.animals:
            animal.update(dt)
        self._update_plot(dt)

        near_captain = (not self.collection_popup.active
                        and self.captain.in_range(*self.character.feet))
        if self.captain_prompt.update(dt, near_captain, self.controls.interact_seconds):
            self._talk_to_captain()
            return

        # The barn's front door. farm_colliders.BARN_DOOR_ZONE is Arcade
        # coordinates already (via .contains, which takes x, y with y UP), so
        # the same feet point _can_stand was just given is reused here.
        at_door = farm_colliders.BARN_DOOR_ZONE.contains(*self.character.feet)
        if self.barn_door_prompt.update(dt, at_door,
                                        self.controls.interact_seconds):
            self._enter_barn()

        # The rice mill's forecourt. Same Hold-E shape as the barn door -
        # a fixed zone rather than the plot's any-side proximity check -
        # and offered from the same guarded region of on_update, so it is
        # never on offer while the player is tending, talking, or a popup
        # or the pause/editor already has his attention.
        at_mill = farm_colliders.RICE_MILL_ZONE.contains(*self.character.feet)
        if self.mill_prompt.update(dt, at_mill, self.controls.interact_seconds):
            self._use_rice_mill()

        # The tilled plot. Same Hold-E shape as the barn door - offered only
        # when nothing else already has the player's attention, so a hold
        # started while standing at the plot cannot also open a second mode
        # underneath whatever it opens.
        at_plot = farm_colliders.plot_in_range(*self.character.feet)
        if self.plot_prompt.update(dt, at_plot, self.controls.interact_seconds):
            self._begin_tending()

        # Eggs, from whichever hen the player is standing next to. The popup
        # is modal - see game/shared/widgets/collection.py - so while it is up the hold
        # is not even offered, the same way the barn door's prompt is
        # withheld while the pause menu or editor has the keyboard: a player
        # should not be able to start a second hold in the middle of the
        # first one's banner. The popup's own return value is not needed
        # here - the inventory already changed the moment the egg was
        # collected, not when the banner finishes playing.
        self.collection_popup.update(dt)
        if not self.collection_popup.active:
            feet = self.character.feet
            # The nearest ready hen in range, not just the first one found -
            # with more than one hen close together, the prompt should track
            # whichever the player actually walked up to.
            self._egg_target = min(
                (hen for hen in self.animals
                 if isinstance(hen, Hen) and hen.egg_ready
                 and hen.in_range(*feet)),
                key=lambda hen: hen.distance_to(*feet), default=None)
            if self.egg_prompt.update(dt, self._egg_target is not None,
                                      self.controls.interact_seconds):
                self._collect_egg(self._egg_target)
        else:
            # Frozen while the banner plays: letting go of E and the walk keys
            # so nothing carries over into the frame the banner ends on.
            self.controls.clear()
            self.egg_prompt.reset()
            self._egg_target = None

    def _enter_barn(self):
        """Hand off to the barn's interior, remembering where to put the
        player back when he leaves."""
        get_barn_door_sound().play()
        enter_barn(self)

    def _use_rice_mill(self):
        """Hold E completed at the mill's forecourt: one paddy_rice becomes
        one processed_rice.

        Unlike the harvest/egg banners - which celebrate something that
        already happened, so the banner shows the instant the hold
        completes - the mill's grind is a visible little performance: the
        machine shakes and throws dust for MILL_RUN_DURATION, the grinding
        SFX is cut short at exactly that length (SoundEffect.play's
        stop_after, the same convention get_water_sound() uses in
        _tile_menu_chosen) so it never outlasts or falls short of what is
        on screen, and only once that has played out does the "Rice
        Collected!" banner show - see the _mill_pending_popup check in
        on_update. The inventory itself still changes right away, same as
        every other station: the grind is guaranteed to have happened the
        moment the hold completes, only the CELEBRATION of it is delayed
        to line up with the animation.

        A hold completed with nothing to grind gets a flavour line instead
        - the same _say() convention _try_flavor_line uses for the rooster
        and a cooling-down hen - and nothing else happens: no SFX, no
        effect, no inventory change."""
        if self.state.inventory.paddy_rice <= 0:
            # "barn_keeper" rather than a new voice: the mill has no
            # character of its own the way a hen or rooster does, and this
            # warm/earthy pitch reads as a generic farm-station narrator
            # line rather than a real chicken's reaction, the same
            # "Rooster"/"Hen" nameplate convention _try_flavor_line uses.
            self._say("Rice Mill", "barn_keeper",
                     "Nothing to grind yet! Bring some paddy here.")
            return
        self.state.inventory.paddy_rice -= 1
        self.state.inventory.processed_rice += 1
        get_rice_mill_sound().play(stop_after=self.MILL_RUN_DURATION)
        self._milling_until = self.elapsed + self.MILL_RUN_DURATION
        self._spawn_mill_dust()
        self._spawn_mill_sand()
        self._mill_next_dust_at = self.elapsed + self.MILL_DUST_DURATION
        # The banner is shown once _milling_until is reached - see the
        # on_update check right next to _update_mill_vibrate - not here.
        self._mill_pending_popup = True

    def _spawn_mill_dust(self):
        """Seed MILL_DUST_COUNT dust puffs over the mill's own footprint
        (farm_colliders.RICE_MILL_BODY, not RICE_MILL_ZONE - the dust
        should read as coming off the grinding cluster itself, not off the
        paving the player is standing on), following the exact structure
        _spawn_water_splash already uses for its own burst of droplets."""
        left, right, bottom, top = farm_colliders.RICE_MILL_BODY.lrbt
        for _ in range(self.MILL_DUST_COUNT):
            x_frac = random.uniform(0.1, 0.9)
            self._mill_dust.append({
                "x": left + (right - left) * x_frac,
                "y": bottom + (top - bottom) * random.uniform(0.2, 0.8),
                "born": self.elapsed,
                # A small per-puff delay, the same idea the water splash's
                # own "drops" list uses to stop a burst reading as one
                # puff repeated in place.
                "delay": random.uniform(0.0, 0.3),
            })

    def _update_mill_dust(self):
        """Prune any puff that has run its full MILL_DUST_DURATION -
        following the exact structure of _update_water_splashes."""
        self._mill_dust = [
            puff for puff in self._mill_dust
            if self.elapsed - puff["born"] < self.MILL_DUST_DURATION]

    def _draw_mill_dust(self):
        """The dust puffs themselves: each one rises MILL_DUST_RISE pixels,
        fading out over its life the same way _draw_water_splashes' own
        droplets do - but also GROWING as it rises, unlike a water droplet,
        since a real dust puff spreads out as it disperses rather than
        staying a fixed size; that growth is a big part of what makes the
        effect read as a cloud instead of a few solid dots floating up."""
        for puff in self._mill_dust:
            age = self.elapsed - puff["born"] - puff["delay"]
            if age <= 0:
                continue
            progress = min(age / self.MILL_DUST_DURATION, 1.0)
            y = puff["y"] + self.MILL_DUST_RISE * progress
            alpha = int(self.MILL_DUST_COLOR[3] * (1.0 - progress))
            if alpha <= 0:
                continue
            radius = self.MILL_DUST_RADIUS * (1.0 + progress)
            arcade.draw_circle_filled(
                puff["x"], y, radius,
                (*self.MILL_DUST_COLOR[:3], alpha))

    def _spawn_mill_sand(self):
        """Seed MILL_SAND_COUNT grit specks over RICE_MILL_BODY, the same
        footprint _spawn_mill_dust uses - each with its own random sideways
        direction/distance (`dx`) rather than the dust puffs' straight-up
        drift, so the grit reads as being thrown off the wheel rather than
        billowing like smoke."""
        left, right, bottom, top = farm_colliders.RICE_MILL_BODY.lrbt
        for _ in range(self.MILL_SAND_COUNT):
            x_frac = random.uniform(0.1, 0.9)
            self._mill_sand.append({
                "x": left + (right - left) * x_frac,
                "y": bottom + (top - bottom) * random.uniform(0.2, 0.8),
                "dx": random.uniform(-self.MILL_SAND_SPREAD,
                                     self.MILL_SAND_SPREAD),
                "born": self.elapsed,
                "delay": random.uniform(0.0, 0.15),
            })

    def _update_mill_sand(self):
        """Prune any speck that has run its full MILL_SAND_DURATION -
        following the exact structure of _update_mill_dust."""
        self._mill_sand = [
            speck for speck in self._mill_sand
            if self.elapsed - speck["born"] < self.MILL_SAND_DURATION]

    def _draw_mill_sand(self):
        """The grit specks themselves: a quick hop up to MILL_SAND_RISE and
        sideways to `dx`, then falling back down past where they started as
        `progress` runs past the hop's own peak (progress 0.5) - a small
        parabola rather than the dust puffs' straight rise, which is what
        makes this layer read as flung grit under gravity instead of more
        smoke. Faded out the same way every other particle in this file is,
        via alpha against MILL_SAND_DURATION."""
        for speck in self._mill_sand:
            age = self.elapsed - speck["born"] - speck["delay"]
            if age <= 0:
                continue
            progress = min(age / self.MILL_SAND_DURATION, 1.0)
            # A simple upside-down parabola in progress: 0 at both ends,
            # peaking at 1.0 when progress is 0.5 - up on the way out,
            # back down by the time the speck fades.
            arc = 1.0 - (progress * 2 - 1) ** 2
            x = speck["x"] + speck["dx"] * progress
            y = speck["y"] + self.MILL_SAND_RISE * arc
            alpha = int(self.MILL_SAND_COLOR[3] * (1.0 - progress))
            if alpha <= 0:
                continue
            arcade.draw_circle_filled(
                x, y, self.MILL_SAND_RADIUS,
                (*self.MILL_SAND_COLOR[:3], alpha))

    def _update_mill_vibrate(self):
        """Shake the mill's overlay sprite while the "machine running"
        effect is active.

        self.rice_mill is sized to the full canvas (game/shared/world/overlays.py's
        FULL_MAP layout - "a second copy of a thing already painted into
        the map") but transparent everywhere except the mill's own
        footprint, so a few pixels of jitter on its center_x/center_y reads
        as the mill shaking without visibly moving anything else on screen
        - the same reasoning that lets the barn/mill overlays be laid
        pixel-for-pixel over the background in the first place. Guarded
        against the missing-file empty-list case the same way
        _load_overlay's own docstring calls out: the caller can draw() and
        iterate self.rice_mill unconditionally, but indexing [0] still
        needs a non-empty list."""
        if self.elapsed < self._milling_until:
            if self.rice_mill:
                self.rice_mill[0].center_x = (
                    SCREEN_WIDTH / 2
                    + random.uniform(-self.MILL_VIBRATE_AMOUNT,
                                     self.MILL_VIBRATE_AMOUNT))
                self.rice_mill[0].center_y = (
                    SCREEN_HEIGHT / 2
                    + random.uniform(-self.MILL_VIBRATE_AMOUNT,
                                     self.MILL_VIBRATE_AMOUNT))
        elif self.rice_mill:
            self.rice_mill[0].center_x = SCREEN_WIDTH / 2
            self.rice_mill[0].center_y = SCREEN_HEIGHT / 2

    def _collect_egg(self, hen):
        """Take an egg from a particular hen: update the inventory, start
        HER cooldown, and show the banner. The inventory changes
        immediately, not when the banner finishes - the banner is a
        celebration of something that already happened, not a delay before
        it happens."""
        self.state.inventory.eggs += 1
        hen.collect_egg()
        self.collection_popup.show(egg_texture(), "Egg")

    TILE_CURSOR_INK = (255, 214, 92)
    # A growing/ready sprite is drawn at this share of the tile's own
    # height rather than the tile's own - a crop reads as something standing
    # ON the bed, not squeezed to fit inside its quarter of it, so it is
    # allowed to run taller than the tile and spill over its neighbours'
    # space the way a real plant would. The seed (stage 1) gets its own,
    # smaller scale: a seed just in the ground should read as the smallest
    # thing on the bed, ahead of every leafier stage that follows it.
    TILE_SPRITE_SCALE = 1.15
    SEED_SPRITE_SCALE = 0.7
    # How far above the tile's own bottom edge a sprite's base is lifted, as
    # a share of the tile's own height - a plant standing exactly on the
    # bottom edge reads as sunk into the row of soil in front of it; a small
    # lift sits it visibly on top of the bed instead.
    TILE_SPRITE_LIFT = 0.18

    # A little sparkle over anything ready to harvest, the same "notice
    # this" language the collection banner's own burst uses (game/shared/widgets/sparkle.py)
    # - continuous rather than one-shot, since a ready tile stays ready
    # until the player gets to it rather than for one frame.
    READY_SPARKLE_COUNT = 3
    READY_SPARKLE_COLOR = (255, 232, 140)
    READY_SPARKLE_RADIUS = 0.55   # share of the sprite's own width

    # A darker, damp patch of soil while a tile is watered - dry ground
    # stays untinted, reading as the same bare dirt an empty bed already
    # shows, which is the cue that it wants attention. A circle rather than
    # the whole tile's own rectangle, the way a watering can's actual spread
    # would land - round, not square, and smaller than the bed around it.
    WATERED_SOIL_TINT = (40, 34, 26, 100)
    WATERED_SOIL_RADIUS = 0.55   # share of the tile's own height

    # The droplet icon for "needs water" - a dry, freshly planted seed.
    # Sized against the tile the same way SEED_SPRITE_SCALE is (a share of
    # tile_height, not a fixed pixel size, so it still reads right at any
    # zoom) and lifted above the seed sprite rather than over it, since the
    # two are two separate cues shown at once, not one replacing the other.
    WATER_HINT_SCALE = 1
    WATER_HINT_LIFT = 1.35   # share of the tile's own height, above bottom
    # A quick little up-down bob, the same self.elapsed-driven idea
    # _draw_ready_sparkle already uses for its own twinkle - a droplet that
    # never moves at all is easy to miss sitting up above the seed, and a
    # bob reads as "look here" the way a static icon does not.
    WATER_HINT_BOB_SPEED = 4.5     # radians/second - snappy, not lazy
    WATER_HINT_BOB_HEIGHT = 0.12   # share of the tile's own height

    # The falling-droplet burst played over a tile the instant "Water" is
    # chosen (see _tile_menu_chosen) - a few small blue circles dropping from
    # above the bed onto the soil, timed to run out exactly as WATER_SFX
    # finishes rather than lingering after the splash has gone quiet.
    WATER_SPLASH_DURATION = 0.5     # seconds - matches get_water_sound()'s
                                     # stop_after in _tile_menu_chosen
    WATER_SPLASH_COUNT = 6
    WATER_SPLASH_COLOR = (160, 215, 255, 255)
    WATER_SPLASH_RADIUS = 0.05      # share of the tile's own height
    WATER_SPLASH_FALL_HEIGHT = 0.9  # share of tile_height above the soil
                                     # each droplet starts its fall from

    # The rice mill's own "machine running" effect, played after a grind:
    # the whole overlay sprite jitters for MILL_RUN_DURATION while a few
    # dust puffs drift up off the grinding cluster - see _use_rice_mill,
    # _update_mill_vibrate and _spawn_mill_dust.
    MILL_RUN_DURATION = 2.2        # seconds the vibrate/dust effect plays
                                     # after a grind - long enough to read
                                     # as the machine actually doing work
                                     # before the "Rice Collected!" banner
                                     # celebrates it
    MILL_VIBRATE_AMOUNT = 3        # max pixels of jitter applied to the
                                     # mill overlay sprite while running
    MILL_DUST_COUNT = 10           # dust puffs spawned per burst - doubled
                                     # from the original 5 so a burst reads
                                     # as a cloud rather than a couple of
                                     # stray specks
    MILL_DUST_COLOR = (214, 190, 140, 235)   # tan/brown, lighter than
                                              # WATERED_SOIL_TINT and more
                                              # opaque than the first pass -
                                              # 200 alpha over grass read as
                                              # barely-there
    MILL_DUST_RADIUS = 11          # base pixel radius of a dust puff -
                                     # roughly double the original 6, big
                                     # enough to read at a glance next to
                                     # the mill's own art
    MILL_DUST_RISE = 34            # pixels a puff drifts upward over its life
    MILL_DUST_DURATION = 0.9       # seconds one dust puff lives

    # The fine grit layer over the dust cloud above - little sand-like
    # specks flung sideways off the grinding wheel rather than rising like
    # the softer puffs. More of them, much smaller, and gone quickly - the
    # combination is what sells "grit being thrown" instead of "smoke".
    MILL_SAND_COUNT = 14           # specks spawned per burst
    MILL_SAND_COLOR = (222, 202, 158, 255)   # pale sandy tan, lighter and
                                              # more saturated than the
                                              # dust cloud's own colour
    MILL_SAND_RADIUS = 2           # pixel radius of one speck
    MILL_SAND_SPREAD = 30          # max sideways distance a speck travels
    MILL_SAND_RISE = 14            # pixels a speck hops upward before
                                     # gravity takes back over
    MILL_SAND_DURATION = 0.35      # seconds one speck lives - shorter than
                                     # a dust puff, so it reads as a quick
                                     # flick rather than a lingering drift

    def _draw_plot_crops(self):
        """Whatever game/locations/farm/farming.PlotTile.texture() says each bed should
        show right now - empty ground drawn as nothing at all, since the
        bed's own dirt art already reads as "empty" - plus a damp tint while
        watered and a sparkle over anything ready to harvest. Drawn every
        frame the plot is on screen, tending or not: a planted tile is part
        of the world, not part of the tending UI, and it needs to still be
        there after the player walks away and comes back."""
        for index, (tile, footprint) in enumerate(
                zip(self.plot_tiles, farm_colliders.PLOT_TILES)):
            texture = tile.texture()
            if texture is None:
                continue
            left, right, bottom, top = footprint.lrbt
            cx = (left + right) / 2
            tile_height = top - bottom

            if tile.growing and tile.watered:
                cy_soil = (bottom + top) / 2
                radius = tile_height * self.WATERED_SOIL_RADIUS
                arcade.draw_ellipse_filled(cx, cy_soil, radius * 2, radius * 1.5,
                                          self.WATERED_SOIL_TINT)
            elif tile.growing and not tile.watered:
                hint_texture = water_hint_texture()
                if hint_texture is not None:
                    hint_scale = (tile_height * self.WATER_HINT_SCALE
                                  / max(hint_texture.height, 1))
                    hint_sprite = arcade.Sprite(scale=hint_scale)
                    hint_sprite.texture = hint_texture
                    hint_sprite.center_x = cx
                    bob = (math.sin(self.elapsed * self.WATER_HINT_BOB_SPEED
                                     + index * 1.3)
                           * tile_height * self.WATER_HINT_BOB_HEIGHT)
                    hint_sprite.center_y = (bottom
                                             + tile_height * self.WATER_HINT_LIFT
                                             + bob)
                    hint_batch = arcade.SpriteList()
                    hint_batch.append(hint_sprite)
                    hint_batch.draw()
            tile_scale = self.SEED_SPRITE_SCALE if tile.stage <= 1 \
                else self.TILE_SPRITE_SCALE
            scale = tile_height * tile_scale / max(texture.height, 1)
            drawn_width = texture.width * scale
            drawn_height = texture.height * scale

            # The sprite's own base (not its centre) is what sits on the
            # tile's bottom edge, lifted up a little from it - anchoring the
            # CENTRE to the bottom edge put a short sprite (the seed, the
            # shared sprout) floating mid-tile instead of standing on the
            # ground the way a tall one (a full-grown carrot) happened to,
            # by coincidence, still reach; the lift then sits every stage a
            # bit clear of the soil rather than flush with it.
            ground_y = bottom + tile_height * self.TILE_SPRITE_LIFT
            cy = ground_y + drawn_height / 2

            sprite = arcade.Sprite(scale=scale)
            sprite.texture = texture
            sprite.center_x, sprite.center_y = cx, cy
            batch = arcade.SpriteList()
            batch.append(sprite)
            batch.draw()

            if tile.ready:
                self._draw_ready_sparkle(cx, cy, drawn_width, index)

    def _draw_ready_sparkle(self, cx, cy, drawn_width, seed):
        """A few small stars twinkling round a ready-to-harvest tile's own
        sprite. `seed` offsets each tile's own pattern off self.elapsed by a
        fixed amount (its index in plot_tiles) so four tiles ready at once
        do not all twinkle in lockstep."""
        radius = drawn_width * self.READY_SPARKLE_RADIUS
        for i in range(self.READY_SPARKLE_COUNT):
            angle = math.tau * i / self.READY_SPARKLE_COUNT + seed
            twinkle = 0.5 + 0.5 * math.sin(self.elapsed * 3.0 + seed * 2.0
                                           + i * 1.7)
            if twinkle <= 0.05:
                continue
            x = cx + math.cos(angle + self.elapsed * 0.6) * radius
            y = cy + math.sin(angle + self.elapsed * 0.6) * radius * 0.6
            alpha = int(220 * twinkle)
            draw_sparkle(x, y, 5 + 3 * twinkle,
                        (*self.READY_SPARKLE_COLOR, alpha))

    def _draw_tile_cursor(self):
        """The single highlighted frame around whichever tile is selected -
        tending-mode only, unlike the crops themselves. No divider lines
        between the tiles otherwise, so the plot reads as one bed with a
        cursor moving over it rather than four separately outlined boxes."""
        left, right, bottom, top = farm_colliders.PLOT_TILES[self.tile_cursor].lrbt
        arcade.draw_lrbt_rectangle_outline(
            left, right, bottom, top, self.TILE_CURSOR_INK, 3)

    def _draw_player_and_overlays(self):
        """The player and every building overlay, in whichever order the
        player's feet call for against EACH building independently.

        Behind a building: the player goes down first and that overlay is
        laid over him, so its wall and roof hide him. In front: the overlay
        goes down first and he is drawn over it, so he passes in front of its
        doors. Every building is tested and drawn separately - the player is
        drawn exactly once regardless, since each overlay is only opaque over
        its own footprint - which is what lets him be "behind" the rice mill
        and "in front of" the barn in the same frame without the two
        buildings needing to know about each other.

        Split into the overlays he is behind and the ones he is not, so the
        far side of the split can go down, then him, then the near side -
        the same two-pass order _draw_debug_collision and on_draw already use
        elsewhere in this file for shadows-then-bodies."""
        feet_y = self.character.feet[1]
        # An overlay he is IN FRONT of draws first, as backdrop, so he then
        # draws over it. An overlay he is BEHIND draws last, on top of him,
        # so it covers him. Hence: not-behind first, player, behind last.
        not_behind, behind = [], []
        for overlay, behind_test in self._depth_layers:
            (behind if behind_test(feet_y) else not_behind).append(overlay)

        # Livestock shadows go down before any bird or the player, so no shadow
        # ever lands on top of the animal standing next to it.
        for animal in self.animals:
            animal.draw_shadow()
        for overlay in not_behind:
            overlay.draw()
        self.character.draw_shadow()
        self.captain.draw_shadow()
        if feet_y <= self.captain.y:
            self.captain.draw()
        self.characters.draw()
        if feet_y > self.captain.y:
            self.captain.draw()
        for overlay in behind:
            overlay.draw()

    def _draw_debug_collision(self):
        """The footprints, the door zone and the foot hitbox, as outlines.

        Drawn from the same numbers can_stand tests, so the outline cannot
        drift from the collision. Inside the canvas camera like everything
        else, so it stays glued to the barn whether the window is 1280x720,
        fullscreen, or later moved by a scrolling camera - the rectangles are
        in the same 1920x1080 space as the map itself."""
        for footprint in farm_colliders.FARM_FOOTPRINTS:
            left, right, bottom, top = footprint.lrbt
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top,
                                               self.FOOTPRINT_INK, 3)
            draw_readable_text(footprint.label, left + 6, top - 24,
                               self.FOOTPRINT_INK, font_size=15)
        for zone in farm_colliders.FARM_ZONES:
            left, right, bottom, top = zone.lrbt
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top,
                                               self.ZONE_INK, 3)
            draw_readable_text(zone.label, left + 6, bottom + 8,
                               self.ZONE_INK, font_size=15)

        # The static obstacles, coloured and labelled by kind. Drawn by the
        # editor's own routine so the debug view and the editor cannot
        # disagree about what a tree looks like.
        self.editor.draw_colliders()
        counts = self.obstacles.count_by_kind()
        draw_readable_text(
            "  ".join(f"{kind}:{n}" for kind, n in counts.items())
            + "   F4 to edit",
            24, SCREEN_HEIGHT - 150, (200, 210, 224), font_size=15)

        # The depth sorting boundary for each building with an overlay: its
        # own ground line, drawn only across its own width, because that is
        # the span where the draw order actually changes what is seen.
        x, y = self.character.feet
        DEPTH_LINES = (
            ("barn", farm_colliders.barn_depth_line(),
             farm_colliders.BARN_BODY, farm_colliders.behind_barn),
            ("rice mill", farm_colliders.rice_mill_depth_line(),
             farm_colliders.RICE_MILL_BODY, farm_colliders.behind_rice_mill),
        )
        behind_any = False
        for label, line_y, span, behind_test in DEPTH_LINES:
            arcade.draw_line(span.left - 40, line_y, span.right + 40, line_y,
                             self.DEPTH_INK, 3)
            draw_readable_text(f"{label} depth line  y={int(line_y)}",
                               span.left - 40, line_y + 10, self.DEPTH_INK,
                               font_size=15)
            if behind_test(y):
                behind_any = True
                # A line from the boots to whichever boundary he is behind,
                # so it is obvious which one and by how much.
                arcade.draw_line(x, y, x, line_y, self.DEPTH_INK, 1)

        arcade.draw_circle_filled(x, y, 5, self.HITBOX_INK)
        arcade.draw_lrbt_rectangle_outline(x - self.FOOT_HALF_WIDTH,
                                           x + self.FOOT_HALF_WIDTH,
                                           y - self.FOOT_AHEAD,
                                           y + self.FOOT_BEHIND,
                                           self.HITBOX_INK, 2)
        draw_readable_text(f"feet {int(x)}, {int(y)}", x + 24, y + 6,
                           self.HITBOX_INK, font_size=14)
        draw_readable_text("BEHIND an overlay - drawn under it" if behind_any
                           else "IN FRONT of every overlay",
                           x + 24, y - 16,
                           self.DEPTH_INK if behind_any else self.HITBOX_INK,
                           font_size=14)

    def _draw_debug_objects(self):
        """F6: every registered object - its collision rectangle, its id and
        type, and its depth sorting boundary.

        Separate from F3 on purpose. F3 answers "where can I walk", so it shows
        every collision source at once. This answers "what is this object and
        why is it drawn in that order", so it shows identity and sorting and
        marks which objects the player is currently behind."""
        feet_x, feet_y = self.character.feet
        behind_now = []

        for collider in self.obstacles:
            left, right, bottom, top = collider.lrbt
            has_art = collider.has_overlay
            ink = (self.OBJECT_ART_INK if has_art else self.OBJECT_INK)
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, ink, 2)

            # The sorting boundary: the object's ground line. Only meaningful
            # for something with art to sort, so only drawn for those.
            if has_art:
                line_y = collider.ground_y
                arcade.draw_line(left - 30, line_y, right + 30, line_y,
                                 self.DEPTH_INK, 2)
                if collider.behind(feet_y):
                    behind_now.append(collider)

            tag = f"{collider.obj_id} [{collider.kind}]"
            if has_art:
                tag += f" +{collider.overlay_mode}"
            draw_readable_text(tag, left, top + 6, ink, font_size=12)

        # The pen the flock is held to.
        yard_left, yard_bottom, yard_right, yard_top = self._yard_area
        arcade.draw_lrbt_rectangle_outline(yard_left, yard_right, yard_bottom,
                                           yard_top, self.ANIMAL_INK, 2)
        draw_readable_text("coop yard", yard_left + 6, yard_top + 6,
                           self.ANIMAL_INK, font_size=12)

        # Each bird: its solid footprint, its feet, and where it is headed.
        for animal in self.animals:
            left, bottom, right, top = animal.footprint
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top,
                                               self.ANIMAL_INK, 2)
            arcade.draw_circle_filled(animal.x, animal.y, 3, self.ANIMAL_INK)
            if animal.target is not None:
                arcade.draw_line(animal.x, animal.y, animal.target[0],
                                 animal.target[1], self.ANIMAL_INK, 1)
            frame = (f" {animal.clip.index + 1}/{len(animal.clip)}"
                     if animal.clip else "")
            draw_readable_text(
                f"{animal.name} {animal.state} {animal.facing}{frame}",
                left, top + 4, self.ANIMAL_INK, font_size=11)

        # The player's own foot point, which is what every one of those
        # boundaries is compared against.
        arcade.draw_circle_filled(feet_x, feet_y, 5, self.HITBOX_INK)
        draw_readable_text(f"feet {int(feet_x)}, {int(feet_y)}",
                           feet_x + 20, feet_y - 18, self.HITBOX_INK,
                           font_size=13)

        counts = self.obstacles.count_by_kind()
        with_art = len(self.object_overlays)
        lines = [
            "  ".join(f"{kind}:{n}" for kind, n in counts.items() if n)
            + f"   with overlay art: {with_art}",
            ("behind: " + ", ".join(c.obj_id for c in behind_now)
             if behind_now else "behind: nothing"),
        ]
        for row, text in enumerate(lines):
            draw_readable_text(text, 24, SCREEN_HEIGHT - 150 - row * 26,
                               (210, 220, 234), font_size=15)

    def on_draw(self):
        self.clear()
        # Everything inside the canvas camera, so the island is measured in
        # the same 1920x1080 coordinates the mouse arrives in.
        with self.window.canvas_camera.activate():
            if self.island:
                # elapsed drives the surf rolling up the sand.
                self.island.draw(self.elapsed)
                if self.farm_surf:
                    self.farm_surf.draw()
                if self.waterfalls:
                    self.waterfalls.draw()
            else:
                draw_gradient_sky()
                draw_dithered_ground()
            if self.show_mask and self.mask_overlay:
                self.mask_overlay.draw()
            # The plot's own crops - always drawn, tending or not, since a
            # planted tile is world state rather than tending-mode UI. Drawn
            # with the rest of the ground layer, before the player and the
            # building overlays, the same order the flock's shadows go down
            # in relative to the player.
            self._draw_plot_crops()
            # The watering-can splash: drawn right after the crops it lands
            # on, same as the ready-to-harvest sparkle, so a droplet reads
            # as landing on the bed rather than floating over the player or
            # the building overlays drawn later.
            self._draw_water_splashes()
            # The tending-mode cursor sits at the same ground level as the
            # crops it highlights - drawn here, before the player and the
            # building overlays, rather than over them, so it reads as a
            # marking on the bed itself rather than a UI element floating
            # in front of whatever happens to be standing near it.
            if self.tending:
                self._draw_tile_cursor()
            self._draw_player_and_overlays()
            self.butterflies.draw()
            # The mill's dust puffs: drawn AFTER the building overlays
            # rather than alongside the water splash above, unlike a
            # watering droplet. RICE_MILL_BODY's own footprint is exactly
            # where rice_mill_overlay.png is opaque, so a puff drawn any
            # earlier than the overlay was being painted straight over by
            # it every frame - invisible despite being "there". Drawing it
            # last instead puts the dust over the mill's own art, which is
            # also the only way it can read as rising OFF the machine
            # rather than being cut off at its silhouette.
            self._draw_mill_dust()
            # The grit layer draws over the dust cloud, same reasoning as
            # the dust itself: it needs to sit over the mill's own overlay
            # art to read as coming off the wheel rather than being
            # painted over by it.
            self._draw_mill_sand()
            self.sun_rays.draw(self.window.ctx)
            self.distant_birds.draw()
            if self.show_footprints:
                self._draw_debug_collision()
            if self.show_objects:
                self._draw_debug_objects()

            # Drawn over the debug views (if any) but under the editor and the
            # pause overlay, and only while nothing else has grabbed the
            # keyboard - a prompt inviting a key press that would actually be
            # eaten by the editor or the pause menu would be worse than none.
            if not self.editor.active and not self.pause.active:
                if not (self.talking or self.tending or self.journal.active):
                    self.captain_prompt.draw(*self.captain.label_point)
                left, right, bottom, top = farm_colliders.BARN_DOOR_ZONE.lrbt
                self.barn_door_prompt.draw((left + right) / 2, top + 20)
                # Lifted well above RICE_MILL_ZONE's own top+20 (the
                # barn door's own offset) - the mill's dust rises off
                # RICE_MILL_BODY, a good deal further north than the
                # forecourt the prompt is anchored over, and the player
                # standing in that forecourt is tall enough that a +20
                # offset put the prompt behind his own head. +130 clears
                # both the tallest dust puff and the player's head with
                # room to spare.
                left, right, bottom, top = farm_colliders.RICE_MILL_ZONE.lrbt
                self.mill_prompt.draw((left + right) / 2, top + 130)
                if self._egg_target is not None:
                    # Above whichever hen is in range right now, not a fixed
                    # point - she moves, so the prompt follows her.
                    hen = self._egg_target
                    self.egg_prompt.draw(hen.x, hen.y + hen.drawn_height + 20)
                # Not while already tending - the prompt invites the E
                # press that OPENS tending mode, and once it is open that
                # same spot over the plot is busy with the tile cursor and
                # its own menu instead; a "Hold E" prompt hanging there too
                # would be inviting a press that does not do what it says
                # anymore.
                if not self.tending:
                    left, right, bottom, top = farm_colliders.PLOT_BODY.lrbt
                    self.plot_prompt.draw((left + right) / 2, top + 20)

            # Last of all but for the pause menu: the collection banner sits
            # over the debug views and the HUD, the same as PauseOverlay does,
            # because it is telling the player something happened right now.
            self.collection_popup.draw()

            # The flavour line is modal and draws on top, so nothing
            # under it should still read as available.
            if self.talking:
                self.dialogue.draw()
            self.journal.draw()

            if self.editor.active:
                # The editor draws its own title and footer, so the scene's
                # are left off rather than fighting it for the same strip.
                self.editor.draw()
            else:
                if not (self.pause.active or self.talking or self.tending or self.journal.active):
                    self.objective.draw()
                draw_location_title("Farming Island")
                draw_key_hints(self.FOOTER)
            # Last, so the overlay sits over everything rather than under it.
            self.pause.draw()
