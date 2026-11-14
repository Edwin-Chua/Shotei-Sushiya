"""
[Member 3] The barn's interior.

Reached by holding E at FarmIslandScene's barn doors (see
FarmIslandScene._begin_barn_entry). A small enclosed room, drawn from
assets/backgrounds/inside_barn.png, with the shared player, controls and pause
overlay - the same shape as scenes/playground.py, cut down to one room with
one way out.

Deliberately NOT reusing FarmBackdrop: that class derives its masks from the
outdoor island's own pixels (sea, shoreline, obstacles measured against that
picture). A barn interior is a plain room with four walls, which is exactly
what playground.py's rectangle-plus-subtracted-footprint approach already
covers, so this follows that pattern instead of stretching the island's mask
machinery over a picture it was never measured against.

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

import arcade

from core.art import make_sprite
from core.audio import get_click_sound, get_farm_music
from core.constants import (
    BACKGROUNDS_DIR,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from core.controls import JUMP, ROD, PlayerControls
from core.player import DirectionalCharacter, get_character_art
from core.render import make_canvas_camera
from core.state import GameState
from ui.dialogue_box import HoldPrompt
from ui.menu import PauseOverlay, draw_footer, draw_readable_text

BARN_INTERIOR_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR),
                                        "inside_barn.png")


class BarnInteriorScene(arcade.View):
    """One room: the inside of the barn."""

    FOOTER = "WASD walk - Hold E at the doors to leave - ESCAPE pause"

    FLOOR = (58, 44, 30)      # shown if the background art is missing

    # Where the boots may go, inset from the canvas edges so the walls read as
    # solid even though there is no painted mask to derive them from.
    WALK_AREA = (260, 140, 1660, 900)

    # The doorway home, at the south wall - the same edge the player walks in
    # through, so leaving retraces the way in. Sized like FarmIslandScene's own
    # BARN_DOOR_ZONE so the "Hold E" gesture feels identical on both sides.
    EXIT_ZONE = (SCREEN_WIDTH / 2 - 120, WALK_AREA[1] - 20,
                 SCREEN_WIDTH / 2 + 120, WALK_AREA[1] + 60)

    # Just inside the doorway, facing out - where the player appears on
    # entry, and where he is stood back at when leaving is decided.
    ENTRY_AT = (SCREEN_WIDTH / 2, WALK_AREA[1] + 40)

    FOOT_HALF_WIDTH = 15
    FOOT_AHEAD = 9
    FOOT_BEHIND = 4

    # How far in the barn's own camera zooms, relative to the shared canvas
    # camera every other scene uses at 1.0. The room reads as a lot of bare
    # wall at zoom 1, so this pulls the view in closer around the player - a
    # starting value to tune further once it is seen in motion, not a
    # measurement of anything in the room itself.
    CAMERA_ZOOM = 1.35

    def __init__(self, state: GameState = None, return_to=None):
        """`return_to` is the position (Arcade x, y) FarmIslandScene should
        stand the player at when he walks back out - the barn doors he
        entered through, not his original spawn, so the round trip reads as
        one doorway rather than a teleport."""
        super().__init__()
        self.state = state or GameState()
        self.return_to = return_to
        self.controls = PlayerControls()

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

        art = get_character_art(self.state.character)
        self.character = DirectionalCharacter(art, *self.ENTRY_AT)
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
        self.pause = PauseOverlay(self)

    def on_show_view(self):
        arcade.set_background_color(self.FLOOR)
        self.music.start()
        get_click_sound().load()

    # -- where the boots may go ------------------------------------------------
    def _can_stand(self, x, y):
        left, bottom, right, top = self.WALK_AREA
        return left <= x <= right and bottom <= y <= top

    def _at_exit(self, x, y):
        left, bottom, right, top = self.EXIT_ZONE
        return left <= x <= right and bottom <= y <= top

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
        # itself, just centre the camera on the room along that axis.
        if min_x <= max_x:
            cam_x = min(max(target_x, min_x), max_x)
        else:
            cam_x = (left + right) / 2
        if min_y <= max_y:
            cam_y = min(max(target_y, min_y), max_y)
        else:
            cam_y = (bottom + top) / 2

        self.barn_camera.position = (cam_x, cam_y)

    # -- leaving -----------------------------------------------------------
    def _leave(self):
        get_click_sound().play()
        from scenes.farm_island import FarmIslandScene
        self.window.show_view(FarmIslandScene(self.state,
                                              spawn_at=self.return_to))

    # -- input ----------------------------------------------------------------
    def on_key_press(self, key, modifiers):
        if self.pause.on_key_press(key, modifiers):
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == ROD:
            self.character.carry_rod(not self.character.rod_out)

    def on_key_release(self, key, modifiers):
        self.controls.on_key_release(key)

    def on_mouse_motion(self, x, y, dx, dy):
        self.pause.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        self.pause.on_mouse_press(x, y, button, modifiers)

    # -- the frame ------------------------------------------------------------
    def on_update(self, dt):
        self.music.keep_going(dt)
        if self.pause.active:
            return
        self.controls.update(dt)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self._can_stand)
        self.character.update_animation(dt)
        # React to this frame's movement, the same order FarmIslandScene
        # already updates its own dependents in after moving the character.
        self._update_barn_camera()

        near = self._at_exit(*self.character.feet)
        if self.prompt.update(dt, near, self.controls.interact_seconds):
            self._leave()

    def on_draw(self):
        self.clear()
        # World content - the background and the player - goes through the
        # room's own zoomed, player-following camera.
        with self.barn_camera.activate():
            if self.background:
                self.background.draw()
            self.character.draw_shadow()
            self.characters.draw()

        # UI goes through the shared, always-zoom-1, always-centred canvas
        # camera instead, so it stays a fixed, legible size and position on
        # screen regardless of how the room's own camera is zoomed or panned.
        with self.window.canvas_camera.activate():
            self.prompt.draw(SCREEN_WIDTH / 2, self.EXIT_ZONE[3] + 30)
            draw_readable_text("Barn", SCREEN_WIDTH / 2, SCREEN_HEIGHT - 70,
                               (255, 250, 230), font_size=26,
                               anchor_x="center")
            draw_footer(self.FOOTER)
            self.pause.draw()
