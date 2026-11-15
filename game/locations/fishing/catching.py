"""
[Member 2] Scene 2 - catching, one fish at a time.

Hooking something on the island does not land it. It takes the player here
instead, to a picture with two sandbars in it: the fish on the far one, the
character on the near one with their back to the camera, and the whole thing
settled in conversation - which is how the handheld monster-catching games
have staged an encounter for thirty years, and it reads instantly.

The scene owns nothing except the outcome. It is handed the fish and the
island scene it came from, and on the way out it tells the island whether
the fish is in the basket; the island is still sitting there in memory with
the player exactly where they were left. Inventory is updated by the island
(FishIslandScene.came_back), not here.

Catching is the proposal's netting minigame: "Catch" swings the net
(game/locations/fishing/net.py) down over the fish, and a swing can miss.
A miss is not the end - the fish hops out of the net with a splash, and the
player is asked again, Catch or Run. Up to MAX_TRIES swings in all, though
the player is never shown how many are left; if every one misses, the fish
gets away and the island is told it was not caught.

Input order: the pause overlay first - ESCAPE pauses here, because every
question in an encounter must be answered and there is nothing to back out
of - then the conversation, which is the only other thing on screen. While
the net is in the air nothing is asked, so nothing can be answered twice.
"""

import math
import os
import random

import arcade
from PIL import Image

