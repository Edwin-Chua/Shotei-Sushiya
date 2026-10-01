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

        near = self._at_exit(*self.character.feet)
        if self.prompt.update(dt, near, self.controls.interact_seconds):
            self._leave()

    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            if self.background:
                self.background.draw()
            self.character.draw_shadow()
            self.characters.draw()

            self.prompt.draw(SCREEN_WIDTH / 2, self.EXIT_ZONE[3] + 30)
            draw_readable_text("Barn", SCREEN_WIDTH / 2, SCREEN_HEIGHT - 70,
                               (255, 250, 230), font_size=26,
                               anchor_x="center")
            draw_footer(self.FOOTER)
            self.pause.draw()
