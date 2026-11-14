"""
[Member 2] Scene 2 - Momoshima Fishing Island.

Reached by sailing from the restaurant's travel map (Scene 1), which hands
over the shared GameState, or directly with python -m dev.run_fishing.

Played on the island map, with the shoreline in the picture doing the work
that hard-coded water and bank lines would: the beach and the pier are where
the player can walk, the open sea is where the fish are and where a cast is
allowed to land. Both answers come from the shared Backdrop, configured in
game/locations/fishing/backdrop.py.

What is here (ported from the fishing prototype, run.py):
  - the shared player, controls and pause overlay from game/shared/
  - the shoal (game/locations/fishing/fish.py): nine species cut from the fish
    sheet, swimming the open sea, any of them occasionally mythical - a
    rainbow sheen sliding along it that can be spotted from the beach.
  - two ways to fish:
      * blind: click the sea while standing near the shore, choose "Fishing
        Rod", and wait for a bite - whatever takes the line is a surprise.
      * by sight: take the rod out with Q and click a fish in the water.
  - the "!" over the player's head, then the iris closing on them
    (game/locations/fishing/transitions.py), into the encounter
    (game/locations/fishing/catching.py): Catch or Run.
  - landing a fish adds it to the shared inventory - state.inventory
    .sushi_fish, or .mythical_fish for a rainbow one - and landing a
    mythical one puts another in the sea.
  - sea swells (game/locations/fishing/waves.py) over the backdrop's own
    animated surf, and splashes from the shared ParticleField.
  - the day's catch: once TARGET_CATCH fish are landed, ENTER starts a new
    day (state.day) on a freshly stocked island.
  - Captain Hook out on the jetty (game/locations/fishing/captain.py),
    following the proposal's storyboard: hold E by him for his request for a
    Mythical Fish, one of which shimmers in a thought bubble over his head;
    landing one after that says he has been waiting; and handing it over
    trades it for the boat ticket (state.inventory.boat_ticket,
    state.captain_unlocked) under a "Boat Ticket Collected!" banner.

What is deliberately NOT here yet (planned in docs/project_structure.md):
  - the boat onward to the farming island.
  - the netting minigame.

Input order: the encounter hand-off (nothing is taken while the "!" and the
iris run) and the collection banner, then the open question or line, then the
pause overlay, then gameplay. ESCAPE backs out of a question before it opens
the pause overlay.
"""

import math
import random

import arcade

from game.gameplay import GameplayScene
from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.session import GameState
from game.shared.art import make_sprite
from game.shared.audio import (
    encounter_music,
    get_click_sound,
    get_fishing_music,
    get_island_music,
)
from game.shared.dialogue.box import DialogueBox
from game.shared.dialogue.voice import get_voice
from game.shared.interaction import HoldPrompt
from game.shared.particles import ParticleField
from game.shared.player.art import get_character_art
from game.shared.player.character import DirectionalCharacter
from game.shared.player.controls import JUMP, ROD
from game.shared.widgets.collection import CollectionPopup
from game.shared.widgets.menu import (
    draw_dithered_ground,
    draw_footer,
    draw_gradient_sky,
    draw_readable_text,
)
from game.shared.world.npc import NPC
from game.locations.fishing.backdrop import get_island_backdrop
from game.locations.fishing.captain import (
    DEAL,
    JETTY_SPOT,
    REMINDER,
    REQUEST,
    RETURNING,
    SPEAKER,
    TALK_RADIUS,
    TICKET,
    TRADED,
    VOICE,
    draw_thought,
    get_captain_texture,
    ticket_texture,
)
from game.locations.fishing.catching import CatchingScene
from game.locations.fishing.fish import (
    MYTHICAL_CHANCE,
    FishArt,
    get_fish_art,
    held_fish_shine,
)
from game.locations.fishing.shapes import draw_cloud, draw_scene_title, draw_sun
from game.locations.fishing.transitions import Fade, Iris
from game.locations.fishing.waves import WaveCrests


