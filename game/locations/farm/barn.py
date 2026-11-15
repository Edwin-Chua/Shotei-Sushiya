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
"""

import os

import arcade

from game.gameplay import GameplayScene

from game.shared.art import make_sprite
from game.shared.audio import get_click_sound, get_farm_music
from game.app.constants import BACKGROUNDS_DIR, SCREEN_HEIGHT, SCREEN_WIDTH
from game.shared.player.controls import JUMP, ROD
from game.shared.player.character import DirectionalCharacter
from game.shared.player.art import get_character_art
from game.app.session import GameState
from game.shared.interaction import HoldPrompt
from game.shared.journal.hotkeys import Journal
from game.shared.text import draw_location_title
from game.shared.widgets.hints import draw_key_hints

BARN_INTERIOR_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR),
                                        "inside_barn.png")


class BarnInteriorScene(GameplayScene):
    """One room: the inside of the barn."""

    FOOTER = ("WASD walk - Hold SHIFT to run - Hold E at the doors to leave - M map - "
              "TAB/I checklist - ESCAPE pause")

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

        art = get_character_art(self.state.character)
        self.character = DirectionalCharacter(art, *self.ENTRY_AT)
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)
        self.character.place_feet(*self.ENTRY_AT)
        self.character.face("south")
        self.character.update_animation(0.0)

        self.prompt = HoldPrompt(label="Hold E to leave")
        self.music = get_farm_music()
        # M opens the travel map (sail to another island), Tab/I the checklist.
        self.journal = Journal(self, travel=True)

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
        from game.locations.farm.scene import FarmIslandScene
        self.window.show_view(FarmIslandScene(self.state,
                                              spawn_at=self.return_to))

    # -- input ----------------------------------------------------------------
    def on_key_press(self, key, modifiers):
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
        if self.journal.on_mouse_motion(x, y):
            return
        self.pause.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.journal.on_mouse_press(x, y, button):
            return
        self.pause.on_mouse_press(x, y, button, modifiers)

    # -- the frame ------------------------------------------------------------
    def on_update(self, dt):
        self.music.keep_going(dt)
        if self.journal.active:
            self.journal.update(dt)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return
        if self.pause.active:
            return
        self.controls.update(dt)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self._can_stand,
                            running=self.controls.running)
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

            if not self.journal.active:
                self.prompt.draw(SCREEN_WIDTH / 2, self.EXIT_ZONE[3] + 30)
            draw_location_title("Barn")
            draw_key_hints(self.FOOTER)
            self.journal.draw()
            self.pause.draw()
