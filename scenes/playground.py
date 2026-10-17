"""
scenes/playground.py - the movement sandbox.

A deliberately plain space whose only job is to prove the character walks
and can talk to something: WASD in eight directions, SPACE to hop, Q to
take the rod out or put it away, E held to strike up a conversation with
the stall, ESCAPE for the shared pause overlay. No island, no collision
masks cut out of a painting, no fish - those belong to the scenes that come
later.

Three details that are not decoration:

  - The floor is a faint grid rather than one flat colour. On a single
    colour fill a walking sprite reads as stationary, because nothing in
    the frame moves past it; the grid gives the eye something to measure
    the walk against.
  - WALK_AREA plus _can_stand() stand in for the island's is_land() mask.
    They plug into the very same `can_stand=` parameter
    DirectionalCharacter.walk() already takes, so the movement code here is
    the movement code the island will use - only the shape of the walkable
    area changes. The stall's footprint is subtracted from it, which is the
    same mechanism the island's obstacles will use.
  - The stall is a full dry run of the conversation machinery the story
    scenes are built out of: a thing on the ground with a footprint, a
    held-key prompt over it, and a typewriter dialogue with animalese
    voices behind the letters. Everything it uses - core/npc.py,
    ui/dialogue_box.py (HoldPrompt), core/voice.py, the typewriter in ui/dialogue_box.py -
    is general, and nothing about it is specific to this room.
"""

import arcade

from core.art import build_texture
from core.constants import SCREEN_WIDTH, SCREEN_HEIGHT, FISHERMEN
from core.controls import PlayerControls, JUMP, ROD
from core.npc import NPC
from core.player import get_character_art, DirectionalCharacter
from core.state import GameState
from core.voice import get_voice
from ui.dialogue_box import DialogueBox, HoldPrompt
from ui.menu import PauseOverlay, draw_readable_text, draw_footer


# ---------------------------------------------------------------------------
# Sandbox Test Prop: Market Stall Pixel Grid
# ---------------------------------------------------------------------------
STALL_GRID = [
    "...DDDDDDDDDDDDDDDDDD...",   # the ridge of the awning
    "..RRCCRRCCRRCCRRCCRRCC..",
    ".RRCCRRCCRRCCRRCCRRCCRR.",
    "RRCCRRCCRRCCRRCCRRCCRRCC",
    "DDDDDDDDDDDDDDDDDDDDDDDD",   # its scalloped lip, flattened
    ".PP..................PP.",
    ".PP.....SSSSSSSS.....PP.",   # a board hung between the posts
    ".PP.....SIIIIIIS.....PP.",
    ".PP.....SSSSSSSS.....PP.",
    ".PP...FFFF....OO.....PP.",   # the day's catch, and a lantern
    "WWWWWWWWWWWWWWWWWWWWWWWW",   # the counter itself
    "DDDDDDDDDDDDDDDDDDDDDDDD",
    ".WWWWWWWWWWWWWWWWWWWWWW.",
    ".WWDWWDWWDWWDWWDWWDWWDW.",   # vertical planks down the front
    ".WWDWWDWWDWWDWWDWWDWWDW.",
    ".DDDDDDDDDDDDDDDDDDDDDD.",   # mid rail
    ".WWDWWDWWDWWDWWDWWDWWDW.",
    ".WWDWWDWWDWWDWWDWWDWWDW.",
    ".WWDWWDWWDWWDWWDWWDWWDW.",
    ".DDDDDDDDDDDDDDDDDDDDDD.",   # bottom rail
    ".KK..................KK.",   # legs
    ".KK..................KK.",
]

STALL_PALETTE = {
    "D": (85, 55, 33, 255),
    "W": (128, 86, 52, 255),
    "P": (152, 106, 66, 255),
    "K": (52, 36, 26, 255),
    "R": (183, 72, 62, 255),
    "C": (240, 228, 202, 255),
    "S": (250, 246, 232, 255),
    "I": (76, 60, 48, 255),
    "F": (178, 197, 208, 255),
    "O": (250, 206, 120, 255),
}

STALL_SCALE = 5
_STALL_TEXTURE = None


