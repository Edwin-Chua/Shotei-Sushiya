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
    sheet and the white tuna drawn on its own, swimming the open sea. Every
    one of the ten kinds is always in the water, and so is at least one
    mythical fish: a rainbow sheen sliding along it that can be spotted from
    the beach. Hook the last of a kind, or the last mythical one, and another
    swims in.
  - two ways to fish, both only from the shore and only as far out as the
    line reaches (CAST_REACH) - further than that is too far, and says so:
      * blind: click the sea while standing near the shore, choose "Fishing
        Rod", and wait for a bite - whatever takes the line is a surprise.
      * by sight: take the rod out with Q and click a fish in the water.
  - the "!" over the player's head, then the iris closing on them
    (game/locations/fishing/transitions.py), into the encounter
    (game/locations/fishing/catching.py): Catch or Run. Catch swings the net
    (game/locations/fishing/net.py), which can miss - up to five swings,
    after which the fish gets away.
  - landing a fish adds it to the shared inventory - Inventory.add_fish(),
    which counts it in .sushi_fish and, for the kitchen's salmon, red tuna
    and white tuna, by kind too; or .mythical_fish for a rainbow one.
  - sea swells (game/locations/fishing/waves.py) over the backdrop's own
    animated surf, and splashes from the shared ParticleField.
  - every boat ties up at the jetty: the player lands at the head of its
    gangplank (ferry.LANDING), and leaves from there in the captain's boat.
  - Captain Hook out on the jetty (game/locations/fishing/captain.py),
    turning to look at whoever comes up, and following the proposal's
    storyboard: hold E by him for his request for a Mythical Fish; landing
    one after that says he has been waiting; and handing it over trades it
    for the boat ticket (state.inventory.boat_ticket,
    state.captain_unlocked) under a "Boat Ticket Collected!" banner.
  - after that, his boat (game/locations/fishing/ferry.py): hold E by him
    and he opens his chart - the travel map, as at the restaurant's dock -
    and once an island is picked and "Set sail" said, the two of them walk
    down the gangplank into his boat, moored below the jetty, and it sails
    the player there.
  - the objective card in the top-left corner
    (game/locations/fishing/objective.py), the same as the restaurant's:
    the captain's trade first, then the kitchen's three fish for the sushi
    (a salmon, a red tuna and a white tuna), then his boat.
  - Shift held with WASD runs (the shared controls and character, as in every
    walking scene), and footsteps sound of wood on the pier and the jetty
    (the backdrop's PLANKS) and of sand on the beach.
  - M and Tab/I open the map and the ingredient checklist, the shared
    journal popups (game/shared/journal/). The map is only to look at - the
    way off the island is the captain's boat. Every fish landed is logged by
    kind in the inventory's fish_caught, which the checklist lists.
  - the island's name across the top, as the farm shows its own, and the
    rod's sound as it comes out.

  - the shared keycap hint bar along the bottom, and developer keys F1-F6
    (mask, a mythical fish nearby, colliders, the collider editor, effects,
    object labels) - see the *_KEY constants on the class.

Input order: the encounter hand-off (nothing is taken while the "!" and the
iris run), the walk aboard the captain's boat (nothing is taken then either)
and the collection banner, then the open question or line, then an
open map or checklist, then the pause overlay, then gameplay. ESCAPE backs out
of a question, and closes the map or checklist, before it opens the pause
overlay.
"""

import math
import random

import arcade

from dev.collider_editor import ColliderEditor
from game.gameplay import GameplayScene
from game.app.constants import FISHING_OBSTACLES_JSON, SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.session import GameState
from game.shared.art import make_sprite
from game.shared.audio import (
    encounter_music,
    get_click_sound,
    get_fishing_music,
    get_hop_sound,
    get_sea_ambience,
    get_footstep_sound,
    get_island_music,
    get_rod_sound,
    get_sand_step_sound,
    get_wood_step_sound,
)
from game.shared.dialogue.box import DialogueBox
from game.shared.dialogue.voice import get_voice
from game.shared.interaction import HoldPrompt
from game.shared.particles import ParticleField
from game.shared.player.art import get_character_art
from game.shared.player.character import DirectionalCharacter
from game.shared.player.controls import JUMP, ROD
from game.shared.widgets.collection import CollectionPopup
from game.shared.widgets.hints import draw_key_hints
from game.shared.text import draw_location_title
from game.shared.widgets.menu import (
    draw_dithered_ground,
    draw_gradient_sky,
    draw_readable_text,
)
from game.shared.world.collision import PROP, ColliderLayer
from game.shared.world.npc import NPC
from game.locations.fishing.backdrop import get_island_backdrop
from game.locations.fishing.captain import (
    DEAL,
    JETTY_SPOT,
    PASSAGE,
    REMINDER,
    REQUEST,
    RETURNING,
    SPEAKER,
    TALK_RADIUS,
    TICKET,
    VOICE,
    get_captain_texture,
    get_captain_textures,
    ticket_texture,
)
from game.locations.fishing.catching import CatchingScene
from game.locations.fishing.ferry import (
    ABOARD,
    GANGPLANK_FOOT,
    GANGPLANK_TOP,
    LANDING,
    Boarding,
    IslandJournal,
)
from game.locations.fishing.fish import (
    MYTHICAL_CHANCE,
    FishArt,
    get_fish_art,
    held_fish_shine,
)
from game.locations.fishing.net import get_net_frames
from game.locations.fishing.objective import ObjectiveCard
from game.locations.fishing.shapes import ISLAND_TITLE, draw_cloud, draw_sun
from game.locations.fishing.storage import BUTTON_GAP, MYTHICAL, FishStorage, crate_icon
from game.locations.fishing.transitions import Fade, Iris
from game.locations.fishing.waves import WaveCrests
from game.locations.fishing.wind import get_wind


class FishIslandScene(GameplayScene):
    """Momoshima: the beach, the pier, and whatever is in the water."""

    # The control hints along the bottom, in the shared keycap bar every other
    # location uses (game/shared/widgets/hints.py). The F keys are listed for
    # whoever reads this, but the bar keeps developer keys out of the
    # player's sight.
    FOOTER = ("WASD walk - Hold SHIFT to run - SPACE hop - Q rod - Hold E to talk - "
              "M map - TAB/I checklist - MOUSE click the sea or a fish - "
              "F1 mask - F2 mythical fish - F3 colliders - F4 edit - F5 effects - "
              "F6 objects - ESCAPE pause")

    # Once the captain has his fish, the objective card sends the player after
    # the three the kitchen slices for the nigiri - one of each, as its
    # PANTRY_MINIMUMS (game/locations/kitchen/progress.py) and the checklist's
    # Momoshima rows want. The inventory field, and what to call the fish.
    SUSHI_FISH = (("salmon", "salmon"), ("red_tuna", "red tuna"),
                  ("white_tuna", "white tuna"))

    # Fish in the water: every one of the ten kinds and a mythical one,
    # always (see _next_fish), and the rest any kind at all. The kitchen
    # slices a salmon, a red tuna and a white tuna, Captain Hook wants a
    # mythical one, and the fish storage records every kind, so none of them
    # may run out.
    SHOAL_SIZE = 24
    # The three the sushi needs turn up more often than the rest: each of
    # these is this many times as likely as any other kind to be the next
    # fish put into the water (see _next_fish and _pick_art).
    WANTED_KINDS = ("salmon", "tuna", "white_tuna")
    WANTED_WEIGHT = 4
    CATCH_POSE_SECONDS = 1.5     # how long the catch is held up for
    # How close a click has to be to hook a fish. The prototype's 30 window
    # pixels, in canvas pixels: the 1280x720 window shows the canvas at 2/3.
    CATCH_RADIUS = 45

    # Fishing blind, off the shore, for whatever happens to be down there.
    # Distances measured against the painting are the prototype's times 1.74,
    # the painting's own zoom from the 960x620 window to this canvas.
    SHORE_REACH = 190            # how near the water to stand to fish
    # And how far the line goes: a cast, or a fish picked out of the water,
    # has to be within this of the player's boots - about three times their
    # height - so the rod fishes the water in front of them and never the
    # far side of the island. Pointed further out, the hook goes as far as
    # the line does that way; clicked further out, it is too far.
    CAST_REACH = 280
    DANGLE = 34                  # how far the float hangs off the rod, out of the water
    BITE_DELAY = (1.6, 3.6)      # seconds of watching the float before a bite
    FISH_SPEED = (52.0, 130.0)   # canvas pixels a second
    WATER_TEXT = "The water is a nice, clear blue."
    ROD_ANSWER = "Fishing Rod"
    NO_ANSWER = "Cancel"
    SHORE_TEXT = "Too far from the water - walk down to the shore."
    REACH_TEXT = "Too far - your line won't reach that far."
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

    # Developer keys, F1 to F6. Where another location already gives a key a
    # job, it does the same job here: F1 mask, F3 colliders and F4 edit as on
    # the farm (and F1/F4 in the restaurant and kitchen), F5 effects as in
    # the kitchen, F6 objects as on the farm. F2 is the island's own.
    MASK_KEY = arcade.key.F1        # walkable ground; everything else tinted red
    MYTHICAL_KEY = arcade.key.F2    # a mythical fish in the water by the player
    FOOTPRINT_KEY = arcade.key.F3   # collision boxes, the captain, the shore reach
    EDITOR_KEY = arcade.key.F4      # the shared collider editor (CTRL+S saves)
    EFFECTS_KEY = arcade.key.F5     # wave crests, splashes and surf on and off
    OBJECT_KEY = arcade.key.F6      # names on the fish, the hook and the trade

    def __init__(self, state: GameState = None, spawn_at=None):
        """`spawn_at`: where to put the player down, if not where every boat
        lands them - on the jetty, at the head of its gangplank (LANDING)."""
        super().__init__(state)
        self.particles = ParticleField()
        self.island = get_island_backdrop()
        self.music = get_fishing_music()
        self.sea = get_sea_ambience()   # the waves washing in, under the music

        # The player starts empty-handed - the rod is something asked for,
        # at the water or with the rod key - just off the boat, turned to the
        # captain along the jetty.
        self.character = DirectionalCharacter(get_character_art(self.state.character),
                                              0, 0, facing="east")
        self.character.place_feet(*(spawn_at or (LANDING if self.island
                                                 else self.PAINTED_START)))
        self.character.update_animation(0.0)
        # Boards underfoot on the pier and the jetty sound of wood, the
        # beach of sand.
        self.character.footstep = self._footstep_sound
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)

        self.shoal = get_fish_art()
        self.fish_list = arcade.SpriteList()
        for _ in range(self.SHOAL_SIZE):
            self._spawn_fish()

        # Captain Hook, out on the jetty in front of the boat shed
        # (game/locations/fishing/captain.py), turning to whoever comes up.
        self.captain = NPC(*(JETTY_SPOT if self.island else self.PAINTED_CAPTAIN_SPOT),
                           name=SPEAKER, voice=VOICE, lines=(),
                           texture=get_captain_texture(), interact_radius=TALK_RADIUS,
                           foot_width=30, foot_behind=8, foot_ahead=10)
        self.captain_looks = get_captain_textures()
        self.captain_prompt = HoldPrompt(label="Hold E to talk")
        # The catching net is cut out of its sheet now, with the island,
        # rather than in the middle of the first encounter (once per run).
        get_net_frames()
        self.held_mythical = False   # the fish held up in the catch pose shines
        self._held_shine = None      # ...in these frames, made the first time
        self.popup = CollectionPopup()

        # What to do next, in the top-left corner; and the map and the
        # checklist on M and Tab/I, and the captain's chart
        # (game/locations/fishing/ferry.py).
        self.objective = ObjectiveCard()
        # The fish storage under it (game/locations/fishing/storage.py): a
        # button that opens the record of every fish landed, by kind.
        self.storage = FishStorage(self.state, self.shoal,
                                   top=self.objective.bottom - BUTTON_GAP,
                                   icon=crate_icon(self.island) if self.island else None)
        self.journal = IslandJournal(self)
        self.boarding = None      # the walk down to his boat, once it is to sail
        # Wherever this was built from, the player is on Momoshima now: the
        # map's pin and the captain's chart both go by it.
        self.state.island = "fishing"

        # Hand-drawn collision on top of the painting's own: boxes that block,
        # and WALKABLE boxes that open ground back up. Edited in game with F4
        # (dev/collider_editor.py), which writes FISHING_OBSTACLES_JSON on
        # CTRL+S - until then there is no file, and no boxes.
        self.obstacles = ColliderLayer.load(FISHING_OBSTACLES_JSON)
        self.editor = ColliderEditor(self.obstacles, default_kind=PROP)
        self.show_mask = False
        self.mask_overlay = None     # built on the first F1
        self.show_footprints = False
        self.show_objects = False
        self.effects_on = True

        # Waves. The crests only need somewhere wet to surface, so they run
        # over the painted backdrop too; the foam rolling up the shore is the
        # island's own, since only it knows where the shore is.
        self.waves = WaveCrests(self._random_sea_point, self._is_sea)
        # And the wind in the palms and the grass (game/locations/fishing/
        # wind.py), cut out of the island's own picture - so only over it.
        self.wind = get_wind(self.island) if self.island else None

        self.hook_x, self.hook_y = self._sea_near(*self.character.feet)
        self.dialogue = None      # the question on screen, if there is one
        self.bite_in = 0.0        # seconds left of watching the float, 0 = not
        self.notice = ""          # a nudge, shown for a couple of seconds
        self.notice_timer = 0.0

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
        if self.captain.blocks(x, y) or self.obstacles.blocks(x, y):
            return False
        if self.obstacles.opens(x, y):
            return True
        if self.island:
            return self.island.is_land(x, y)
        return (60 < x < SCREEN_WIDTH - 60
                and self.PAINTED_WATER_TOP - 8 < y < self.PAINTED_BANK_TOP)

    def _sea_near(self, x, y):
        if self.island:
            return self.island.nearest_sea(x, y)
        return x, self.PAINTED_WATER_TOP - 60

    def _on_planks(self, x, y):
        return bool(self.island) and self.island.on_planks(x, y)

    def _footstep_sound(self):
        """Each footfall: wood on the pier and the jetty's boards (the
        backdrop's PLANKS), and sand on the rest of the island, which is all
        beach. The painted fallback has no beach, and keeps the shared
        footsteps."""
        if self._on_planks(*self.character.feet):
            return get_wood_step_sound()
        if self.island:
            return get_sand_step_sound()
        return get_footstep_sound()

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

    def _reaches(self, x, y):
        """Whether the line reaches (x, y): the player stood at the shore,
        and the spot no further from their boots than CAST_REACH. The
        distance first, since it is the cheap one."""
        feet_x, feet_y = self.character.feet
        return (math.hypot(x - feet_x, y - feet_y) <= self.CAST_REACH
                and self._at_the_shore())

    def _too_far(self):
        """Water clicked that the line does not reach: walk down to the
        shore if the player is nowhere near it, and if they are, the spot is
        further out than the line goes."""
        self._say(self.REACH_TEXT if self._at_the_shore() else self.SHORE_TEXT)

    def _hook_in_water(self):
        """Whether the hook is in water the line reaches. When it is not -
        the player walked inland, or the rod came out away from the sea -
        the float hangs off the rod tip instead of the line stretching away
        to wherever the hook was last left."""
        return (self._is_sea(self.hook_x, self.hook_y)
                and self._reaches(self.hook_x, self.hook_y))

    @staticmethod
    def _fish_heading():
        """Mostly along the coast rather than straight up or down it. The
        fish are drawn side-on, so turning one round is a matter of mirroring
        it, which only covers swimming left and right - a fish heading due
        north has to be near enough side-on to still read."""
        return random.choice((0.0, math.pi)) + random.uniform(-0.9, 0.9)

    def _spawn_fish(self, mythical=None):
        """One fish into the water: whatever the sea is short of (_next_fish).

        Whether it shines is settled here, when it is put in the sea, rather
        than when it is hooked: a rainbow in the water is something the
        player can spot from the beach and go after, and that is worth far
        more than a surprise sprung on them after the decision.

        `mythical` set says outright which it is, of any kind - F2's rainbow
        beside the player."""
        if mythical is None:
            art, mythical = self._next_fish()
        else:
            art = random.choice(self.shoal)
        heading = self._fish_heading()
        fish = make_sprite(art.facing(heading, 0 if mythical else None),
                           *self._random_sea_point())
        fish.art = art
        fish.mythical = mythical
        fish.heading = heading
        fish.speed = random.uniform(*self.FISH_SPEED)
        self.fish_list.append(fish)

    def _next_fish(self):
        """(species, mythical) for the next fish into the water.

        While no mythical fish is swimming, a mythical one, of any kind.
        Then, while a kind has no plain fish of its own in the water (a
        rainbow salmon is no salmon to the kitchen), a plain one of that
        kind. Only then any kind at all, mythical every so often.

        Every hooked fish is replaced at once (_hook), so whatever the player
        takes out of the sea - the last salmon, the last rainbow - swims back
        in, and a hunt does not end the moment it succeeds. The water starts
        with a mythical one, then the ten kinds, then the rest at random."""
        if not any(fish.mythical for fish in self.fish_list):
            return random.choice(self.shoal), True
        swimming = {fish.art.name for fish in self.fish_list if not fish.mythical}
        missing = [art for art in self.shoal if art.name not in swimming]
        if missing:
            return random.choice(missing), False
        return self._pick_art(), random.random() < MYTHICAL_CHANCE

    def _pick_art(self):
        """Any kind at random, the ones the sushi needs favoured."""
        weights = [self.WANTED_WEIGHT if art.name in self.WANTED_KINDS else 1
                   for art in self.shoal]
        return random.choices(self.shoal, weights=weights)[0]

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
        This island has a track of its own, with the sea washing in under it."""
        arcade.set_background_color(arcade.color.SKY_BLUE)
        get_island_music().stop()
        self.music.start()
        self.sea.start()
        get_click_sound().load()   # read now, so the first answer is prompt
        get_wood_step_sound().load()   # and the first steps, on the jetty
        get_sand_step_sound().load()   # and on the beach
        get_rod_sound().load()         # and the rod coming out
        get_hop_sound().load()         # and the first hop
        if self.arriving:
            self.arriving = False
            self.iris.open()
            self.fade.from_black()

    def on_hide_view(self):
        """The track and the sea belong to the island, so they stop on the
        way out rather than following the player into an encounter, which
        has its own. Held keys are dropped too, Shift with them: their
        releases will arrive at whatever view is showing by then, not here."""
        self.music.stop()
        self.sea.stop()
        self.controls.clear()

    def _aim(self, x, y):
        """Drop the hook at (x, y) as long as that is open water the line
        reaches. Pointed further out than the line goes, the hook goes as
        far as it does that way (a pixel short, so it is not lost to
        rounding); pointed at the beach or over the roof, or with the player
        away from the shore, it is simply not taken, so the hook stays
        wherever it last legally landed.

        A cast that is out waiting on a bite is left where it was put: the
        float should sit still on the water, not chase the pointer about."""
        if self.bite_in > 0:
            return
        feet_x, feet_y = self.character.feet
        distance = math.hypot(x - feet_x, y - feet_y)
        if distance > self.CAST_REACH:
            pulled_in = (self.CAST_REACH - 1) / distance
            x = feet_x + (x - feet_x) * pulled_in
            y = feet_y + (y - feet_y) * pulled_in
        if self._is_sea(x, y) and self._at_the_shore():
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
        self._rod_out()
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
        the rest through Inventory.add_fish(), as sushi_fish and - a salmon,
        a red tuna or a white tuna - by kind as well. Either way it goes into
        the fish storage's record (fish_caught) by kind, a mythical one under
        MYTHICAL - kept there after it is traded, as a record of the catch."""
        was_mythical = self.met_mythical
        species = getattr(self.met, "name", None)   # for the checklist's fish
        self.met = None
        self.met_mythical = False
        back_to_the_captain = False
        if caught:
            if was_mythical:
                inventory = self.state.inventory
                inventory.mythical_fish += 1
                if species:
                    caught_as = MYTHICAL + species
                    inventory.fish_caught[caught_as] = inventory.fish_caught.get(caught_as, 0) + 1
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

    # -- Captain Hook ---------------------------------------------------------
    def _talk(self, lines, then=None, speaker=SPEAKER):
        """Put `lines` up one box at a time - in the captain's name and deep
        voice, unless `speaker` is None for a line nobody says - and do
        `then` once the last one has been read. ENTER or a left click moves
        each box on (the first press on a line still arriving shows the rest
        of it), and so do ESCAPE and a right-click."""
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
            # The ticket is passage now: out comes his chart.
            self._talk((PASSAGE,), then=self.journal.open_chart)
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
        self._lower_catch()
        inventory = self.state.inventory
        inventory.mythical_fish -= 1
        inventory.boat_ticket = True
        self.state.captain_unlocked = True
        self.popup.show(ticket_texture(), TICKET)

    def board(self, destination):
        """"Set sail" said on his chart: the two of them walk down the
        gangplank into his boat (game/locations/fishing/ferry.py), and it
        sails for `destination` once they are both aboard. The rod goes away
        for it, and any cast with it."""
        self.bite_in = 0.0
        self.character.carry_rod(False)
        self.controls.clear()
        self.boarding = Boarding(self, destination)

    # -- the objective card -----------------------------------------------------
    def _objective(self):
        """The line on the objective card. Captain Hook's trade comes first,
        the storyboard's two scenes in order; once the ticket is in hand, it
        names whichever of the kitchen's three fish are still to catch."""
        state, inventory = self.state, self.state.inventory
        if not state.captain_unlocked:
            if inventory.mythical_fish > 0:
                return "Bring the Mythical Fish to Captain Hook."
            if state.captain_met:
                return "Catch a shimmering Mythical Fish."
            return "Talk to Captain Hook on the jetty."
        missing = [f"a {called}" for field, called in self.SUSHI_FISH
                   if getattr(inventory, field, 0) < 1]
        if missing:
            listed = (missing[0] if len(missing) == 1
                      else ", ".join(missing[:-1]) + " and " + missing[-1])
            return f"Catch {listed}."
        return "Ask Captain Hook to sail you to the farm."

    # How near the player has to come before he turns to look at them.
    CAPTAIN_LOOKS_WITHIN = 260

    def _turn_captain(self):
        """He faces out from the jetty until somebody comes up to him, and
        then looks at them: in profile when they are beside him, from the
        front or from behind when they are below or above him."""
        x, y = self.character.feet
        dx, dy = x - self.captain.x, y - self.captain.y
        if math.hypot(dx, dy) > self.CAPTAIN_LOOKS_WITHIN:
            facing = "south"
        elif abs(dx) >= abs(dy):
            facing = "east" if dx > 0 else "west"
        else:
            facing = "north" if dy > 0 else "south"
        texture = self.captain_looks[facing]
        if self.captain.sprite.texture is not texture:
            self.captain.sprite.texture = texture
            self.captain.texture = texture

    # -- developer keys (F1-F6) ---------------------------------------------
    def _debug_key(self, key):
        """One of the F keys, if it is one. They are for building the island,
        not playing it: none of them is on the hint bar."""
        if key == self.MASK_KEY:
            self._toggle_mask()
        elif key == self.MYTHICAL_KEY:
            self._debug_mythical()
        elif key == self.FOOTPRINT_KEY:
            self.show_footprints = not self.show_footprints
        elif key == self.EFFECTS_KEY:
            self.effects_on = not self.effects_on
            self._say("Effects on." if self.effects_on
                      else "Effects off: wave crests, splashes and surf.")
        elif key == self.OBJECT_KEY:
            self.show_objects = not self.show_objects
        else:
            return False
        return True

    def _toggle_mask(self):
        """F1: where the boots may go, everything else tinted red. Built on
        the first press, since a scene nobody debugs should not pay for a
        full-screen overlay it never shows."""
        if self.island is None:
            self._say("No painted island here to show the mask of.")
            return
        if self.mask_overlay is None:
            self.mask_overlay = self.island.blocked_overlay()
        self.show_mask = not self.show_mask

    def _debug_mythical(self):
        """F2: a mythical fish into the water beside the player - for trying
        the captain's trade and the net's odds without waiting on one in
        twelve."""
        self._spawn_fish(mythical=True)
        fish = self.fish_list[-1]
        fish.center_x, fish.center_y = self._sea_near(*self.character.feet)
        self._say("Debug: a mythical fish is in the water nearby.")

    def _draw_debug_collision(self):
        """F3: what stops the boots - the painted island's OBSTACLES
        (yellow), the boxes drawn with F4 (in the editor's colours), the
        captain's footprint and how near he can be talked to (pink) - how
        far from the player the shore check looks for water (blue) and how
        far their line reaches (pale blue), the boards where footsteps sound
        of wood (tan), and the way the two of them walk aboard his boat
        (pink dots)."""
        if self.island:
            for left, top, right, bottom in self.island.OBSTACLES:
                arcade.draw_lrbt_rectangle_outline(left, right, SCREEN_HEIGHT - bottom,
                                                   SCREEN_HEIGHT - top, (255, 226, 60), 2)
            for left, top, right, bottom in self.island.PLANKS:
                arcade.draw_lrbt_rectangle_outline(left, right, SCREEN_HEIGHT - bottom,
                                                   SCREEN_HEIGHT - top, (214, 150, 90), 2)
        self.editor.draw_colliders(show_labels=True)
        left, bottom, right, top = self.captain.footprint
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (255, 90, 200), 2)
        arcade.draw_circle_outline(self.captain.x, self.captain.y,
                                   self.captain.interact_radius, (255, 90, 200, 170), 2)
        for spot in ABOARD.values():
            arcade.draw_line_strip((GANGPLANK_TOP, GANGPLANK_FOOT, spot), (255, 90, 200), 2)
        for spot in (GANGPLANK_TOP, GANGPLANK_FOOT, *ABOARD.values()):
            arcade.draw_circle_filled(*spot, 5, (255, 90, 200))
        x, y = self.character.feet
        arcade.draw_circle_outline(x, y, self.SHORE_REACH, (90, 200, 255, 170), 2)
        arcade.draw_circle_outline(x, y, self.CAST_REACH, (205, 240, 255, 150), 2)
        arcade.draw_circle_filled(x, y, 4, (90, 200, 255))

    def _draw_debug_objects(self):
        """F6: names on things - every fish in the water (and whether it is
        mythical), the hook, the captain's side of the trade, and where the
        player's boots are."""
        for fish in self.fish_list:
            tag = fish.art.called + (" - MYTHICAL" if fish.mythical else "")
            draw_readable_text(tag, fish.center_x, fish.center_y + 22,
                               (255, 246, 214), font_size=12, anchor_x="center")
        draw_readable_text("hook", self.hook_x + 10, self.hook_y + 8,
                           (255, 200, 120), font_size=12)
        state, inventory = self.state, self.state.inventory
        draw_readable_text(f"met {state.captain_met}  traded {state.captain_unlocked}  "
                           f"mythical {inventory.mythical_fish}  ticket {inventory.boat_ticket}",
                           self.captain.x + 40, self.captain.y - 28, (255, 180, 230),
                           font_size=12, anchor_x="right")
        x, y = self.character.feet
        draw_readable_text(f"feet {int(x)}, {int(y)}   shore {self._at_the_shore()}",
                           x + 24, y + 6, (180, 230, 255), font_size=12)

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
        if not self._hook_in_water():
            # No water the line reaches: the float hangs off the tip of the
            # rod, swaying a little, rather than the line stretching off to
            # the sea on the other side of the island.
            float_x = start_x + math.sin(self.elapsed * 2.2) * 3.0
            float_y = start_y - self.DANGLE
            arcade.draw_line(start_x, start_y, float_x, float_y, (245, 245, 235, 220), 2)
            arcade.draw_circle_filled(float_x, float_y, 6, (230, 90, 70))
            arcade.draw_circle_filled(float_x, float_y + 1, 3, (250, 250, 245))
            return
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
        self.objective.draw()
        # The island's name across the top, as the farm shows its own.
        draw_location_title(ISLAND_TITLE)
        # The fish storage button under the card, and its record if open.
        self.storage.draw(self.elapsed)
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
                # With the effects off (F5) the surf holds still. The picture
                # comes with the palms' crowns and the grass patched out of
                # it; the wind puts them back, swaying, below.
                self.island.draw(self.elapsed if self.effects_on else 0.0,
                                 painting=self.wind.painting if self.wind else None)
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
            if self.effects_on:
                self.waves.draw()
            self.fish_list.draw()
            # The palms and the grass in the wind, over any fish swimming
            # under the leaves that hang out over the water.
            if self.wind:
                self.wind.draw(moving=self.effects_on)
            if self.show_mask and self.mask_overlay:
                self.mask_overlay.draw()
            self._draw_people()
            if self.met:
                self._draw_mark()
            if self.effects_on:
                self.particles.draw()
            if self.show_footprints:
                self._draw_debug_collision()
            if self.show_objects:
                self._draw_debug_objects()

            if self.editor.active:
                # The editor draws its own title and help, so the island's
                # are left off rather than fighting it for the same strips.
                self.editor.draw()
            else:
                self.captain_prompt.draw(*self.captain.label_point)
                # Signage last: the sea reaches the top of the canvas here, so
                # a fish swimming past would otherwise surface over the sign.
                self._draw_hud()
                draw_key_hints(self.FOOTER)

            # The question sits over everything, since nothing else on screen
            # is meant to be read while it is up, and so does an open map or
            # checklist - and the transitions sit over that, because they take
            # the whole picture away. The pause overlay is last of all.
            if self.dialogue:
                self.dialogue.draw()
            self.journal.draw()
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
        # The music and the sea are under the scene, not under the player, so
        # they run through the pause too; nothing else moves while paused.
        self.music.keep_going(dt)
        self.sea.keep_going(dt)
        if self.pause.active:
            return
        self.elapsed += dt
        self.controls.update(dt)
        self.waves.update(dt)
        if self.wind:
            self.wind.update(dt, moving=self.effects_on)
        self._swim(dt)
        if self.dialogue:
            self.dialogue.update(dt)
        if self.journal.active:
            self.journal.update(dt)
        self.notice_timer = max(self.notice_timer - dt, 0.0)

        # The captain breathes, and hold E next to him to talk - but not
        # while anything else has the player's attention: a message box, an
        # open map, checklist or fish storage, a fish on the line, the
        # ticket's banner, or the walk down to his boat (which turns him itself).
        self.captain.update(dt)
        if not self.boarding:
            self._turn_captain()
        self.popup.update(dt)
        near = (not self.dialogue and not self.met and not self.popup.active
                and not self.editor.active and not self.journal.active
                and not self.storage.open and not self.boarding
                and self.captain.in_range(*self.character.feet))
        if self.captain_prompt.update(dt, near, self.controls.interact_seconds):
            self._talk_to_captain()

        # The objective card changes once whatever is being said or shown
        # has finished, so a new objective slides in where it will be seen
        # rather than behind a message box or the ticket's banner.
        waiting = bool(self.dialogue or self.popup.active) and bool(self.objective.text)
        self.objective.update(dt, self.objective.text if waiting else self._objective())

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
                self.sea.stop()
                encounter_music(self.met_mythical).restart()
                self.iris.close((self.character.center_x, self.character.center_y),
                                self._go_meet)
        self.fade.update(dt)
        self.iris.update(dt)

        # The sea, the shoal and the player all carry on behind a message
        # box - only the player's hands are taken away. A world that freezes
        # solid every time somebody speaks looks broken.
        held_still = (self.dialogue or self.met or self.popup.active or self.editor.active
                      or self.journal.active or self.storage.open or self.boarding)
        walk_x, walk_y = (0, 0) if held_still else self.controls.direction
        was_x, was_y = self.character.base_x, self.character.base_y
        if self.boarding:
            # On the way aboard: the player is walked down to the boat, not
            # by the keys.
            self.boarding.update(dt)
        elif self.character.walk(walk_x, walk_y, dt, self._can_stand,
                                 running=self.controls.running):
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

        # Nothing bites while the map, checklist or fish storage is open: the
        # float waits on the water for the player to come back to it.
        if self.bite_in > 0 and not self.journal.active and not self.storage.open:
            self.bite_in -= dt
            if self.bite_in <= 0:
                self._reel_in()

        self.character.update_animation(dt)
        self.particles.update(dt)

    # -- input ----------------------------------------------------------------
    def on_mouse_motion(self, x, y, dx, dy):
        if self.met or self.boarding or self.editor.active:
            return
        if self.journal.on_mouse_motion(x, y):
            return
        if self.dialogue:
            self.dialogue.on_mouse_motion(x, y)
            return
        if self.pause.on_mouse_motion(x, y, dx, dy):
            return
        # The fish storage's button lights up under the pointer; with its
        # record open, the pointer is the record's and the hook stays put.
        self.storage.on_mouse_motion(x, y)
        if self.storage.open:
            return
        self._aim(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        # Hands off from the moment something takes the line until the
        # window has been handed over - the encounter is not interruptible,
        # and a click during the iris would be a click on a scene already gone.
        # The same while the ticket's banner is up: it has the floor; and on
        # the walk down to the captain's boat, which ends in leaving.
        if self.met or self.boarding or self.popup.active:
            return
        # An open map or checklist takes the click: a click closes it, once
        # it has been up long enough to read.
        if self.journal.on_mouse_press(x, y, button):
            return
        if self.editor.active:
            self.editor.on_mouse_press(x, y, button, modifiers)
            return
        if self.dialogue:
            if self.dialogue.options or button != arcade.MOUSE_BUTTON_LEFT:
                # An answer is picked by clicking on it; a right-click backs
                # out of the question, or moves a line on.
                self.dialogue.on_mouse_press(x, y, button)
            elif not self.dialogue.finished:
                # A line with nothing to answer - the captain's, or the
                # narration - goes the way ENTER takes it: a click anywhere
                # while it is still arriving shows the rest of it...
                self.dialogue.skip()
            else:
                # ...and a click on a whole line moves on to the next one,
                # the last of them ending the conversation.
                self.dialogue.choose(None)
            return
        if self.pause.on_mouse_press(x, y, button, modifiers):
            return
        # The fish storage: its button opens the record of the catch, and
        # with the record open any click puts it away again.
        if self.storage.on_mouse_press(x, y):
            self.controls.clear()
            get_click_sound().play()
            return

        # A fish the player can see and reach, taken off the end of the rod.
        # It has to actually be in hand: that is what the rod key is for. And
        # it has to be within the line's reach of where they stand.
        fish = self._fish_at(x, y)
        if fish is not None:
            if not self.character.rod_out:
                self._say("Switch out the fishing rod first - Press Q.")
            elif not self._reaches(fish.center_x, fish.center_y):
                self._too_far()
            else:
                self._aim(x, y)
                self._hook(fish)
            return

        # The sea, fished blind - as long as the line reaches it.
        if self._is_sea(x, y):
            if self._reaches(x, y):
                self._ask_about_the_water(x, y)
            else:
                self._too_far()
            return
        self._aim(x, y)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.editor.active:
            self.editor.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.editor.active:
            self.editor.on_mouse_release(x, y, button, modifiers)

    def _rod_out(self):
        """Take the rod out, to the sound of it coming out - unless it is
        already in hand, which is no reason to play it again."""
        if not self.character.rod_out:
            get_rod_sound().play()
            self.character.carry_rod(True)

    def _toggle_rod(self):
        if not self.character.rod_out:
            self._rod_out()
            # Out of hand the hook is not tracked, so it may be sat on the
            # sand where it was last walked, or out of the line's reach.
            # Flick it into the nearest water - which, away from the shore,
            # the line does not reach, and the float hangs off the rod.
            if not self._hook_in_water():
                self.hook_x, self.hook_y = self._sea_near(*self.character.feet)
            self._say("Rod out - click a fish to hook it." if self._at_the_shore()
                      else "Rod out - walk down to the shore to fish.")
        else:
            self.character.carry_rod(False)
            self.bite_in = 0.0        # putting it away gives up on any cast
            self._say("Rod away.")

    def on_key_press(self, key, modifiers):
        if self.met or self.boarding or self.popup.active:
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
        # An open fish storage takes every key: ESCAPE, ENTER or E put it
        # away, before ESCAPE would ever pause.
        if self.storage.on_key_press(key):
            return
        # M opens the map and Tab/I the checklist, and an open one takes
        # every key (ESCAPE closes it before it would pause) - but neither
        # opens over the collider editor or the pause overlay.
        if not (self.editor.active or self.pause.active) and self.journal.on_key_press(key):
            return
        # The editor's own toggle first, so it can close itself; while it is
        # open it owns the keyboard ahead of the pause overlay (ESCAPE closes
        # it), as on the farm. Held keys are dropped either way, or a walk
        # key down when it opened would stay latched behind it.
        if key == self.EDITOR_KEY:
            self.editor.toggle()
            self.controls.clear()
            return
        if self.editor.on_key_press(key, modifiers):
            return
        if self.pause.on_key_press(key, modifiers):
            return
        if self._debug_key(key):
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == ROD:
            self._toggle_rod()
