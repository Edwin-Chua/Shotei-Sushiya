"""
[Member 3] Scene 3 - the farming island.

Per docs/project_structure.md ss2, this scene is where Shotei comes ashore to
collect rice, vegetables, eggs and beef. This is the opening slice of it: the
island itself, with the player walking its paths.

What is here:
  - the painted map and most of its collision, from core/art.py's
    FarmBackdrop. The sea, the shoreline and the pond are read out of the
    picture's own pixels, and the other buildings are blocked by rectangle.
  - the barn's collision, taken at ground level only from
    scenes/farm_colliders.py, so the player can walk on the grass behind it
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
  - the shared player, controls and pause overlay from core/ and ui/

  - the static obstacles - tree trunks and fence sections - from
    assets/data/farm_obstacles.json via core/colliders.py. Trunks only, so a
    canopy never blocks the grass under it, and the coop fence is a rectangle
    per section with its gateway left open. What each kind does is declared
    once in that module's OBJECT_TYPES registry, not branched on here.
  - the flock: three hens and a rooster from core/animals.py, wandering the
    coop yard. Solid, so the player bumps into them, and depth sorted per bird
    off its current feet rather than a fixed line, because they move.
  - per-object foreground overlays, from core/overlays.py. Any tree or
    building carrying overlay art gets its own depth layer sorting against its
    own ground line, so a canopy hides the player only when he is behind that
    particular tree. The art is attached to an object's id, never to its kind.

Debug keys:
  F1  tint everywhere the painted mask forbids (the whole-island view)
  F3  outline every collider: the building footprints, the door zone, the
      static obstacles coloured by kind, the player's foot hitbox and each
      building's depth sorting line
  F4  open the collider editor - draw, move, resize, retype, assign overlay
      art and save, all with the mouse (ui/collider_editor.py)
  F6  the object view: every object's collision rectangle, its id and type,
      which ones carry overlay art, their sorting boundaries, and which the
      player is currently behind

What is deliberately NOT here yet:
  - canopy art for the other trees. One test tree is wired up
    (tree_overlay.png); the rest are collision-only until their art exists.
    Attaching it is an F4 job, not a code change - select the tree, press O.
  - the five stations (plot, rice mill, coop, barn, cattle) and their
    minigames, and the scene's particle and audio effects.
  - collision on the rocks and crates. Draw them in with F4.

Launched directly by run_farm.py, and constructed with the shared GameState
so it can also be reached from the scene before it.
"""

import os

import arcade

from core.animals import Hen, Rooster, WanderingAnimal, action_set
from core.art import get_farm_backdrop, make_sprite
from core.audio import get_click_sound, get_farm_music
from core.colliders import ColliderLayer
from core.overlays import OverlayLibrary
from core.constants import (
    BARN_OVERLAY,
    HEN_FRAMES,
    ROOSTER_FRAMES,
    FARM_OBSTACLES_JSON,
    RICE_MILL_OVERLAY,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from core.controls import JUMP, ROD, PlayerControls
from core.player import DirectionalCharacter, get_character_art
from core.state import GameState
from scenes import farm_colliders
from ui.collider_editor import ColliderEditor
from ui.menu import (
    PauseOverlay,
    draw_dithered_ground,
    draw_footer,
    draw_gradient_sky,
    draw_readable_text,
)


class FarmIslandScene(arcade.View):
    """Momoshima's neighbour: the farming island, walked end to end."""

    FOOTER = ("WASD walk - SPACE hop - Q rod - F1 mask - F3 colliders - "
              "F4 edit - F6 objects - ESCAPE pause")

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
    # Measured out from the feet point core/player.py reports.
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

    def __init__(self, state: GameState = None):
        super().__init__()
        self.state = state or GameState()
        self.controls = PlayerControls()
        self.elapsed = 0.0

        # One player per track for the whole run, so the music survives this
        # scene being rebuilt - which happens on every trip out and back.
        self.music = get_farm_music()

        # The map, its sea/land masks and its surf, read once per run.
        # None if the picture is missing, which drops the scene back to the
        # painted backdrop and the rectangular bound above.
        self.island = get_farm_backdrop()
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
        # crates - as editable data rather than code. See core/colliders.py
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
        start = self.START_AT
        if self.island:
            start = self.island.nearest_land(*start)
        self.character = DirectionalCharacter(art, *start)
        # Through a SpriteList: a bare Sprite has no draw() of its own in
        # Arcade 3, so a character outside a list simply never appears.
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)
        self.character.place_feet(*start)
        self.character.update_animation(0.0)

        self.pause = PauseOverlay(self)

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

        Nothing in core/player.py changes: walk() still tries the full step,
        then each axis on its own, so diagonal movement and sliding along a
        wall behave exactly as they did. All that is different is that this
        answers for a small box instead of a single pixel."""
        return all(self._standable(px, py) for px, py in self._foot_box(x, y))

    # -- input ----------------------------------------------------------------
    def on_key_press(self, key, modifiers):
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
        # underneath it - the same precedence the dialogue box takes in
        # playground.py.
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

    def _toggle_mask(self):
        """Show or hide the painted-mask tint. Built on the first press rather
        than at load, since a scene that is never debugged should not pay for
        a full-screen overlay it never shows."""
        if self.island is None:
            return
        if self.mask_overlay is None:
            self.mask_overlay = self.island.blocked_overlay()
        self.show_mask = not self.show_mask

    def on_key_release(self, key, modifiers):
        # Always, paused or not. A release that never arrives is a key the
        # controls believe is still down.
        self.controls.on_key_release(key)

    def on_mouse_motion(self, x, y, dx, dy):
        self.pause.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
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
        # Frozen while the editor is up: a box being dragged should not also
        # be walked away from.
        if self.pause.active or self.editor.active:
            return
        self.elapsed += dt
        self.controls.update(dt)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self._can_stand)
        self.character.update_animation(dt)

        # The flock pecks about. Updated after the player has moved, so a bird
        # testing whether it may step somewhere sees where he actually is this
        # frame rather than where he was last.
        for animal in self.animals:
            animal.update(dt)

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
        # ever lands on top of the animal standing next to it - the same
        # shadows-then-bodies order playground.py uses.
        for animal in self.animals:
            animal.draw_shadow()
        for overlay in not_behind:
            overlay.draw()
        self.character.draw_shadow()
        self.characters.draw()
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
            else:
                draw_gradient_sky()
                draw_dithered_ground()
            if self.show_mask and self.mask_overlay:
                self.mask_overlay.draw()
            self._draw_player_and_overlays()
            if self.show_footprints:
                self._draw_debug_collision()
            if self.show_objects:
                self._draw_debug_objects()

            if self.editor.active:
                # The editor draws its own title and footer, so the scene's
                # are left off rather than fighting it for the same strip.
                self.editor.draw()
            else:
                draw_readable_text("Farming Island", SCREEN_WIDTH / 2,
                                   SCREEN_HEIGHT - 70, (255, 250, 230),
                                   font_size=26, anchor_x="center")
                draw_footer(self.FOOTER)
            # Last, so the overlay sits over everything rather than under it.
            self.pause.draw()