def stall_texture():
    """Build the sandbox market stall texture once."""
    global _STALL_TEXTURE
    if _STALL_TEXTURE is None:
        _STALL_TEXTURE = build_texture("npc_market_stall", STALL_GRID,
                                       STALL_PALETTE, scale=STALL_SCALE)
    return _STALL_TEXTURE


class PlaygroundScene(arcade.View):
    """Walk the chosen character around an empty room, and talk to the
    stall standing in it."""

    FOOTER = ("WASD to walk - SPACE to hop - Q for the rod - "
              "E to interact - ESCAPE to pause - F11 for Fullscreen")

    # The empty room: a dark floor, a faint grid over it, and a line round
    # the edge of where the boots may go.
    FLOOR = (22, 28, 36)
    GRID = (44, 56, 70)
    GRID_STEP = 120          # canvas pixels between grid lines
    EDGE = (86, 104, 124)

    # Where the character may stand, inset from the canvas edges. The top
    # margin is the deepest so the HUD line has the frame to itself, and
    # the bottom clears the footer strip.
    MARGIN_X = 220
    MARGIN_TOP = 200
    MARGIN_BOTTOM = 130
    WALK_AREA = (MARGIN_X, MARGIN_BOTTOM,
                 SCREEN_WIDTH - MARGIN_X, SCREEN_HEIGHT - MARGIN_TOP)

    # Where the stall stands, as the ground under it. Off to one side and
    # well inside the room, so the player starts a good walk away from it -
    # which is the only way to see the prompt appear rather than find it
    # already there.
    STALL_AT = (1320, 660)

    # The stall has no voice of its own in project_structure.md ss4.5, so it
    # borrows the postman's friendly medium pitch - which is about right for
    # a chalkboard being read aloud.
    STALL_VOICE = "postman"

    # Advancing a conversation. E because it is the key that opened it, and
    # ENTER because it is the key every message box in this project has
    # always taken. ESCAPE gets out of the whole conversation - while one is
    # open it does not reach the pause overlay, see on_key_press().
    ADVANCE_KEYS = (arcade.key.E, arcade.key.ENTER, arcade.key.RETURN)
    LEAVE_KEYS = (arcade.key.ESCAPE,)

    def __init__(self, state: GameState = None):
        super().__init__()
        self.state = state or GameState()
        self.controls = PlayerControls()

        art = get_character_art(self.state.character)
        left, bottom, right, top = self.WALK_AREA
        self.character = DirectionalCharacter(art, (left + right) / 2,
                                              (bottom + top) / 2)
        # Drawn through a SpriteList: a bare Sprite has no draw() of its own
        # in Arcade 3, so a character outside a list simply never appears.
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)
        # Stand him in the middle of the room by his boots rather than by
        # his middle, then settle the sprite onto that spot so the first
        # frame is drawn where he actually is.
        self.character.place_feet((left + right) / 2, (bottom + top) / 2)
        self.character.update_animation(0.0)

        # Who the player is, in the two ways a conversation needs to know:
        # the name on the plate, and the pitch it is spoken in. Shōtei is
        # the female fisherman, so she gets her own bright voice from
        # project_structure.md ss4.5; the male one gets the neutral pitch.
        self.speaker_name = FISHERMEN[self.state.character][0]
        self.speaker_voice = ("shotei" if self.state.character == "female"
                              else "player_male")
        # Built now rather than when the player first walks up to the stall.
        # Synthesising 26 letters is quick, but it is not free, and the frame
        # that pays for it should be one of the frames spent loading the
        # scene rather than the frame a conversation opens on.
        get_voice(self.speaker_voice)
        get_voice(self.STALL_VOICE)

        # The stall is wider than a person, so pass its specific footprint
        self.npc = NPC(*self.STALL_AT, name="Fish Stall",
                       voice=self.STALL_VOICE, lines=(), texture=stall_texture(),
                       foot_width=108, foot_behind=12, foot_ahead=22)
        self.prompt = HoldPrompt()

        # The conversation in progress: the lines still to say, how far
        # through them we are, and the box saying the current one. All three
        # are None/empty exactly when nobody is talking, which is what
        # `self.dialogue is not None` is asked everywhere below.
        self.lines = []
        self.line_index = 0
        self.dialogue = None

        self.pause = PauseOverlay(self)

    def on_show_view(self):
        arcade.set_background_color(self.FLOOR)

    # -- where the boots may go ----------------------------------------------
    def _can_stand(self, x, y):
        """The stand-in for the island's is_land() mask: inside the room, and
        not inside the stall. Same signature, so
        DirectionalCharacter.walk() cannot tell the difference - and the
        stall is subtracted here rather than handled as a special case in
        the movement code, because that is how the island's obstacles will
        be subtracted too."""
        left, bottom, right, top = self.WALK_AREA
        if not (left <= x <= right and bottom <= y <= top):
            return False
        return not self.npc.blocks(x, y)

    # -- the conversation -----------------------------------------------------
    def _conversation(self):
        """The exchange at the stall, as (speaker, voice, text) triples.

        Built fresh each time rather than held as a constant because it
        depends on who the player picked, and because a conversation that
        will one day depend on what they are carrying should already be
        built at the moment it is needed."""
        me, my_voice = self.speaker_name, self.speaker_voice
        stall, its_voice = self.npc.name, self.npc.voice
        return [
            (me, my_voice,
             "An empty stall, awning still up, lantern still lit. "
             "Somebody meant to come back."),
            (stall, its_voice,
             "Chalked across the board: TWO MACKEREL LEFT. HELP YOURSELF. "
             "BACK BY SUPPER."),
            (me, my_voice,
             "Mackerel would do. There is rice at home and vinegar in the "
             "cupboard - that is most of a meal already."),
            (stall, its_voice,
             "Underneath, in a smaller hand: THE GOOD ONES ARE FURTHER OUT. "
             "ASK THE CAPTAIN."),
            (me, my_voice,
             "Further out, then. I will leave a note of my own, and something "
             "for the mackerel."),
        ]

    def _box_for(self, index):
        """One line of the conversation as a box. A box per line rather than
        one box retargeted, because a box is a handful of numbers and a
        string - and a fresh one cannot carry a stale reveal position or a
        half-spoken letter count into the next line."""
        speaker, voice, text = self.lines[index]
        return DialogueBox(text, (), self._dismissed, speaker=speaker,
                           voice=get_voice(voice))

    def _begin_conversation(self):
        """Open the stall's conversation and hand it the keyboard.

        controls.clear() matters more than it looks: the hold that got here
        is still physically down, and so is whatever direction the player
        walked up in. Left as they were, the character would keep walking
        behind the box and the hold would complete again the instant the
        conversation closed."""
        self.lines = self._conversation()
        self.line_index = 0
        self.controls.clear()
        self.dialogue = self._box_for(0)

    def _dismissed(self, _label):
        """What a DialogueBox calls when it is answered or backed out of.
        These boxes have no choices, so the only thing that reaches here is
        a right-click, and the only sensible answer to that is to stop
        talking."""
        self._end_conversation()

    def _end_conversation(self):
        self.dialogue = None
        self.lines = []
        self.line_index = 0
        # The prompt is latched from the hold that opened this, and the
        # controls are already cleared - so nothing re-triggers until the
        # player lets E go and asks again.
        self.controls.clear()
        self.prompt.reset()

    def _advance(self):
        """Take the next step through the conversation.

        A press while the line is still arriving shows the rest of it rather
        than moving on, which is the convention every game with a typewriter
        uses: the player who reads faster than the machine types is not
        punished for it, and the player who presses twice has said clearly
        that they are done with this line."""
        if not self.dialogue.finished:
            self.dialogue.skip()
            return
        self.line_index += 1
        if self.line_index >= len(self.lines):
            self._end_conversation()
        else:
            self.dialogue = self._box_for(self.line_index)

    @property
    def talking(self):
        return self.dialogue is not None

    # -- input ----------------------------------------------------------------
    #
    # Input precedence, highest first, and the same order in every handler:
    #
    #   1. An open dialogue. It is modal: while somebody is talking, no
    #      other part of the scene sees a key or a click at all. That
    #      includes the pause overlay, so ESCAPE gets out of the
    #      conversation rather than pausing on top of it - one ESCAPE, one
    #      thing closed, which is what the player expects.
    #   2. The pause overlay. Frozen gameplay underneath it, so ESCAPE
    #      pauses instead of falling through to the movement keys.
    #   3. Movement.
    #
    # The order is the same for on_update() as for the key and mouse
    # handlers, which is what keeps the two in step: a frame where the
    # dialogue owns the keyboard is also a frame where nothing walks.
    def on_key_press(self, key, modifiers):
        if self.talking:
            if key in self.LEAVE_KEYS:
                self._end_conversation()
            elif key in self.ADVANCE_KEYS:
                self._advance()
            return
        if self.pause.on_key_press(key, modifiers):
            return
        # INTERACT comes back for the E press as well, and is deliberately
        # ignored: out here E is a hold, and the hold is measured in
        # on_update() by the prompt. The press only starts the clock.
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == ROD:
            self.character.carry_rod(not self.character.rod_out)

    def on_key_release(self, key, modifiers):
        # Always, talking or not. A release that never arrives is a key the
        # controls believe is still down.
        self.controls.on_key_release(key)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.talking:
            self.dialogue.on_mouse_motion(x, y)
            return
        if self.pause.on_mouse_motion(x, y, dx, dy):
            return

    def on_mouse_press(self, x, y, button, modifiers):
        if self.talking:
            if button == arcade.MOUSE_BUTTON_LEFT:
                self._advance()
            else:
                self.dialogue.on_mouse_press(x, y, button)
            return
        if self.pause.on_mouse_press(x, y, button, modifiers):
            return

    # -- the frame ------------------------------------------------------------
    def on_update(self, dt):
        if self.talking:
            # Movement frozen: walked nowhere, so he stands and breathes
            # while the line arrives. walk(0, 0) rather than simply not
            # calling it, because that is what puts him back in his standing
            # stance - skip it and he keeps striding on the spot.
            self.dialogue.update(dt)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return
        if self.pause.active:
            return

        self.controls.update(dt)
        self.npc.update(dt)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self._can_stand)
        self.character.update_animation(dt)

        near = self.npc.in_range(*self.character.feet)
        if self.prompt.update(dt, near, self.controls.interact_seconds):
            self._begin_conversation()

    def _draw_room(self):
        """Floor, grid, and the outline of where the boots may go."""
        left, bottom, right, top = self.WALK_AREA
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                          self.FLOOR)
        for x in range(0, SCREEN_WIDTH + 1, self.GRID_STEP):
            arcade.draw_line(x, 0, x, SCREEN_HEIGHT, self.GRID, 1)
        for y in range(0, SCREEN_HEIGHT + 1, self.GRID_STEP):
            arcade.draw_line(0, y, SCREEN_WIDTH, y, self.GRID, 1)
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, self.EDGE, 2)

    def on_draw(self):
        self.clear()
        # Everything inside the canvas camera, so the room is measured in
        # the same 1920x1080 coordinates the mouse arrives in.
        with self.window.canvas_camera.activate():
            self._draw_room()
            # Both shadows before both bodies, so a shadow never lands on
            # top of the thing next to it. The stall goes down before the
            # player, which reads correctly everywhere the player can
            # actually stand: the footprint keeps him out of the counter,
            # and walking round the back of it is close enough to level
            # that there is nothing to sort.
            self.npc.draw_shadow()
            self.npc.draw()
            self.character.draw_shadow()
            self.characters.draw()

            rod = "out" if self.character.rod_out else "away"
            draw_readable_text(f"Sandbox - facing {self.character.facing} - "
                               f"rod {rod}",
                               SCREEN_WIDTH / 2, SCREEN_HEIGHT - 110,
                               (235, 228, 214), font_size=22, anchor_x="center")
            draw_footer(self.FOOTER)
            # Over the room but under the dialogue: the prompt is how the
            # conversation is asked for, so it has no business still being
            # on screen once one is under way. Out of a conversation it draws
            # nothing while the player is out of range, which is most of the
            # time, so it can be called unconditionally.
            if self.talking:
                self.dialogue.draw()
            else:
                self.prompt.draw(*self.npc.label_point)
            # Last, so the overlay sits over everything rather than under it.
            self.pause.draw()
