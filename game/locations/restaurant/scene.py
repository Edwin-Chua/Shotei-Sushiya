"""
game/locations/restaurant/scene.py - [Member 1] Scene 1: Home Restaurant.

The adventure opening (docs/Scene1_Req.md). Shotei wakes to a quiet morning
on her island; a postman's boat sails in; he hands over a letter from her
family, an archipelago map and an ingredient checklist; his boat leaves; and
the travel map (M) opens the way to Momoshima Fishing Island.

How it is put together, so the requirements can be traced to the code:

  - The island is the painting assets/backgrounds/scene1.png. Its collision
    comes from RestaurantBackdrop's JSON outline and blocked regions,
    combined with the saved F4 obstacle layer.
  - Movement and conversations use game.shared.player and game.shared.dialogue.
    HoldPrompt lives in game.shared.interaction; GameplayScene supplies pause.
  - Story progress is a small phase machine (PHASE_*), and the conversation is
    a list of beats per script ("say" a line, show a "doc", "do" something).
    Each script remembers how far it got, so backing out of the delivery with
    ESCAPE and holding E again resumes exactly where it stopped (S1-F12), and
    the GameState flags are set once per item however often a beat replays
    (S1-F22).
  - Persistent progress lives ONLY in the shared GameState (has_letter,
    has_map, has_menu). The phase machine is scene-local animation progress.
  - Effects (game/shared/particles.py) and timers run off dt, are capped in number,
    and stop when the scene stops updating - which is what pausing does.

The postman and boat use supplied transparent sheets. Boat sailing audio is
owned by this scene; grounded footsteps come from the shared player. The music
is the shared island track that is already playing on the title screen.
"""

from game.shared.animation import Clip
import math
import time
import random

import arcade

from game.gameplay import GameplayScene

from game.locations.restaurant.backdrop import get_restaurant_backdrop
from game.locations.restaurant.lighting import Sunbeams
from game.shared.audio import (get_click_sound, get_collected_sound, get_restaurant_music,
                               play_music)
from game.shared.world.collision import PROP, ColliderLayer
from game.app.constants import FISHERMEN, SCENE1_OBSTACLES_JSON, SCREEN_HEIGHT, SCREEN_WIDTH
from game.shared.player.controls import CHECKLIST, JUMP, MAP
from game.shared.world.npc import NPC
from game.shared.particles import ParticleField, RippleField
from game.shared.player.character import DirectionalCharacter
from game.shared.player.art import get_character_art
from game.app.session import GameState
from game.shared.dialogue.voice import get_voice
from dev.collider_editor import ColliderEditor
from game.shared.dialogue.box import DialogueBox
from game.app.travel import ISLANDS, enter_kitchen, is_open, travel_to, warm_kitchen, warm_up
from game.shared.interaction import HoldPrompt
from game.shared.journal.documents import (DocumentPopup, LETTER, MAP as MAP_DOC, MENU,
                                           ingredients_collected)
from game.shared.text import game_font, label
from game.shared.widgets import panel
from game.shared.widgets.hints import draw_key_hints
from game.locations.restaurant.art import (
    get_delivery_textures,
    get_boat_water_textures,
    get_waterfall_textures,
)
from game.shared.audio import create_boat_sail_sound
from game.locations.restaurant.story import build_scripts


# ---------------------------------------------------------------------------
# Story phases (scene-local). Persistent milestones are GameState flags.
# ---------------------------------------------------------------------------
PHASE_INTRO = "intro"
PHASE_BOAT = "boat_arriving"
PHASE_WAITING = "postman_waiting"
PHASE_DELIVERY = "delivering"
PHASE_DEPARTING = "departing"
PHASE_CLOSING = "closing"
PHASE_READY = "adventure_ready"


def _flip_y(y_down):
    """Painting rows count down the image; Arcade counts up."""
    return SCREEN_HEIGHT - y_down


def _smoothstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