from game.gameplay import GameplayScene
from game.app.constants import (
    CATCHING_BACKGROUND,
    GENERATED_DIR,
    PROJECT_DIR,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from game.app.session import GameState
from game.shared.art import make_sprite
from game.shared.audio import (
    encounter_music,
    get_click_sound,
    get_island_music,
    get_net_sound,
)
from game.shared.dialogue.box import DialogueBox
from game.shared.particles import ParticleField
from game.shared.player.art import get_character_art
from game.shared.player.character import DirectionalCharacter
from game.shared.text import draw_location_title
from game.shared.widgets.hints import draw_key_hints
from game.shared.widgets.menu import draw_dithered_ground, draw_gradient_sky
from game.locations.fishing.fish import FishArt
from game.locations.fishing.net import get_net_frames
from game.locations.fishing.shapes import ISLAND_TITLE, draw_cloud, draw_sun
from game.locations.fishing.transitions import Fade


def cover_the_window(path, cached_as):
    """A painting scaled up until it covers the canvas and cropped to it,
    saved as a real PNG and handed back as a texture.

    Cover rather than fit: a picture drawn to a different shape than the
    canvas either loses a strip off its sides or gains a band of nothing
    along the top, and losing the strip is much the lesser of the two."""
    image = Image.open(path).convert("RGB")
    zoom = max(SCREEN_WIDTH / image.width, SCREEN_HEIGHT / image.height)
    image = image.resize((round(image.width * zoom), round(image.height * zoom)),
                         Image.LANCZOS)
    left = (image.width - SCREEN_WIDTH) // 2
    top = (image.height - SCREEN_HEIGHT) // 2
    view = image.crop((left, top, left + SCREEN_WIDTH, top + SCREEN_HEIGHT))
    where = os.path.join(GENERATED_DIR, cached_as)
    view.save(where)
    return arcade.load_texture(where)


class _ScaledPose:
    """A shared Pose seen at another scale: the same drawings, with every
    measurement taken off them multiplied (as the kitchen does for its own
    larger player, game/locations/kitchen/character.py)."""

    __slots__ = ("_pose", "boot_offset", "foot_drop", "shadow_width", "rod_anchor")

    def __init__(self, pose, scale):
        self._pose = pose
        self.boot_offset = pose.boot_offset * scale
        self.foot_drop = pose.foot_drop * scale
        self.shadow_width = pose.shadow_width * scale
        self.rod_anchor = (pose.rod_anchor[0] * scale, pose.rod_anchor[1] * scale)

    @property
    def frames(self):
        return self._pose.frames

    def texture(self, step):
        return self._pose.texture(step)


class EncounterCharacter(DirectionalCharacter):
    """The player as met in an encounter: the shared character drawn SCALE
    times its size. The island's art is sized for walking a whole island;
    on the near sandbar, close to the camera, it stood child-sized beside
    the fish it was out to catch. A whole number, so every pixel of the art
    stays square - draw its list with pixelated=True."""

    SCALE = 2
    IDLE_BOB = DirectionalCharacter.IDLE_BOB * SCALE

    def __init__(self, art, x, y, facing="south"):
        super().__init__(art, x, y, facing)
        self.scale = self.SCALE

    @property
    def current(self):
        pose = super().current
        cache = self.__dict__.setdefault("_scaled_poses", {})
        scaled = cache.get(pose)
        if scaled is None:
            scaled = cache[pose] = _ScaledPose(pose, self.SCALE)
        return scaled

    def draw_shadow(self):
        """The shared shadow, as big again as the player."""
        x, y = self.feet
        arcade.draw_ellipse_filled(x, y + 3 * self.SCALE, self.current.shadow_width,
                                   12 * self.SCALE, (30, 45, 55, 85))


_CATCHING_BACKDROP = None


def get_catching_backdrop():
    """The catching scene's painting, cropped to the canvas once per run.
    None if the file is missing, which leaves that scene on painted sky."""
    global _CATCHING_BACKDROP
    if _CATCHING_BACKDROP is None:
        if not os.path.isfile(CATCHING_BACKGROUND):
            print(f"{os.path.relpath(CATCHING_BACKGROUND, PROJECT_DIR)} not found - "
                  "using the painted backdrop.")
            return None
        # In a list of its own because that is what arcade draws: a sprite
        # on its own has no draw() of its own to call.
        _CATCHING_BACKDROP = arcade.SpriteList()
        _CATCHING_BACKDROP.append(make_sprite(
            cover_the_window(CATCHING_BACKGROUND, "catching_scene.png"),
            SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))
    return _CATCHING_BACKDROP


class CatchingScene(GameplayScene):
    """One fish, met face to face, until it is caught or given up on."""

    # Where the two of them stand, read off the two sandbars painted into the
    # background (converted from the prototype's 960x620 window the same way
    # as the island's map, see game/locations/fishing/backdrop.py). The fish
    # is on the far one, up and to the right; the player on the near one,
    # down and to the left. The shared message box covers more of the near
    # sandbar than the prototype's did, so the player stands on its far rim,
    # boots on the sand and just clear of the box - drawn twice the island's
    # size (EncounterCharacter), as tall as the fish they are after is long.
    FISH_SPOT = (1508, 557)
    MAN_SPOT = (498, 300)

    FADE_SECONDS = 0.45
    BOB_HEIGHT = 5.0      # how far the fish rides up and down on the spot
    BOB_SPEED = 2.2
    AWAY_SECONDS = 1.6    # how long "You got away safely!" stands on its own

    CATCH_ANSWER = "Catch"
    RUN_ANSWER = "Run"
    YES, NO, OK = "Yes", "No", "OK"

    # The net. Each swing lands with a chance; a mythical fish is warier.
    # Over MAX_TRIES swings that leaves an ordinary fish about a 3% chance of
    # getting away, and a mythical one about 17%.
    MAX_TRIES = 5
    CATCH_CHANCE = 0.5
    MYTHICAL_CATCH_CHANCE = 0.3
    SWING_SECONDS = 0.7       # the net's drawings, played once, top to bottom
    NET_OVER_FISH = 1.25      # the net's head this much wider than the fish
    NET_DROP = 0.8            # starts this many fish-heights above it
    DODGE_SECONDS = 0.5       # the fish's hop out of a net that missed
    DODGE_HEIGHT = 46
    FLEE_SPEED = 900          # px a second, swimming off after the last miss

    FOOTER = "W/S choose - ENTER answer - MOUSE click an answer - ESCAPE pause"

    # Fallback layout, used only if the catching painting is missing.
    PAINTED_WATER_TOP = 300

    def __init__(self, state: GameState, fish: FishArt, island_scene, mythical=False):
        super().__init__(state)
        self.fish = fish
        self.mythical = mythical
        self.island_scene = island_scene    # the scene to hand the window back to
        self.backdrop = get_catching_backdrop()
        self.music = encounter_music(mythical)
        self.particles = ParticleField()
        self.fade = Fade(self.FADE_SECONDS)
        self.dialogue = None
        self.settled = False        # true once the outcome has been decided
        self.leaving_in = 0.0       # seconds until it sees itself out, 0 = not
        self.opened = False         # the encounter has been announced
        self.question = ""          # what Catch or Run is being asked under

        self.tries_left = self.MAX_TRIES
        self.chance = self.MYTHICAL_CATCH_CHANCE if mythical else self.CATCH_CHANCE
        self.net = get_net_frames()       # [] if its art is unusable: unseen
        self.net_sound = get_net_sound()  # silent if its file is
        self.swing_for = 0.0        # seconds left of a swing in the air
        self.netted = False         # caught: the net stays down over the fish
        self.dodge_for = 0.0        # seconds left of the hop out of a miss
        self.fleeing = False        # every swing missed: it swims off

        self.shine = fish.shining("big") if mythical else None
        self.fish_sprite = make_sprite(self.shine[0] if self.shine else fish.big,
                                       *self.FISH_SPOT)
        self.fish_list = arcade.SpriteList()
        self.fish_list.append(self.fish_sprite)

        # Facing away from the camera, rod up, the way the player's own
        # character is drawn in every game that stages a fight this way.
        self.character = EncounterCharacter(get_character_art(self.state.character),
                                            0, 0, facing="north")
        self.character.carry_rod(True)
        self.character.place_feet(*self.MAN_SPOT)
        self.character.update_animation(0.0)
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)

    # -- talking --------------------------------------------------------------
    def _ask(self, text, options, reply):
        """The box comes down before the answer is acted on, so a reply is
        free to ask the next question."""
        def answered(choice):
            self.dialogue = None
            reply(choice)

        self.dialogue = DialogueBox(text, options, answered)

    @property
    def called(self):
        """What to call the thing on the sandbar. A mythical one is named
        for what makes it worth the trouble, since that is the only word
        the player needs to know they have found something."""
        return f"mythical {self.fish.called}" if self.mythical else self.fish.called

    def _offer(self, text):
        """Catch or Run, under `text` - kept, so that backing out of the
        question, or deciding not to run after all, asks it again as it was
        rather than starting the encounter over."""
        self.question = text
        self._ask(text, (self.CATCH_ANSWER, self.RUN_ANSWER), self._answered)

    def _opening(self, _choice=None):
        opening = ("A mythical {0} appeared!" if self.mythical
                   else "A wild {0} appeared!")
        self._offer(opening.format(self.fish.called))

    def _answered(self, choice):
        if choice == self.CATCH_ANSWER:
            self._swing()
        elif choice == self.RUN_ANSWER:
            self._really_run()
        else:
            # Backed out with a right-click, which is not an answer to
            # anything - ask again rather than leaving the scene silent.
            self._offer(self.question)

    def _really_run(self):
        """Running is checked, because it is the one answer that throws the
        fish away, and nobody means to press it twice."""
        def answered(choice):
            if choice == self.YES:
                self._ran()
            else:
                self._offer(self.question)
        self._ask(f"Are you sure you want to give up catching "
                  f"the {self.called}?", (self.YES, self.NO), answered)

    # -- the net ----------------------------------------------------------------
    def _swing(self):
        """The net comes down over the fish. Whether it holds is settled when
        it lands (_landed): until then there is no question on screen, so
        nothing can be answered twice."""
        self.swing_for = self.SWING_SECONDS
        self.net_sound.play()

    def _landed(self):
        self.tries_left -= 1
        if random.random() < self.chance:
            self._caught()
        else:
            self._missed()

    def _caught(self):
        """In the net - and it stays there, the fish showing through the
        mesh, until the screen goes down."""
        self.settled = True
        self.netted = True
        self.particles.burst(self.fish_sprite.center_x, self.fish_sprite.center_y,
                             22, 220, 0.6, 7, (255, 245, 200, 255))
        self._ask(f"{self.called.capitalize()} was caught!", (self.OK,),
                  lambda choice: self._leave(caught=True))

    def _missed(self):
        """The net comes up empty. The fish hops out of it with a splash, and
        either the player has another go - not told how many are left, so
        every swing could be the last - or that was the last one and it is
        gone."""
        self.dodge_for = self.DODGE_SECONDS
        self.particles.burst(self.fish_sprite.center_x, self.fish_sprite.center_y - 20,
                             18, 260, 0.55, 6, (215, 240, 255, 255))
        if self.tries_left <= 0:
            self._got_away()
            return
        self._offer(f"Missed! The {self.called} slipped out of the net.")

    def _got_away(self):
        """Every swing missed: the fish swims off, and - as after running away
        - the message stands on its own while the scene sees itself out."""
        self.settled = True
        self.fleeing = True
        self.leaving_in = self.AWAY_SECONDS
        self._ask(f"Oh no! The {self.called} got away!", (), lambda choice: None)

    def _ran(self):
        """Given up on. The message says so and the scene then sees itself
        out: the player has already said what they wanted twice, and a third
        button that only agrees with them is a button that does nothing.

        No options on the box, so it reads as a parting line rather than a
        question. A key or a click only hurries it along - the message stays
        up through the fade either way, instead of blinking off first."""
        self.settled = True
        self.fish_list.clear()
        self.leaving_in = self.AWAY_SECONDS
        self._ask("You got away safely!", (), lambda choice: None)

    def _leave(self, caught):
        """Down to black, and then the island takes the window back."""
        self.leaving_in = 0.0
        self.fade.to_black(lambda: self.island_scene.came_back(caught))

    def _draw_net(self):
        """The swing, a drawing at a time, its head coming down over the
        fish from above - or, once the fish is in it, the last drawing held
        there. One size for every drawing, so it does not pulse as it goes."""
        if not self.net or not (self.swing_for > 0 or self.netted):
            return
        through = 1.0 - self.swing_for / self.SWING_SECONDS if self.swing_for > 0 else 1.0
        frame = self.net[min(int(through * len(self.net)), len(self.net) - 1)]
        fish = self.fish_sprite
        zoom = fish.width * self.NET_OVER_FISH / self.net[-1].head_width
        drop = (1.0 - through) * fish.height * self.NET_DROP
        texture = frame.texture
        arcade.draw_texture_rect(
            texture,
            arcade.XYWH(fish.center_x - frame.head[0] * zoom,
                        fish.center_y + drop - frame.head[1] * zoom,
                        texture.width * zoom, texture.height * zoom),
            pixelated=True)

    # -- the arcade view ------------------------------------------------------
    def on_show_view(self):
        """Every encounter opens the same way: from black, with the fish
        being announced - once. on_show_view runs again on the way back from
        the pause overlay's Settings and Guide screens, which must not
        announce the fish a second time or bring back one already caught.

        The track is picked up rather than started: the island put it on as
        the screen was closing. The menus' track is stopped, because Settings
        and Guide leave it running behind them."""
        arcade.set_background_color(arcade.color.SKY_BLUE)
        get_island_music().stop()
        self.music.start()
        get_click_sound().load()
        if not self.opened:
            self.opened = True
            self.fade.from_black()
            self._opening()

    def on_hide_view(self):
        """The track belongs to the encounter: it runs from meeting the fish
        to landing it or letting it go, and no further."""
        self.music.stop()
        self.controls.clear()

    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            if self.backdrop:
                self.backdrop.draw()
            else:
                draw_gradient_sky()
                draw_sun()
                draw_cloud(220, 540)
                draw_dithered_ground()
                arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0,
                                                  self.PAINTED_WATER_TOP,
                                                  (60, 120, 170, 180))
            self.fish_list.draw()
            self._draw_net()
            self.character.draw_shadow()
            self.characters.draw(pixelated=True)
            self.particles.draw()

            draw_location_title(ISLAND_TITLE)
            draw_key_hints(self.FOOTER)
            if self.dialogue:
                self.dialogue.draw()
            self.fade.draw()
            self.pause.draw()

    def on_update(self, dt):
        self.music.keep_going(dt)
        if self.pause.active:
            return
        self.elapsed += dt
        if self.dialogue:
            self.dialogue.update(dt)
        if self.leaving_in > 0:
            self.leaving_in -= dt
            if self.leaving_in <= 0:
                self._leave(caught=False)
        if self.swing_for > 0:
            self.swing_for -= dt
            if self.swing_for <= 0:
                self.swing_for = 0.0
                self._landed()
        self.dodge_for = max(self.dodge_for - dt, 0.0)
        self.fade.update(dt)
        self.character.update_animation(dt)
        self.particles.update(dt)
        # The fish rides up and down where it sits. Two sprites stood
        # perfectly still facing each other is a screenshot, not a scene.
        # Out of a net that missed it hops, and after the last miss it swims
        # off the edge of the picture.
        hop = 0.0
        if self.dodge_for > 0:
            hop = math.sin(math.pi * (1 - self.dodge_for / self.DODGE_SECONDS)) * self.DODGE_HEIGHT
        self.fish_sprite.center_y = (self.FISH_SPOT[1]
                                     + math.sin(self.elapsed * self.BOB_SPEED)
                                     * self.BOB_HEIGHT + hop)
        if self.fleeing:
            self.fish_sprite.center_x += self.FLEE_SPEED * dt
        if self.shine and self.fish_list:
            self.fish_sprite.texture = self.shine[FishArt.shine_frame(self.elapsed)]

    # -- input ----------------------------------------------------------------
    def on_mouse_motion(self, x, y, dx, dy):
        if self.pause.on_mouse_motion(x, y, dx, dy):
            return
        if self.dialogue:
            self.dialogue.on_mouse_motion(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.pause.on_mouse_press(x, y, button, modifiers):
            return
        # Nothing here but the conversation, and nothing at all once the
        # answer is in and the screen is on its way down.
        if self.leaving_in > 0:
            self._leave(caught=False)
        elif self.dialogue and not self.fade.busy:
            self.dialogue.on_mouse_press(x, y, button)

    def on_key_press(self, key, modifiers):
        if self.pause.on_key_press(key, modifiers):
            return
        if self.leaving_in > 0:
            self._leave(caught=False)
        elif self.dialogue and not self.fade.busy:
            if key in DialogueBox.TAKE_KEYS and not self.dialogue.finished:
                # A press while the line is still arriving reveals it rather
                # than answering, so nothing unread is decided by accident.
                self.dialogue.skip()
            else:
                self.dialogue.on_key_press(key)