class FishIslandScene(GameplayScene):
    """Momoshima: the beach, the pier, and whatever is in the water."""

    FOOTER = ("WASD walk - SPACE hop - Q rod - Hold E talk - click the sea from the "
              "shore to fish - with the rod out, click a fish to hook it - ESCAPE pause")

    TARGET_CATCH = 1
    SHOAL_SIZE = 8               # enough water for most of the nine species
    CATCH_POSE_SECONDS = 1.5     # how long the catch is held up for
    # How close a click has to be to hook a fish. The prototype's 30 window
    # pixels, in canvas pixels: the 1280x720 window shows the canvas at 2/3.
    CATCH_RADIUS = 45

    # Fishing blind, off the shore, for whatever happens to be down there.
    # Distances measured against the painting are the prototype's times 1.74,
    # the painting's own zoom from the 960x620 window to this canvas.
    SHORE_REACH = 190            # how near the water to stand to fish
    BITE_DELAY = (1.6, 3.6)      # seconds of watching the float before a bite
    FISH_SPEED = (52.0, 130.0)   # canvas pixels a second
    WATER_TEXT = "The water is a nice, clear blue."
    ROD_ANSWER = "Fishing Rod"
    NO_ANSWER = "Cancel"
    NOTICE_SECONDS = 2.6         # how long a nudge stays up for

    # Something is on the line. A mark over the player's head, a beat to read
    # it in, and then the screen shuts around them - closing on the person
    # rather than dimming the whole picture, so the next scene arrives
    # already knowing who it is about.
    MARK_SECONDS = 0.65
    IRIS_SECONDS = 0.6
    # Coming back the other way is a plain fade: nothing needs pointing at.
    FADE_SECONDS = 0.45

    # Fallback layout, used only if the island painting is missing and the
    # scene falls back to the shared painted sky and dithered ground.
    PAINTED_WATER_TOP = 300
    PAINTED_BANK_TOP = 372
    PAINTED_START = (150, 340)
    PAINTED_CAPTAIN_SPOT = (1700, 330)   # no jetty: the far end of the bank

    # Space is the hop, so turning in for the night is on ENTER - the key
    # that answers a message box, never wanted at the same moment as a jump.
    NEXT_DAY_KEY = arcade.key.ENTER

    def __init__(self, state: GameState = None):
        super().__init__(state)
        self.particles = ParticleField()
        self.island = get_island_backdrop()
        self.music = get_fishing_music()

        # The player starts empty-handed - the rod is something asked for,
        # at the water or with the rod key - facing west, out along the pier.
        self.character = DirectionalCharacter(get_character_art(self.state.character),
                                              0, 0, facing="west")
        self.character.place_feet(*(self.island.START if self.island
                                    else self.PAINTED_START))
        self.character.update_animation(0.0)
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)

        self.shoal = get_fish_art()
        self.fish_list = arcade.SpriteList()
        for _ in range(self.SHOAL_SIZE):
            self._spawn_fish()

        # Captain Hook, out on the jetty in front of the boat shed, thinking
        # about the fish he wants (game/locations/fishing/captain.py).
        self.captain = NPC(*(JETTY_SPOT if self.island else self.PAINTED_CAPTAIN_SPOT),
                           name=SPEAKER, voice=VOICE, lines=(),
                           texture=get_captain_texture(), interact_radius=TALK_RADIUS,
                           foot_width=30, foot_behind=8, foot_ahead=10)
        self.captain_prompt = HoldPrompt(label="Hold E to talk")
        self.thought_fish = next((art for art in self.shoal if art.name == "tuna"),
                                 self.shoal[0])
        self.showing_catch = False   # holding the fish up to him: no bubble then
        self.held_mythical = False   # the fish held up in the catch pose shines
        self._held_shine = None      # ...in these frames, made the first time
        self.popup = CollectionPopup()

        # Waves. The crests only need somewhere wet to surface, so they run
        # over the painted backdrop too; the foam rolling up the shore is the
        # island's own, since only it knows where the shore is.
        self.waves = WaveCrests(self._random_sea_point)

        self.hook_x, self.hook_y = self._sea_near(*self.character.feet)
        self.dialogue = None      # the question on screen, if there is one
        self.bite_in = 0.0        # seconds left of watching the float, 0 = not
        self.notice = ""          # a nudge, shown for a couple of seconds
        self.notice_timer = 0.0
        self.caught_today = 0     # landed since this day began

        self.met = None           # the fish being taken off to meet, if any
        self.met_mythical = False # and whether that one is wearing a rainbow
        self.mark_for = 0.0       # seconds left of the "!" over the head
        self.fade = Fade(self.FADE_SECONDS)     # arriving, out of black
        self.iris = Iris(self.IRIS_SECONDS)     # leaving, shut around them
        self.arriving = True      # the next on_show_view is an arrival

    # -- the island, with painted-backdrop answers if there is no island ----
    def _is_sea(self, x, y):
        if self.island:
            return self.island.is_sea(x, y)
        return 0 < x < SCREEN_WIDTH and 40 < y < self.PAINTED_WATER_TOP

    def _can_stand(self, x, y):
        if self.captain.blocks(x, y):
            return False
        if self.island:
            return self.island.is_land(x, y)
        return (60 < x < SCREEN_WIDTH - 60
                and self.PAINTED_WATER_TOP - 8 < y < self.PAINTED_BANK_TOP)

    def _sea_near(self, x, y):
        if self.island:
            return self.island.nearest_sea(x, y)
        return x, self.PAINTED_WATER_TOP - 60

    def _random_sea_point(self):
        if self.island:
            return self.island.random_sea_point()
        return (random.uniform(20, SCREEN_WIDTH - 20),
                random.uniform(60, self.PAINTED_WATER_TOP - 20))

    def _at_the_shore(self):
        """Whether the player stands near enough to the water to fish from
        where they are - anywhere along the beach or out on the pier.

        Measured in rings out from the boots, stopping at the reach, rather
        than off _sea_near: that one searches half the map for an answer,
        which is worth it for a hook that has to land somewhere but not for
        a question asked on every click."""
        x, y = self.character.feet
        for radius in range(10, self.SHORE_REACH + 1, 10):
            for step in range(16):
                angle = math.tau * step / 16
                if self._is_sea(x + math.cos(angle) * radius,
                                y + math.sin(angle) * radius):
                    return True
        return False

    @staticmethod
    def _fish_heading():
        """Mostly along the coast rather than straight up or down it. The
        fish are drawn side-on, so turning one round is a matter of mirroring
        it, which only covers swimming left and right - a fish heading due
        north has to be near enough side-on to still read."""
        return random.choice((0.0, math.pi)) + random.uniform(-0.9, 0.9)

    def _spawn_fish(self, mythical=None):
        """One fish into the water, mythical every so often.

        Whether it shines is settled here, when it is put in the sea, rather
        than when it is hooked: a rainbow in the water is something the
        player can spot from the beach and go after, and that is worth far
        more than a surprise sprung on them after the decision.

        `mythical` left alone rolls for it; set, it says so outright, which
        is how landing one puts another in the water."""
        art = random.choice(self.shoal)
        heading = self._fish_heading()
        if mythical is None:
            mythical = random.random() < MYTHICAL_CHANCE
        fish = make_sprite(art.facing(heading, 0 if mythical else None),
                           *self._random_sea_point())
        fish.art = art
        fish.mythical = mythical
        fish.heading = heading
        fish.speed = random.uniform(*self.FISH_SPEED)
        self.fish_list.append(fish)

    # -- the arcade view ------------------------------------------------------
    def on_show_view(self):
        """Shown on arrival, at the start of each day, on the way back from
        meeting a fish - and on the way back from the pause overlay's
        Settings and Guide screens.

        Arrivals come out of black, with the iris reopened: the same scene
        object comes back from an encounter wearing whatever it was left in,
        and it was left shut. A return from Settings or Guide is not an
        arrival, and the island is simply there again.

        The menus' track is stopped every time: the restaurant hands it over
        still running, and Settings and Guide leave it running behind them.
        This island has a track of its own."""
        arcade.set_background_color(arcade.color.SKY_BLUE)
        get_island_music().stop()
        self.music.start()
        get_click_sound().load()   # read now, so the first answer is prompt
        if self.arriving:
            self.arriving = False
            self.iris.open()
            self.fade.from_black()

    def on_hide_view(self):
        """The track belongs to the island, so it stops on the way out
        rather than following the player into an encounter, which has its
        own. Held keys are dropped too: their releases will arrive at
        whatever view is showing by then, not here."""
        self.music.stop()
        self.controls.clear()

    def _aim(self, x, y):
        """Drop the hook at (x, y) as long as that is open water - a cast
        onto the beach or over the roof is simply not taken, so the hook
        stays wherever it last legally landed.

        A cast that is out waiting on a bite is left where it was put: the
        float should sit still on the water, not chase the pointer about."""
        if self.bite_in <= 0 and self._is_sea(x, y):
            self.hook_x, self.hook_y = x, y

    # -- talking to the player ------------------------------------------------
    def _ask(self, text, options, reply):
        """Put a question up and wait on it. The box comes down before the
        answer is acted on, so a reply is free to ask the next question.

        Anything held down is dropped at the same time: keys pressed at a
        message box are the box's, and a W still held from before would
        otherwise march the player off the moment it closed."""
        self.controls.clear()

        def answered(choice):
            self.dialogue = None
            reply(choice)

        self.dialogue = DialogueBox(text, options, answered)

    def _say(self, text):
        """A nudge near the bottom of the screen rather than a box in the
        face. For the things a player does that are nearly right - clicking
        water from up in the dunes, or at a fish with nothing in hand -
        where a modal question would be a punishment for a near miss."""
        self.notice = text
        self.notice_timer = self.NOTICE_SECONDS

    # -- fishing blind, for whatever is down there ---------------------------
    def _ask_about_the_water(self, x, y):
        def answered(choice):
            if choice == self.ROD_ANSWER:
                self._cast_at(x, y)
        self._ask(self.WATER_TEXT, (self.ROD_ANSWER, self.NO_ANSWER), answered)

    def _cast_at(self, x, y):
        """Rod out, line in the water, and now the wait - which is the whole
        of the fishing. The wait is what makes the bite worth having.

        The player does not turn to face the cast: which way they stand is
        the walk keys' business and nothing else's."""
        self.character.carry_rod(True)
        self.hook_x, self.hook_y = x, y
        self.bite_in = random.uniform(*self.BITE_DELAY)

    def _splash(self, x, y, count):
        self.particles.burst(x, y, count, 220, 0.6, 7, (255, 255, 255, 255))

    def _reel_in(self):
        """The float goes under. Whatever took it is a fish nobody has seen
        yet, so it is drawn out of the shoal at random - that is the whole
        point of fishing blind.

        The rod goes away with the cast: one cast, one fish, and for another
        the player asks the water again."""
        self.bite_in = 0.0
        self.character.carry_rod(False)
        self._splash(self.hook_x, self.hook_y, 18)
        # Rolled here rather than read off a fish, because this one was
        # never in the water to look at.
        self._meet(random.choice(self.shoal), random.random() < MYTHICAL_CHANCE)

    def _fish_at(self, x, y):
        for fish in self.fish_list:
            if math.hypot(x - fish.center_x, y - fish.center_y) <= self.CATCH_RADIUS:
                return fish
        return None

    def _hook(self, fish):
        """One the player could see and picked out themselves. The rod stays
        in hand - it came out on purpose, and the next one may be wanted too."""
        self._splash(fish.center_x, fish.center_y, 14)
        self.fish_list.remove(fish)
        self._spawn_fish()
        # Whatever it was in the water is what is met - a rainbow swum over
        # to and clicked on had better not turn into a mackerel.
        self._meet(fish.art, fish.mythical)

    # -- going off to meet one -----------------------------------------------
    def _meet(self, art, mythical=False):
        """Something is on the line, hooked blind or picked out of the
        water: mark it over the player's head, hold it there long enough to
        read, then take the screen down and hand the window to the fish.

        Nothing is caught yet. Whether it ends up in the basket is settled
        over there, and only counted on the way back."""
        if self.met:
            return
        self.met = art
        self.met_mythical = mythical
        self.mark_for = self.MARK_SECONDS
        self.dialogue = None
        self.notice_timer = 0.0
        self.controls.clear()

    def _go_meet(self):
        self.window.show_view(CatchingScene(self.state, self.met, self,
                                            self.met_mythical))

    def came_back(self, caught):
        """Back from meeting one, with or without it. Called by the catching
        scene as it hands the window over, so the island picks up exactly
        where it was left rather than being built again from scratch.

        A landed fish goes into the shared inventory, where the kitchen will
        look for it: the rainbow ones as mythical_fish (Captain Hook's price),
        the rest as sushi_fish."""
        was_mythical = self.met_mythical
        species = getattr(self.met, "name", None)   # for the checklist's fish
        self.met = None
        self.met_mythical = False
        back_to_the_captain = False
        if caught:
            self.caught_today += 1
            if was_mythical:
                self.state.inventory.mythical_fish += 1
                self._restock_mythical()
                # Returning to the Captain: this is what he asked for.
                back_to_the_captain = (self.state.captain_met
                                       and not self.state.captain_unlocked)
            else:
                self.state.inventory.add_fish(species)   # sushi_fish +1, by kind too
            self.held_mythical = was_mythical
            if back_to_the_captain:
                self._hold_up_catch()     # for as long as the line is up
            else:
                self.character.hold("catch", self.CATCH_POSE_SECONDS)
        self.arriving = True
        self.window.show_view(self)
        if back_to_the_captain:
            self._talk((RETURNING,), speaker=None, then=self._lower_catch)

    def _restock_mythical(self):
        """Landing a mythical one puts another somewhere in the sea.

        They are what the player is out here for, and a hunt that ends the
        moment it succeeds is a hunt nobody goes on twice. An ordinary fish
        makes way for it, so the water holds the same number it always did
        rather than filling up with rainbows one catch at a time."""
        ordinary = [fish for fish in self.fish_list if not fish.mythical]
        if len(self.fish_list) >= self.SHOAL_SIZE and ordinary:
            self.fish_list.remove(random.choice(ordinary))
        self._spawn_fish(mythical=True)

    # -- Captain Hook ---------------------------------------------------------
    def _talk(self, lines, then=None, speaker=SPEAKER):
        """Put `lines` up one box at a time - in the captain's name and deep
        voice, unless `speaker` is None for a line nobody says - and do
        `then` once the last one has been read. Each box goes the way every
        message box does: ENTER, a click, or ESCAPE."""
        lines = list(lines)
        voice = get_voice(VOICE) if speaker else None
        self.controls.clear()

        def next_line(_choice=None):
            if lines:
                self.dialogue = DialogueBox(lines.pop(0), (), next_line,
                                            speaker=speaker, voice=voice)
            else:
                self.dialogue = None
                if then is not None:
                    then()

        next_line()

    def _talk_to_captain(self):
        """Hold E by him on the jetty. What he says depends on how far the
        trade has got (game/locations/fishing/captain.py has the lines)."""
        self.bite_in = 0.0      # a cast left out goes slack while you talk
        self.character.face("east" if self.character.feet[0] < self.captain.x
                            else "west")
        if self.state.captain_unlocked:
            self._talk((TRADED,))
        elif self.state.inventory.mythical_fish > 0:
            # One already in hand: hear what it is for, if he has not said
            # yet, and then hand it over.
            asked = () if self.state.captain_met else REQUEST
            self.state.captain_met = True
            self._talk(asked, then=self._hand_over)
        elif self.state.captain_met:
            self._talk((REMINDER,))
        else:
            # The Captain's Request.
            self.state.captain_met = True
            self._talk(REQUEST)

    def _hand_over(self):
        """Returning to the Captain: the fish held up to him for as long as
        he takes to say his piece, and then the ticket."""
        self.showing_catch = True
        self.held_mythical = True
        self._hold_up_catch()
        self._talk((DEAL,), then=self._trade)

    def _hold_up_catch(self):
        """The catch pose until _lower_catch(), rather than for a fixed beat:
        the fish stays up for as long as the line about it is on screen. A
        hop still in the air gives way to it."""
        self.character.held = None
        self.character.hold("catch", 3600.0)

    def _lower_catch(self):
        self.character.held_timer = 0.0    # let go of the pose next frame

    def _trade(self):
        """A deal's a deal: the Mythical Fish for the boat ticket."""
        self.showing_catch = False
        self._lower_catch()
        inventory = self.state.inventory
        inventory.mythical_fish -= 1
        inventory.boat_ticket = True
        self.state.captain_unlocked = True
        self.popup.show(ticket_texture(), TICKET)

    @property
    def _captain_thinking(self):
        """His thought bubble stays up until he has his fish - except while
        one is being held up in front of him."""
        return not self.state.captain_unlocked and not self.showing_catch

    # -- drawing --------------------------------------------------------------
    def _draw_mark(self):
        """The "!" over the head - the beat between hooking something and
        being face to face with it. A little box on a tail, the way every
        game of this shape has drawn a character noticing something."""
        x = self.character.center_x
        y = self.character.top + 22
        arcade.draw_triangle_filled(x - 7, y - 12, x + 5, y - 12, x - 2, y - 22,
                                    (250, 250, 245))
        arcade.draw_lrbt_rectangle_filled(x - 11, x + 11, y - 13, y + 13,
                                          (250, 250, 245))
        arcade.draw_lrbt_rectangle_outline(x - 11, x + 11, y - 13, y + 13,
                                           (58, 44, 36), 2)
        draw_readable_text("!", x, y - 9, (210, 60, 50), font_size=18,
                           anchor_x="center")

    def _draw_fishing_line(self):
        start_x, start_y = self.character.rod_tip
        # With a cast out, the float rides the swell and rings spread from
        # it. The wait for a bite is a couple of seconds of nothing
        # happening, and a float sat dead still on the water looks like the
        # game has stopped rather than like fishing.
        waiting = self.bite_in > 0
        hook_y = self.hook_y + (math.sin(self.elapsed * 3.4) * 2.5 if waiting else 0.0)

        # A slight droop reads as a line under its own weight; a straight
        # segment looks like a laser.
        points = []
        for i in range(9):
            t = i / 8
            sag = math.sin(t * math.pi) * 14
            points.append((start_x + (self.hook_x - start_x) * t,
                           start_y + (hook_y - start_y) * t - sag))
        arcade.draw_line_strip(points, (245, 245, 235, 220), 2)
        if waiting:
            spread = (self.elapsed * 0.9) % 1.0
            arcade.draw_circle_outline(self.hook_x, hook_y, 6 + spread * 22,
                                       (236, 246, 250, int(140 * (1 - spread))), 3)
        arcade.draw_circle_filled(self.hook_x, hook_y, 7, (230, 90, 70))
        arcade.draw_circle_filled(self.hook_x, hook_y + 1, 3.5, (250, 250, 245))

    def _draw_people(self):
        """The player and the captain, whichever stands further up the
        screen first, so the one nearer the camera is drawn over the other -
        walk round behind him on the jetty and he hides you, not the reverse."""
        self.captain.draw_shadow()
        self.character.draw_shadow()
        captain_behind = self.captain.y >= self.character.feet[1]
        if captain_behind:
            self.captain.draw()
        # Line before the player: cast back past them, the middle of the
        # line is hidden behind them instead of cutting across the chest.
        # Nothing to draw unless the rod is actually in hand.
        if self.character.holding_rod:
            self._draw_fishing_line()
        self.characters.draw()
        if self.held_mythical and self.character.held == "catch":
            self._draw_held_shine()
        if not captain_behind:
            self.captain.draw()

    def _draw_held_shine(self):
        """A mythical fish held up in the catch pose wears its sheen, the
        same rainbow as in the water - laid over just the fish in the
        drawing, so it gleams in the player's hands."""
        if self._held_shine is None:
            self._held_shine = held_fish_shine(self.character.texture.image)
        frame = self._held_shine[FishArt.shine_frame(self.elapsed)]
        arcade.draw_texture_rect(frame, arcade.XYWH(self.character.center_x,
                                                    self.character.center_y,
                                                    self.character.width,
                                                    self.character.height))

    def _draw_hud(self):
        draw_scene_title(f"Day {self.state.day} - Fishing")
        draw_readable_text(f"Caught: {self.caught_today}/{self.TARGET_CATCH}",
                           24, SCREEN_HEIGHT - 110, (255, 250, 230), font_size=22)
        if self.caught_today >= self.TARGET_CATCH:
            # Clear of the hanging sign above it.
            draw_readable_text("That is the day's catch! Press ENTER for a new day",
                               SCREEN_WIDTH / 2, SCREEN_HEIGHT - 150,
                               arcade.color.YELLOW, font_size=24, anchor_x="center")
        if self.notice_timer > 0 and not self.dialogue:
            # Fading out over its last second, so it leaves rather than
            # blinking off mid-sentence.
            fade = int(255 * min(self.notice_timer, 1.0))
            draw_readable_text(self.notice, SCREEN_WIDTH / 2, 70,
                               (255, 246, 214, fade), font_size=22,
                               anchor_x="center")

    def on_draw(self):
        self.clear()
        # Everything inside the canvas camera, so the island is measured in
        # the same 1920x1080 coordinates the mouse arrives in.
        with self.window.canvas_camera.activate():
            if self.island:
                self.island.draw(self.elapsed)
            else:
                draw_gradient_sky()
                draw_sun()
                draw_cloud(220, 540)
                draw_dithered_ground()
                arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0,
                                                  self.PAINTED_WATER_TOP,
                                                  (60, 120, 170, 180))
            # Crests on the surface, then the shoal underneath it - a fish
            # half hidden behind a swell is pretty, but it is also a fish you
            # cannot see to click on.
            self.waves.draw()
            self.fish_list.draw()
            self._draw_people()
            if self.met:
                self._draw_mark()
            self.particles.draw()
            if self._captain_thinking:
                fish = self.thought_fish.shining("west")[FishArt.shine_frame(self.elapsed)]
                draw_thought(self.captain.x, self.captain.y + self.captain.texture.height,
                             fish, self.elapsed)
            self.captain_prompt.draw(*self.captain.label_point)

            # Signage last: the sea reaches the top of the canvas here, so a
            # fish swimming past would otherwise surface over the sign.
            self._draw_hud()
            draw_footer(self.FOOTER)

            # The question sits over everything, since nothing else on screen
            # is meant to be read while it is up - and the transitions sit
            # over that, because they take the whole picture away. The pause
            # overlay is last of all.
            if self.dialogue:
                self.dialogue.draw()
            self.popup.draw()
            self.fade.draw()
            self.iris.draw()
            self.pause.draw()

    # -- the frame ------------------------------------------------------------
    def _swim(self, dt):
        """Fish wander the open sea and nose away from the shore. The island
        is a ring of water, so a fish that swam in a straight line would beach
        itself within seconds.

        A mythical one is also handed the next frame of its sheen, so the
        rainbow runs along it while it swims - which is the whole of how the
        player spots one from the beach."""
        shine = FishArt.shine_frame(self.elapsed)
        for fish in self.fish_list:
            x = fish.center_x + math.cos(fish.heading) * fish.speed * dt
            y = fish.center_y + math.sin(fish.heading) * fish.speed * dt
            turned = not self._is_sea(x, y)
            if turned:
                fish.heading = self._fish_heading()
            else:
                fish.center_x, fish.center_y = x, y
            if fish.mythical:
                fish.texture = fish.art.facing(fish.heading, shine)
            elif turned:
                fish.texture = fish.art.facing(fish.heading)

    def on_update(self, dt):
        # The music is under the scene, not under the player, so it runs
        # through the pause too; nothing else moves while paused.
        self.music.keep_going(dt)
        if self.pause.active:
            return
        self.elapsed += dt
        self.controls.update(dt)
        self.waves.update(dt)
        self._swim(dt)
        if self.dialogue:
            self.dialogue.update(dt)
        self.notice_timer = max(self.notice_timer - dt, 0.0)

        # The captain breathes, and hold E next to him to talk - but not
        # while anything else has the player's attention: a message box, a
        # fish on the line, or the ticket's banner.
        self.captain.update(dt)
        self.popup.update(dt)
        near = (not self.dialogue and not self.met and not self.popup.active
                and self.captain.in_range(*self.character.feet))
        if self.captain_prompt.update(dt, near, self.controls.interact_seconds):
            self._talk_to_captain()

        # The mark over the head, and then the screen shutting around the
        # player. They stand still through both: something is hooked, and
        # this is the beat before finding out what.
        if self.met and self.mark_for > 0:
            self.mark_for -= dt
            if self.mark_for <= 0:
                # The music changes over with the picture, not after it: the
                # encounter's track starts on the first frame of the iris, so
                # the catching scene opens into it rather than starting it.
                self.music.stop()
                encounter_music(self.met_mythical).restart()
                self.iris.close((self.character.center_x, self.character.center_y),
                                self._go_meet)
        self.fade.update(dt)
        self.iris.update(dt)

        # The sea, the shoal and the player all carry on behind a message
        # box - only the player's hands are taken away. A world that freezes
        # solid every time somebody speaks looks broken.
        held_still = self.dialogue or self.met or self.popup.active
        walk_x, walk_y = (0, 0) if held_still else self.controls.direction
        was_x, was_y = self.character.base_x, self.character.base_y
        if self.character.walk(walk_x, walk_y, dt, self._can_stand):
            if self.bite_in > 0:
                # Walking off mid-cast gives up on it. Dragging a float that
                # something is about to take would land fish nobody waited for.
                self.bite_in = 0.0
                self._say("You walk away from your cast and the line goes slack.")
            # Drag the hook along by however far the player actually moved
            # (not the input vector - the shoreline may have stopped them),
            # so the line trails behind instead of stretching across the map.
            # If that would beach the hook, reel it in to the nearest water.
            self.hook_x += self.character.base_x - was_x
            self.hook_y += self.character.base_y - was_y
            if not self._is_sea(self.hook_x, self.hook_y):
                self.hook_x, self.hook_y = self._sea_near(self.hook_x, self.hook_y)

        if self.bite_in > 0:
            self.bite_in -= dt
            if self.bite_in <= 0:
                self._reel_in()

        self.character.update_animation(dt)
        self.particles.update(dt)

    # -- input ----------------------------------------------------------------
    def on_mouse_motion(self, x, y, dx, dy):
        if self.met:
            return
        if self.dialogue:
            self.dialogue.on_mouse_motion(x, y)
            return
        if self.pause.on_mouse_motion(x, y, dx, dy):
            return
        self._aim(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        # Hands off from the moment something takes the line until the
        # window has been handed over - the encounter is not interruptible,
        # and a click during the iris would be a click on a scene already gone.
        # The same while the ticket's banner is up: it has the floor.
        if self.met or self.popup.active:
            return
        if self.dialogue:
            self.dialogue.on_mouse_press(x, y, button)
            return
        if self.pause.on_mouse_press(x, y, button, modifiers):
            return

        # A fish the player can see and reach, taken off the end of the rod.
        # It has to actually be in hand: that is what the rod key is for.
        fish = self._fish_at(x, y)
        if fish is not None:
            if self.character.rod_out:
                self._aim(x, y)
                self._hook(fish)
            else:
                self._say("Switch out the fishing rod first - Press Q.")
            return

        if self._is_sea(x, y):
            if self._at_the_shore():
                self._ask_about_the_water(x, y)
            else:
                self._say("Too far from the water - walk down to the shore.")
            return
        self._aim(x, y)

    def _toggle_rod(self):
        if self.character.carry_rod(not self.character.rod_out):
            # Out of hand the hook is not tracked, so it may be sat on the
            # sand where it was last walked. Flick it back into the water.
            if not self._is_sea(self.hook_x, self.hook_y):
                self.hook_x, self.hook_y = self._sea_near(*self.character.feet)
            self._say("Rod out - click a fish to hook it.")
        else:
            self.bite_in = 0.0        # putting it away gives up on any cast
            self._say("Rod away.")

    def on_key_press(self, key, modifiers):
        if self.met or self.popup.active:
            return
        if self.dialogue:
            if key in DialogueBox.TAKE_KEYS and not self.dialogue.finished:
                # A press while the line is still arriving reveals it rather
                # than answering, so nothing unread is decided by accident.
                self.dialogue.skip()
            else:
                # ESCAPE here backs out of the question (the box answers
                # None), before it would ever open the pause overlay.
                self.dialogue.on_key_press(key)
            return
        if self.pause.on_key_press(key, modifiers):
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == ROD:
            self._toggle_rod()
        elif key == self.NEXT_DAY_KEY and self.caught_today >= self.TARGET_CATCH:
            # The day's catch is in. Sleep on it and fish again tomorrow: a
            # fresh island, a fresh shoal, and the day counter moved on.
            self.state.day += 1
            self.window.show_view(FishIslandScene(self.state))