class Scene1RestaurantScene(GameplayScene):
    """Shotei's island on the morning the letter arrives."""

    FOOTER = ("WASD walk - Hold SHIFT to run - SPACE hop - Hold E to interact - M map - "
              "TAB/I checklist - F1 mask - F4 edit mask - ESCAPE pause")

    SEA = (38, 122, 150)
    FALLBACK_AREA = (700, 130, 1500, 740)

    # Where she starts: on the gravel in front of the restaurant steps
    # (Arcade coordinates, y up). Snapped onto the mask at load.
    START_AT = (1190, _flip_y(520))

    # Boots hitbox (same idea as the farm island: feet, not the straw hat).
    FOOT_HALF_WIDTH = 15
    FOOT_AHEAD = 9
    FOOT_BEHIND = 4

    # The postman's boat: a polyline out at sea, ending alongside the dock.
    # The sea is open to the south-east of the dock; the course is entirely
    # on water. Arcade coordinates.
    BOAT_PATH = ((2200, 92), (1780, 104), (1462, 112))
    ARRIVE_SECONDS = 8.0
    DEPART_SECONDS = 7.0
    DISEMBARK_SECONDS = 1.4
    BOAT_SCALE = 0.75               # scale the original boat and sailor together
    DECK_OFFSET = (35 * BOAT_SCALE, 14 * BOAT_SCALE)
    DOCK_SPOT = (1245, 140)         # fully on the planks, clear of the dock edge
    POSTMAN_HEIGHT = 100

    # The restaurant's front door: Hold E on the top step to go inside to the
    # kitchen (Scene 4), once the delivery is done.
    DOOR_SPOT = (1195, 650)
    DOOR_RADIUS = 55

    # Lanterns, canvas pixels with y DOWN, read off the painting. They are
    # only given a warm flickering glow - the lamps themselves are painted.
    HOUSE_LANTERNS = ((875, 305), (995, 325), (1058, 322), (1110, 322),
                      (1278, 322), (1328, 322), (1388, 325), (950, 300))
    PATH_LANTERNS = ((722, 562), (1132, 634), (1278, 430), (1323, 704),
                     (787, 768), (1643, 420), (1703, 380), (1502, 240))

    # Waterfall bases that throw spray: (x, y down, half-width of the spray).
    MIST_SOURCES = ((958, 528, 32), (612, 892, 48))
    MIST_RATE = 10.0                # particles a second per source

    ADVANCE_KEYS = (arcade.key.E, arcade.key.ENTER, arcade.key.RETURN)
    MASK_KEY = arcade.key.F1
    EDITOR_KEY = arcade.key.F4

    def __init__(self, state: GameState = None, spawn_at=None):
        """`spawn_at`: arriving back by boat (travel.ISLANDS["home"].arrival).
        The opening story is skipped and the player stands at the dock."""
        super().__init__(state)
        self.music = get_restaurant_music()

        self.island = get_restaurant_backdrop()
        self.mask_overlay = None
        self.show_mask = False

        # Hand-drawn collision on top of the painted mask: boxes that block,
        # and "walkable" boxes that open ground back up. Edited in game with
        # F4 and saved to assets/data/scene1_obstacles.json (CTRL+S).
        self.obstacles = ColliderLayer.load(SCENE1_OBSTACLES_JSON)
        self.editor = ColliderEditor(self.obstacles, default_kind=PROP)

        # -- who is talking ---------------------------------------------------
        self.player_name = FISHERMEN[self.state.character][0]
        self.player_voice = ("shotei" if self.state.character == "female"
                             else "player_male")
        get_voice(self.player_voice)
        get_voice("postman")

        # -- the player -------------------------------------------------------
        art = get_character_art(self.state.character)
        start = spawn_at or self.START_AT
        if self.island:
            start = self.island.nearest_land(*start)
        self.character = DirectionalCharacter(art, *start)
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)
        self.character.place_feet(*start)
        self.character.update_animation(0.0)

        # -- the postman and his boat ----------------------------------------
        textures = get_delivery_textures()
        self.rowing = Clip(textures["row_west"], .18)
        self.rising = Clip(textures["rise_west"], .25, loop=False)
        self.sitting = Clip(list(reversed(textures["rise_west"])), .25, loop=False)
        self.postman = NPC(*self.DOCK_SPOT, name="Postman", voice="postman",
                           lines=(), texture=textures["postman"],
                           foot_width=34, foot_behind=8, foot_ahead=12,
                           interact_radius=170)
        self.postman_mode = "away"       # away | aboard | disembark | dock | boarding
        self.postman_timer = 0.0
        self.postman_solid = False
        self.boat_mode = "away"          # away | arriving | docked | departing
        self.boat_timer = 0.0
        self.boat_audio = create_boat_sail_sound()
        self.boat = arcade.Sprite()
        self.boat.texture = textures["boat_west"]
        self.boat.scale = self.BOAT_SCALE
        self.boat_sprites = arcade.SpriteList()
        self.boat_sprites.append(self.boat)
        self.boat_pos = self.BOAT_PATH[0]
        water = get_boat_water_textures()
        self.bow_clip = Clip(water["bow_west"], 0.12)
        self.wake_clip = Clip(water["wake_west"], 0.14)
        self.dock_clip = Clip(water["dock_west"], 0.18, loop=False)
        self.dock_clip.finished = True
        self.water_sprites = arcade.SpriteList()
        self.bow_effect = arcade.Sprite(water["bow_west"][0])
        self.wake_effect = arcade.Sprite(water["wake_west"][0])
        self.dock_effect = arcade.Sprite(water["dock_west"][0])
        for sprite in (self.bow_effect, self.wake_effect, self.dock_effect):
            sprite.visible = False
            self.water_sprites.append(sprite)
        self._next_wake = 0.0
        self._next_dock_ripple = 0.0

        # -- effects ----------------------------------------------------------
        self.ripples = RippleField(max_count=40)
        self.splashes = ParticleField(max_count=120)
        self.mist = ParticleField(max_count=140)
        self.waterfall_sprites = arcade.SpriteList()
        self.waterfall_clips = []
        fall_art = get_waterfall_textures()
        for name, x, y_down, speed in (
                ("small_flow", 964, 494, .13), ("large_flow", 623, 793, .10),
                ("small_foam", 958, 530, .15), ("large_foam", 612, 892, .12)):
            clip = Clip(fall_art[name], speed)
            sprite = arcade.Sprite(clip.texture, center_x=x, center_y=_flip_y(y_down))
            self.waterfall_sprites.append(sprite)
            self.waterfall_clips.append((clip, sprite))
        self.sparkles = ParticleField(max_count=90)
        self.sunbeams = Sunbeams()
        self._mist_owed = [0.0] * len(self.MIST_SOURCES)
        self._lantern_phase = [random.uniform(0, math.tau)
                               for _ in self.HOUSE_LANTERNS + self.PATH_LANTERNS]

        # -- interaction and presentations -----------------------------------
        self.postman_prompt = HoldPrompt(label="Hold E to talk to the postman")
        self.door_prompt = HoldPrompt(label="Hold E to enter")
        self.dialogue = None
        self.document = None
        self.document_scripted = False
        self.script_name = None
        self.progress = {"intro": 0, "delivery": 0, "closing": 0}
        self.scripts = self._build_scripts()
        self.phase = PHASE_INTRO
        self.started = False
        if spawn_at is not None:     # back from another island: story done
            self.phase = PHASE_READY
            self.started = True
        self.transitioning = False

    # ======================================================================
    # Lifecycle
    # ======================================================================
    def on_show_view(self):
        arcade.set_background_color(self.SEA)
        # Scene 1's own track replaces the menu music; returning from the
        # pause menu's Settings or Guide finds it already playing.
        play_music(self.music)
        get_click_sound().load()
        if not self.started:
            # Once per scene: on_show_view runs again on every return from
            # the pause overlay's Settings/Guide screens.
            self.started = True
            self._start_script("intro")

    def on_hide_view(self):
        """Nothing to release here: every emitter is a field owned by this
        scene, and it is dropped with the scene. The shared music keeps
        playing for whatever comes next."""
        self.boat_audio.stop()

    # ======================================================================
    # The story, as scripts
    # ======================================================================
    def _build_scripts(self):
        return build_scripts(self.player_name, self.player_voice,
                             self.state.character, self._begin_boat,
                             self._begin_departure)

    def _start_script(self, name):
        self.script_name = name
        self._show_beat()

    def _show_beat(self):
        """Put up the current beat of the running script, running any silent
        "do" beats on the way, or finish the script if it has run out."""
        name = self.script_name
        beats = self.scripts[name]
        while self.progress[name] < len(beats):
            beat = beats[self.progress[name]]
            kind = beat[0]
            if kind == "say":
                _, speaker, voice_key, text = beat
                self._open_dialogue(speaker, voice_key, text)
                return
            if kind == "doc":
                self._open_document(beat[1], scripted=True)
                return
            beat[1]()                       # a "do" beat
            self.progress[name] += 1
        self.script_name = None
        self._script_finished(name)

    def _script_finished(self, name):
        if name == "closing":
            self.phase = PHASE_READY

    def _beat_done(self):
        """The presentation for the current beat has been acknowledged."""
        self.dialogue = None
        self.document = None
        if self.script_name is None:
            return
        self.progress[self.script_name] += 1
        self._show_beat()

    # -- presentations --------------------------------------------------------
    def _open_dialogue(self, speaker, voice_key, text):
        self.controls.clear()
        voice = get_voice(voice_key) if voice_key else None
        self.dialogue = DialogueBox(text, (), self._dialogue_dismissed,
                                    speaker=speaker or None, voice=voice)

    def _dialogue_dismissed(self, _label):
        """A right-click: treat like ESCAPE."""
        self._abort_presentation()

    def _say_once(self, text, speaker="", voice_key=None):
        """A one-off message outside any script."""
        self.script_name = None
        self._open_dialogue(speaker, voice_key, text)

    def _open_document(self, kind, scripted):
        self.controls.clear()
        self.document = DocumentPopup(kind, self.state)
        self.document_scripted = scripted
        self._paper_burst()
        if scripted:
            self._receive(kind)

    def _receive(self, kind):
        """Set the shared flag for a delivered item - once per item, however
        many times the beat is replayed - and chime for the map and the
        checklist (S1-F21, S1-F22). Nothing here touches the inventory."""
        flag = {LETTER: "has_letter", MAP_DOC: "has_map", MENU: "has_menu"}[kind]
        if getattr(self.state, flag):
            return
        setattr(self.state, flag, True)
        if kind != LETTER:
            get_collected_sound().play()

    def _abort_presentation(self):
        """ESCAPE on a dialogue or document: close it without advancing.

        The delivery keeps its place (progress[] is untouched) and drops back
        to "waiting", so holding E at the postman resumes it (S1-F12). The
        intro and closing scripts are skipped to their ends, since nothing is
        lost by that."""
        self.dialogue = None
        self.document = None
        self.controls.clear()
        self.postman_prompt.reset()
        name = self.script_name
        if name is None:
            return
        self.script_name = None
        if name == "delivery":
            self.phase = PHASE_WAITING
            return
        self.progress[name] = len(self.scripts[name])
        if name == "intro":
            # Skipping the narration must not skip the silent beat that sets
            # the story moving: the boat still sails in.
            self._begin_boat()
        self._script_finished(name)

    @property
    def talking(self):
        return self.dialogue is not None

    @property
    def presenting(self):
        return self.dialogue is not None or self.document is not None

    # ======================================================================
    # Phase transitions
    # ======================================================================
    def _begin_boat(self):
        if self.boat_mode != "away":
            return
        self.phase = PHASE_BOAT
        self.boat_mode = "arriving"
        self.boat_timer = 0.0
        self.postman_mode = "aboard"
        self._textures_face("west")

    def _begin_delivery(self):
        self.phase = PHASE_DELIVERY
        self._start_script("delivery")

    def _begin_departure(self):
        self.phase = PHASE_DEPARTING
        self.postman_mode = "boarding"
        self.postman_timer = 0.0
        self.postman_solid = False
        self.postman_prompt.reset()

    def _textures_face(self, side):
        textures = get_delivery_textures()
        mode = self.postman_mode
        if mode == "rising":
            action, index = "rise", self.rising.index
        elif mode == "sitting":
            action, index = "rise", 3 - self.sitting.index
        elif mode == "aboard":
            action, index = "row", self.rowing.index
        else:
            action, index = "empty", 0
        texture = textures[f"{action}_{side}"][index]
        if self.boat.texture is not texture:
            self.boat.texture = texture

    # ======================================================================
    # Ground rules
    # ======================================================================
    def _foot_box(self, x, y):
        west, east = x - self.FOOT_HALF_WIDTH, x + self.FOOT_HALF_WIDTH
        south, north = y - self.FOOT_AHEAD, y + self.FOOT_BEHIND
        return ((x, y), (west, south), (east, south), (west, north), (east, north))

    def _standable(self, x, y):
        if self.postman_solid and self.postman.blocks(x, y):
            return False
        # Drawn boxes outrank the painted mask in both directions: a
        # walkable box opens ground the mask blocks, and any other box
        # closes ground the mask leaves open.
        if self.obstacles.opens(x, y):
            return True
        if self.obstacles.blocks(x, y):
            return False
        if self.island:
            return self.island.is_land(x, y)
        left, bottom, right, top = self.FALLBACK_AREA
        return left <= x <= right and bottom <= y <= top

    def _can_stand(self, x, y):
        return all(self._standable(px, py) for px, py in self._foot_box(x, y))

    # ======================================================================
    # Input
    # ======================================================================
    def on_key_press(self, key, modifiers):
        if self.document is not None:
            if self.document.on_key_press(key):     # travel map: pick an island
                return
            self._document_key(key)
            return
        if self.talking and self.dialogue.options:
            # A question (the dock sign): W/S or arrows move, ENTER picks,
            # ESCAPE backs out - handled by the box itself.
            self.dialogue.on_key_press(key)
            return
        if self.talking:
            if key == arcade.key.ESCAPE:
                self._abort_presentation()
            elif key in self.ADVANCE_KEYS:
                self._advance()
            return
        # The editor's toggle first, so it can close itself; while open it
        # owns the keyboard ahead of the pause overlay (ESCAPE closes it).
        if key == self.EDITOR_KEY:
            self.editor.toggle()
            self.controls.clear()
            if self.editor.active:
                self._ensure_mask_overlay()
            return
        if self.editor.on_key_press(key, modifiers):
            return
        if self.pause.on_key_press(key, modifiers):
            return
        if key == self.MASK_KEY:
            self._toggle_mask()
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == MAP and self.state.has_map:
            if self.phase == PHASE_READY:
                self._travel()           # after the delivery, the map is for sailing
            else:
                self._open_document(MAP_DOC, scripted=False)
        elif action == CHECKLIST and self.state.has_menu:
            self._open_document(MENU, scripted=False)

    def _document_key(self, key):
        document = self.document
        if key == arcade.key.ESCAPE:
            self._close_document_early()
        elif not document.can_dismiss:
            return
        elif key in self.ADVANCE_KEYS or self._reopen_key(key, document.kind):
            self._document_done()

    @staticmethod
    def _reopen_key(key, kind):
        if kind == MAP_DOC:
            return key == arcade.key.M
        if kind == MENU:
            return key in (arcade.key.TAB, arcade.key.I)
        return False

    def _document_done(self):
        if self.document_scripted:
            self._beat_done()
        else:
            self._close_reopened()

    def _close_document_early(self):
        """ESCAPE / right-click: dismissible at any moment. A scripted
        document keeps its place in the delivery; a reopened one just closes."""
        if self.document_scripted:
            self._abort_presentation()
        else:
            self._close_reopened()

    def _close_reopened(self):
        self.document = None
        self.controls.clear()

    def _advance(self):
        """E/Enter on a line: finish the typewriter first, then move on. A
        press while text is still arriving reveals it rather than skipping
        the line, so nothing unread is lost."""
        if not self.dialogue.finished:
            self.dialogue.skip()
            return
        if self.script_name is None:
            self.dialogue = None
            self.controls.clear()
            return
        self._beat_done()


    def on_mouse_motion(self, x, y, dx, dy):
        if self.document is not None:
            self.document.on_mouse_motion(x, y)
            return
        if self.talking and self.dialogue.options:
            self.dialogue.on_mouse_motion(x, y)
            return
        if self.presenting or self.editor.active:
            return
        self.pause.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.document is not None:
            if self.document.on_mouse_press(x, y, button):     # travel map
                return
            if self.document.travel and button == arcade.MOUSE_BUTTON_LEFT:
                return          # a click on the sea does not close the travel map
            if button == arcade.MOUSE_BUTTON_LEFT and self.document.can_dismiss:
                self._document_done()
            elif button == arcade.MOUSE_BUTTON_RIGHT:
                self._close_document_early()
            return
        if self.talking and self.dialogue.options:
            self.dialogue.on_mouse_press(x, y, button)
            return
        if self.talking:
            if button == arcade.MOUSE_BUTTON_LEFT:
                self._advance()
            else:
                self._abort_presentation()
            return
        if self.editor.on_mouse_press(x, y, button, modifiers):
            return
        self.pause.on_mouse_press(x, y, button, modifiers)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.editor.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_release(self, x, y, button, modifiers):
        self.editor.on_mouse_release(x, y, button, modifiers)

    def _ensure_mask_overlay(self):
        """The red tint of the painted mask, built the first time it is
        wanted. It shows only the painted mask - the editor's own boxes are
        outlined on top of it."""
        if self.island is not None and self.mask_overlay is None:
            self.mask_overlay = self.island.blocked_overlay()

    def _toggle_mask(self):
        if self.island is None:
            return
        self._ensure_mask_overlay()
        self.show_mask = not self.show_mask

    # ======================================================================
    # The frame
    # ======================================================================
    def on_update(self, dt):
        self.music.keep_going(dt)
        # Frozen while the editor is up: a box being dragged should not also
        # be walked away from.
        if self.pause.active or self.editor.active:
            self.boat_audio.stop()
            return
        if self.document is not None:
            self.boat_audio.stop()
            self.document.update(dt)
            self.sparkles.update(dt)
            self._stand_still(dt)
            return
        if self.talking:
            self.boat_audio.stop()
            self.dialogue.update(dt)
            self.sparkles.update(dt)
            self._stand_still(dt)
            return

        self.elapsed += dt
        self.controls.update(dt)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self._can_stand,
                            running=self.controls.running)
        self.character.update_animation(dt)

        self._update_boat(dt)
        self._update_postman(dt)
        self.boat_audio.set_active(self.boat_mode in ("arriving", "departing"))
        self._update_effects(dt)
        self._update_interactions(dt)

    def _stand_still(self, dt):
        if self.postman_mode == "dock":
            self._update_postman(dt)
        self.character.walk(0, 0, dt)
        self.character.update_animation(dt)

    # -- interactions ---------------------------------------------------------
    def _update_interactions(self, dt):
        feet = self.character.feet
        near_postman = (self.phase == PHASE_WAITING
                        and self.postman_mode == "dock"
                        and self.postman.in_range(*feet))
        if self.postman_prompt.update(dt, near_postman,
                                      self.controls.interact_seconds):
            self._begin_delivery()
            return
        at_door = (self.phase == PHASE_READY and
                   math.hypot(feet[0] - self.DOOR_SPOT[0],
                              feet[1] - self.DOOR_SPOT[1]) <= self.DOOR_RADIUS)
        # The kitchen stays locked until every checklist ingredient is in.
        have, need = ingredients_collected(self.state)
        ready = have >= need
        if at_door and ready:
            warm_kitchen()               # load the kitchen while the player is here
        if self.door_prompt.update(dt, at_door, self.controls.interact_seconds):
            if not ready:
                self._say_once(f"I can't start cooking yet - I need every ingredient "
                               f"for the feast first. ({have} / {need} collected. "
                               "Press TAB to check the list.)",
                               self.player_name, self.player_voice)
                return
            self.transitioning = True
            self.controls.clear()
            enter_kitchen(self)

    SAIL, STAY = "Set sail", "Not yet"

    def _travel(self):
        """M once the delivery story is done: open the map in travel mode so
        the player picks an island (S1-F30). One whose scene is not built in
        this checkout says so on the map (S1-F32)."""
        if self.transitioning:
            return
        get_click_sound().play()
        self.controls.clear()
        for key in ISLANDS:          # start loading while the player decides
            if key != "home":
                warm_up(key)
        self.document = DocumentPopup(MAP_DOC, self.state, on_travel=self._map_picked)
        self.document_scripted = False
        self._paper_burst()

    def _map_picked(self, key):
        """An island was clicked on the travel map: confirm, then sail."""
        self.document = None
        self.script_name = None
        self._sail_to = key
        self.dialogue = DialogueBox(f"Sail to {ISLANDS[key].name}?", [self.SAIL, self.STAY],
                                    self._sail_confirmed)

    def _sail_confirmed(self, label):
        self.dialogue = None
        if label != self.SAIL:
            return
        # The same GameState sails with the player (S1-F31).
        self.transitioning = True
        self.controls.clear()
        travel_to(self, self._sail_to)

    # -- boat and postman -----------------------------------------------------
    def _path_point(self, u):
        """A point `u` (0..1) of the way along BOAT_PATH."""
        lengths = [math.dist(a, b) for a, b in zip(self.BOAT_PATH, self.BOAT_PATH[1:])]
        target = min(max(u, 0.0), 1.0) * sum(lengths)
        for (a, b), length in zip(zip(self.BOAT_PATH, self.BOAT_PATH[1:]), lengths):
            if target <= length or (a, b) == (self.BOAT_PATH[-2], self.BOAT_PATH[-1]):
                f = 0.0 if length == 0 else min(target / length, 1.0)
                return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            target -= length
        return self.BOAT_PATH[-1]

    def _update_boat(self, dt):
        mode = self.boat_mode
        moving = False
        if mode == "arriving":
            self.boat_timer += dt
            p = min(self.boat_timer / self.ARRIVE_SECONDS, 1.0)
            u = 1.0 - (1.0 - p) ** 2                # decelerating into the dock
            self.boat_pos = self._path_point(u)
            moving = p < 1.0
            if p >= 1.0:
                self.boat_mode = "docked"
                self._dock_burst()
                self.postman_mode = "rising"
                self.rising.reset()
                self.postman_timer = 0.0
        elif mode == "departing":
            self.boat_timer += dt
            p = min(self.boat_timer / self.DEPART_SECONDS, 1.0)
            self.boat_pos = self._path_point(1.0 - p * p)   # accelerating away
            moving = p < 1.0
            if p >= 1.0:
                self.boat_mode = "away"
                self.postman_mode = "away"
                self.phase = PHASE_CLOSING
                self._start_script("closing")
        elif mode == "docked":
            self.boat_pos = self.BOAT_PATH[-1]

        bob = math.sin(self.elapsed * 2.0) * 3.0 if mode != "away" else 0.0
        self.boat.center_x = self.boat_pos[0]
        self.boat.center_y = self.boat_pos[1] + 90 * self.BOAT_SCALE + bob
        self._update_boat_water(dt, moving, mode)

        if mode == "docked":
            self._next_dock_ripple -= dt
            if self._next_dock_ripple <= 0.0:
                self._next_dock_ripple = 1.3
                self.ripples.add(self.boat_pos[0] - 70, self.boat_pos[1] - 6,
                                 life=2.2, max_radius=60,
                                 colour=(240, 252, 255, 110), width=2)
        self._textures_face("east" if mode == "departing" else "west")

    def _update_boat_water(self, dt, moving, mode):
        water = get_boat_water_textures()
        side = "east" if mode == "departing" else "west"
        direction = 1 if side == "east" else -1
        x, y = self.boat_pos
        for effect, clip, name in ((self.bow_effect, self.bow_clip, "bow"),
                                   (self.wake_effect, self.wake_clip, "wake")):
            effect.visible = moving
            if moving:
                clip.advance(dt)
                effect.texture = water[f"{name}_{side}"][clip.index]
                effect.center_y = y + 30
        self.bow_effect.center_x = x + direction * 78
        self.wake_effect.center_x = x - direction * 120
        self.dock_effect.visible = not self.dock_clip.finished
        if self.dock_effect.visible:
            self.dock_clip.advance(dt)
            self.dock_effect.texture = self.dock_clip.texture
            self.dock_effect.visible = not self.dock_clip.finished

    def _dock_burst(self):
        """Play the generated docking splash once at the hull contact point."""
        self.dock_clip.reset()
        self.dock_effect.center_x = self.boat_pos[0] - 95 * self.BOAT_SCALE
        self.dock_effect.center_y = self.boat_pos[1] + 20

    def _deck_spot(self):
        """Where the postman's boots rest on the boat right now."""
        return (self.boat_pos[0] + self.DECK_OFFSET[0],
                self.boat_pos[1] + self.DECK_OFFSET[1])

    def _set_postman(self, x, y):
        self.postman.x, self.postman.y = x, y
        self.postman.base_y = y + self.postman.texture.height / 2
        self.postman.sprite.center_x = x
        self.postman.sprite.center_y = self.postman.base_y

    def _update_postman(self, dt):
        mode = self.postman_mode
        textures = get_delivery_textures()
        self.rowing.advance(dt)
        if mode == "rising":
            if self.rising.advance(dt):
                self.postman_mode = "disembark"
                self.postman_timer = 0.0
        elif mode == "sitting":
            if self.sitting.advance(dt):
                self.postman_mode = "aboard"
                self.boat_mode = "departing"
                self.boat_timer = 0.0
        elif mode in ("disembark", "boarding"):
            self.postman_timer += dt
            progress = min(1.0, self.postman_timer / self.DISEMBARK_SECONDS)
            f = _smoothstep(progress)
            deck = self._deck_spot()
            start, end = (deck, self.DOCK_SPOT) if mode == "disembark" else (self.DOCK_SPOT, deck)
            # Scripted jumps use these anchors directly, ignoring F4 obstacles.
            self.postman.texture = textures["jump"][min(3, int(progress * 4))]
            self.postman.sprite.texture = self.postman.texture
            self._set_postman(start[0] + (end[0] - start[0]) * f,
                              start[1] + (end[1] - start[1]) * f + math.sin(math.pi * f) * 65)
            if progress >= 1:
                if mode == "disembark":
                    self.postman_mode = "dock"
                    self.postman_solid = True
                    self.phase = PHASE_WAITING
                else:
                    self.postman_mode = "sitting"
                    self.sitting.reset()
        elif mode == "dock":
            dx = self.character.feet[0] - self.postman.x
            dy = self.character.feet[1] - self.postman.y
            facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("up" if dy > 0 else "down")
            self.postman.texture = textures[facing][0]
            self.postman.sprite.texture = self.postman.texture
            self._set_postman(*self.DOCK_SPOT)
            self.postman.update(dt)
        self._textures_face("east" if self.boat_mode == "departing" else "west")

    # -- effects --------------------------------------------------------------
    def _update_effects(self, dt):
        for clip, sprite in self.waterfall_clips:
            clip.advance(dt)
            sprite.texture = clip.texture
        self.ripples.update(dt)
        self.splashes.update(dt)
        self.sparkles.update(dt)
        self.mist.update(dt)
        self.sunbeams.update(dt)
        for index, (x, y_down, spread) in enumerate(self.MIST_SOURCES):
            self._mist_owed[index] += dt * self.MIST_RATE
            while self._mist_owed[index] >= 1.0:
                self._mist_owed[index] -= 1.0
                self.mist.emit(x + random.uniform(-spread, spread),
                               _flip_y(y_down) + random.uniform(-6, 6),
                               random.uniform(-8, 14), random.uniform(10, 26),
                               random.uniform(1.1, 1.9), random.uniform(9, 15),
                               (236, 248, 255, 120), grow=0.9, soft=True)

    def _paper_burst(self):
        """A brief puff of sparkles when a document opens - one burst, never
        a continuous emitter (S1-V03)."""
        cx, cy = SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 20
        self.sparkles.burst(cx, cy, 30, 230, 1.0, 5, (255, 236, 170, 230),
                            spread=math.tau, gravity=60.0)

    # ======================================================================
    # Drawing
    # ======================================================================
    def _objective(self):
        state = self.state
        if self.phase == PHASE_INTRO:
            return "Explore the restaurant surroundings."
        if self.phase == PHASE_BOAT:
            return "Head toward the dock."
        if self.phase == PHASE_WAITING:
            return "Speak to the postman at the dock."
        if self.phase == PHASE_DELIVERY:
            if not state.has_letter:
                return "Read the family letter."
            if not state.has_menu:
                return "Inspect the travel plan and ingredients."
            return "Say thank you to the postman."
        if self.phase == PHASE_DEPARTING:
            return "Watch the postman leave."
        if self.phase == PHASE_CLOSING:
            return "Time for an adventure!"
        return "Press M to open the map and pick an island to sail to."

    OBJECTIVE_SLIDE = 0.35      # seconds for a new objective to slide in

    def _draw_objective(self):
        """A small quest card in the top-left corner. When the objective
        changes, the card slides in again so the player notices."""
        text = self._objective()
        if getattr(self, "_objective_label", None) is None:
            self._objective_heading = label("OBJECTIVE", 0, 0, panel.CORAL, 15,
                                            anchor_y="center")
            self._objective_label = label("", 0, 0, panel.INK, 23, anchor_y="center")
        if self._objective_label.text != text:
            self._objective_label.text = text
            self._objective_since = time.perf_counter()
        t = min(1.0, (time.perf_counter() - self._objective_since) / self.OBJECTIVE_SLIDE)
        ease = 1 - (1 - t) ** 3
        left = 26 - (1 - ease) * 80
        top = SCREEN_HEIGHT - 24
        width = max(380, self._objective_label.content_width + 120)
        height = 100
        panel.draw_panel(left, top - height, left + width, top, radius=20,
                         rim_width=3)
        badge_x, badge_y = left + 44, top - height / 2
        arcade.draw_circle_filled(badge_x, badge_y - 2, 22, (20, 14, 10, 70))
        arcade.draw_circle_filled(badge_x, badge_y, 21, panel.TIMBER)
        arcade.draw_circle_filled(badge_x, badge_y, 17, panel.CORAL)
        arcade.draw_text("!", badge_x, badge_y + 1, panel.PAPER, 22, anchor_x="center",
                         anchor_y="center", bold=True, font_name=game_font())
        self._objective_heading.position = (left + 80, top - 31)
        self._objective_heading.draw()
        self._objective_label.position = (left + 80, top - 65)
        self._objective_label.draw()

    def _draw_lanterns(self):
        lamps = self.HOUSE_LANTERNS + self.PATH_LANTERNS
        for index, (x, y_down) in enumerate(lamps):
            flicker = 0.78 + 0.22 * math.sin(self.elapsed * 6.0
                                             + self._lantern_phase[index])
            flicker *= 0.9 + 0.1 * math.sin(self.elapsed * 13.0
                                            + self._lantern_phase[index] * 2)
            y = _flip_y(y_down)
            for radius, alpha in ((74, 20), (46, 34), (24, 58)):
                arcade.draw_circle_filled(x, y, radius * (0.9 + 0.1 * flicker),
                                          (255, 196, 96, int(alpha * flicker)))

    def _draw_lighting(self):
        """A warm morning wash and moving sunbeams (lighting.py)."""
        self.sunbeams.draw(self.window.ctx)

    def _draw_actors(self):
        """Player and postman, the one lower on screen in front."""
        show_postman = self.postman_mode in ("dock", "disembark", "boarding")
        if show_postman and self.postman_mode not in ("aboard",):
            self.postman.draw_shadow()
        if show_postman and self.postman.y > self.character.feet[1]:
            self.postman.draw()
            self.character.draw_shadow()
            self.characters.draw()
        else:
            self.character.draw_shadow()
            self.characters.draw()
            if show_postman:
                self.postman.draw()

    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            if self.island:
                self.island.draw(self.elapsed)
            else:
                arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                                  self.SEA)
            self._draw_lanterns()
            self.waterfall_sprites.draw()
            self.ripples.draw()
            self.water_sprites.draw()
            if self.boat_mode != "away":
                self.boat_sprites.draw()
            self.splashes.draw()
            if self.postman_mode == "aboard":
                self._draw_player_only()
            else:
                self._draw_actors()
            self.mist.draw()
            self._draw_lighting()
            if (self.show_mask or self.editor.active) and self.mask_overlay:
                self.mask_overlay.draw()

            self._draw_objective()
            draw_key_hints(self.FOOTER)
            if self.document is not None:
                self.document.draw()
            elif self.talking:
                self.dialogue.draw()
            else:
                self.postman_prompt.draw(*self.postman.label_point)
                self.door_prompt.draw(self.DOOR_SPOT[0], self.DOOR_SPOT[1] + 150)
            self.sparkles.draw()
            self.editor.draw()
            self.pause.draw()

    def _draw_player_only(self):
        self.character.draw_shadow()
        self.characters.draw()
