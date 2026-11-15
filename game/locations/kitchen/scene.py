"""
Main kitchen scene
"""

import math
from dataclasses import replace

import arcade

from dev.collider_editor import ColliderEditor
from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.navigation import open_title
from game.app.session import GameState
from game.gameplay import GameplayScene
from game.locations.kitchen import art, layout, sounds, story
from game.locations.kitchen import events as ev
from game.locations.kitchen import progress as pr
from game.locations.kitchen.backdrop import get_kitchen_backdrop
from game.locations.kitchen.banner import DishBanner
from game.locations.kitchen.camera import WorldCamera
from game.locations.kitchen.character import KitchenCharacter
from game.locations.kitchen.depth import get_depth_pieces
from game.locations.kitchen.events import KitchenEvents
from game.locations.kitchen.feast import FeastSequence, Tray
from game.locations.kitchen.fx import KitchenFX, presets
from game.locations.kitchen.geometry import flip_points, foot_box
from game.locations.kitchen.hud import DISH_ICONS, KitchenHud
from game.locations.kitchen.panel import PANEL_AREA, PanelView, draw_label
from game.locations.kitchen.parents import Family
from game.locations.kitchen.post import PostProcessor
from game.locations.kitchen.presenter import Presenter
from game.locations.kitchen.scorecard import Scorecard
from game.locations.kitchen.scoring import DISHES, StepResult
from game.locations.kitchen.stations.counter import CounterStation, nigiri_platter
from game.locations.kitchen.stations.fried_rice import FriedRiceStation
from game.locations.kitchen.stations.gyudon import GyudonStation
from game.locations.kitchen.stations.hangiri import HangiriStation, draw_rice, rice_ready_icon
from game.locations.kitchen.stations.kama import KamaStation
from game.shared.dialogue.box import DialogueBox
from game.shared.interaction import HoldPrompt
from game.shared.journal.documents import MENU, DocumentPopup
from game.shared.player.art import get_character_art
from game.shared.player.character import direction_from_vector
from game.shared.player.controls import CHECKLIST, JUMP
from game.shared.widgets.hints import draw_key_hints
from game.shared.widgets.menu import draw_readable_text
from game.shared.widgets.sparkle import draw_sparkle
from game.shared.world.collision import PROP, ColliderLayer

# A thin wisp of steam off a hot dish waiting at the pass.
PASS_STEAM = replace(presets.STEAM, speed=(12, 28), jitter=5, opacity=0.45)


class KitchenScene(GameplayScene):
    """Scene 4: the restaurant kitchen on the evening of the family dinner."""

    FOOTER = ("WASD walk - Hold SHIFT to run - Hold E use station - TAB checklist - "
              "SPACE hop - F1 floor mask - "
              "F4 edit props - F5 effects - F6 shaders - F7/F8 demo keys - ESCAPE pause")

    # Behind the letterboxed canvas, and the whole floor if the picture is
    # missing.
    FLOOR = (46, 30, 20)
    # Where the boots may go when there is no picture to read a floor from
    # (left, bottom, right, top; y UP).
    FALLBACK_AREA = (120, 160, 1640, 680)

    MASK_KEY = arcade.key.F1
    EDITOR_KEY = arcade.key.F4

    # How close the boots must be to a stand spot for its Hold E prompt.
    STATION_RANGE = 60
    # How close to the entrance landing (layout.ENTRANCE_OUTSIDE) to be offered
    # "Hold E to go outside", back to Scene 1's front door.
    EXIT_RANGE = 90
    # How dark the room gets behind an open panel (0-255).
    DARKEN = 140
    # How blurred the room gets behind an open panel (0-1, with shaders).
    PANEL_BLUR = 0.85

    # Which station opens at each spot.
    STATIONS = {"kama": KamaStation, "hangiri": HangiriStation, "counter": CounterStation,
                "stove_gyudon": GyudonStation, "stove_fried": FriedRiceStation}

    # For starting part-way through: the stations finished (with three stars)
    # before each stage.
    STAGE_SHORTCUTS = {
        "kama": (),
        "hangiri": ("kama",),
        "dishes": ("kama", "hangiri"),
        "serve": ("kama", "hangiri", "counter", "stove_gyudon", "stove_fried"),
        "feast": ("kama", "hangiri", "counter", "stove_gyudon", "stove_fried"),
    }
    # Walking speed with the tray held up.
    CARRY_SPEED = 0.8

    # F1 debug inks
    PIECE_INK = (110, 170, 255)
    FRONT_INK = (255, 70, 230)
    ANCHOR_INK = (255, 214, 96)
    STAND_INK = (255, 255, 255)
    SPOT_INK = (120, 230, 160)
    FEET_INK = (90, 240, 255)
    GLOW = (255, 220, 130)

    def __init__(self, state: GameState = None, spawn=None, facing="north-east"):
        super().__init__(state)
        self.backdrop = get_kitchen_backdrop()
        self.depth_pieces = get_depth_pieces(self.backdrop)

        # Small props on top of the outline: boxes that block, and "walkable"
        # boxes that open ground back up. Edited in game with F4 and saved
        # to assets/data/kitchen_obstacles.json (CTRL+S).
        self.obstacles = ColliderLayer.load(layout.OBSTACLES_JSON)
        self.editor = ColliderEditor(self.obstacles, default_kind=PROP)
        self.mask_overlay = None
        self.show_mask = False

        art = get_character_art(self.state.character)
        start = spawn or layout.ENTRANCE_INSIDE
        self.character = KitchenCharacter(art, *start, facing=facing)
        self.characters = arcade.SpriteList()
        self.characters.append(self.character)
        self.character.place_feet(*start)
        self.character.update_animation(0.0)

        # The evening's progress, and the ingredients in the shared inventory.
        # Nothing is topped up here: the ingredients come from the islands
        # (the developer launcher fills the pantry itself).
        self.progress = pr.KitchenProgress()
        self.pantry = pr.Pantry(self.state)
        self.hud = KitchenHud()
        self.banner = DishBanner()
        self.document = None    # the Tab checklist, while open

        # Stations: what opens where, and the panel open now.
        self.events = KitchenEvents()
        self.world_camera = WorldCamera(self.window)
        self.panel = None
        self.panel_view = PanelView()
        self.prompts = {name: HoldPrompt(label=f"Hold E - {station.title}")
                        for name, station in self.STATIONS.items()}
        self.exit_prompt = HoldPrompt(label="Hold E to go outside")
        self._leaving = False
        self._leave_tries = 0   # times the parents have called the player back
        self.presenter = Presenter(self)
        self.toast = None       # [message, seconds left]

        # Mum and Dad at the table: they react to the event bus, and give a
        # hint when E is held near them.
        self.family = Family(self.events)
        self.talk_prompt = HoldPrompt(label="Hold E - Talk")
        self.dialogue = None    # the hint being read, while open

        # Serving: the tray carried from the pass, the meal, the scorecard.
        self.carrying = None    # the Tray, while held
        self.feast = None       # the FeastSequence, once served (kept after)
        self.scorecard = None
        self.pickup_prompt = HoldPrompt(label="Hold E - Pick up the feast")
        self.serve_prompt = HoldPrompt(label="Hold E - Serve")

        # Effects: particles over the room and over panels, shake, freeze.
        # The screen camera only ever shakes; it carries panels and banners.
        self.fx = KitchenFX()
        self.post = PostProcessor(self.window)
        self.screen_camera = WorldCamera(self.window)
        self._mote_timer = 0.0
        self._rice_steam = 0.0
        self._pass_sparkle = 0.0
        self._pass_steam = 0.0
        self.music = None
        self._duck = 1.0     # music level now, 1 = full, eased down in panels
        self.events.subscribe(ev.STEP_FINISHED, self._on_step_finished)
        self.events.subscribe(ev.DISH_COMPLETED, self._on_dish_completed)
        self.events.subscribe(ev.RICE_READY, self._on_rice_ready)
        self.events.subscribe(ev.RICE_COOKED, self._on_rice_cooked)
        self.events.subscribe(ev.SAUCE_POURED, self._on_sauce_poured)
        self.events.subscribe(ev.LID_LIFTED_EARLY, self._on_lid_lifted_early)

    # ======================================================================
    # Lifecycle
    # ======================================================================
    def on_show_view(self):
        # Also runs on every return from the pause overlay's Settings and
        # Guide screens, so it only sets things that are safe to repeat.
        arcade.set_background_color(self.FLOOR)
        # The kitchen's own track, picking up where it stopped.
        sounds.quiet_other_music()
        self.music = sounds.music()
        self.music.start()

    def on_hide_view(self):
        """Stop the music, a station's looping sounds and drop held keys, so
        nothing is still boiling or walking when the view comes back."""
        if self.music is not None:
            self.music.stop()
        if self.panel is not None:
            self.panel.silence()
        self.controls.clear()

    # ======================================================================
    # Where the boots may go
    # ======================================================================
    def _standable(self, x, y):
        if self.family.blocks(x, y):
            return False
        # Drawn boxes outrank the floor outline in both directions, as in the
        # restaurant: a walkable box opens ground and any other box closes it.
        if self.obstacles.opens(x, y):
            return True
        if self.obstacles.blocks(x, y):
            return False
        if self.backdrop is not None:
            return self.backdrop.is_land(x, y)
        left, bottom, right, top = self.FALLBACK_AREA
        return left <= x <= right and bottom <= y <= top

    def can_stand(self, x, y):
        """Whether the whole foot box fits at this Arcade point."""
        return all(self._standable(px, py) for px, py in foot_box(
            x, y, layout.FOOT_HALF_WIDTH, layout.FOOT_AHEAD, layout.FOOT_BEHIND))

    # ======================================================================
    # Stations
    # ======================================================================
    def available_stations(self):
        """Spots the cooking order allows right now, in room order."""
        allowed = self.progress.available_stations()
        return [name for name in layout.STATION_ANCHORS
                if name in allowed and name in self.STATIONS]

    def next_station(self):
        available = self.available_stations()
        return available[0] if available else None

    def open_station(self, name):
        """Turn to the station, zoom in on it and open its panel."""
        self.controls.clear()
        for prompt in self.prompts.values():
            prompt.reset()
            prompt.in_range = False
        feet_x, feet_y = self.character.feet
        anchor_x, anchor_y = layout.STATION_ANCHORS[name]
        self.character.face(direction_from_vector(anchor_x - feet_x, anchor_y - feet_y,
                                                  self.character.art.directions,
                                                  self.character.facing))
        self.world_camera.target = (anchor_x, anchor_y)
        self.panel = self.STATIONS[name](name, self.events, self.state, PANEL_AREA)
        self.panel.context.fx = self.fx
        self.panel.context.post = self.post

    def _close_panel(self):
        station, results = self.panel.station_id, self.panel.results
        self.panel.silence()
        self.panel = None
        self.world_camera.amount = 0.0
        self.controls.clear()
        self.finish_station(station, results)

    def finish_station(self, station, results, quiet=False):
        """Record a finished station, use up its ingredients, celebrate, and
        move the evening on. `quiet` skips the banner."""
        stage_before = self.progress.stage
        self.progress.complete_station(station, results)
        self.pantry.consume(station)
        dish = pr.DISH_OF_STATION.get(station)
        if dish is not None:
            stars = self.progress.dish_stars(dish)
            self.events.emit(ev.DISH_COMPLETED, dish=dish, stars=stars)
            if not quiet:
                self.banner.show(self._dish_icon(dish), pr.DISH_NAMES[dish], stars)
        elif station == "hangiri":
            self.events.emit(ev.RICE_READY)
            if not quiet:
                self.banner.show(rice_ready_icon(), "Rice", suffix="ready!")
        if self.progress.stage != stage_before:
            self.events.emit(ev.STAGE_CHANGED, stage=self.progress.stage)

    @staticmethod
    def _dish_icon(dish):
        """The finished dish for its banner: the nigiri as a whole platter."""
        if dish == "nigiri":
            return nigiri_platter()
        return art.prop_texture(DISH_ICONS[dish], 140)

    def skip_to_stage(self, name):
        """Start part-way through the evening, with three stars (and the
        badges) for every station skipped. "feast" also hands the player the
        tray at the table, ready to serve."""
        for station in self.STAGE_SHORTCUTS[name]:
            if not self.progress.is_done(station):
                skipped = [StepResult(station, step, 3, True, {"presenter": True})
                           for step in pr.STATION_STEPS[station]]
                self.finish_station(station, skipped, quiet=True)
        if name == "feast" and self.carrying is None:
            self._pick_up_tray()
            self.character.place_feet(*layout.SERVE_STAND)

    def _update_station_prompts(self, dt):
        """Offer the nearest open station, and open it once E is held long
        enough. At the entrance, offer the way back outside instead; at the
        table, away from any station, a chat with the parents."""
        feet_x, feet_y = self.character.feet
        out_x, out_y = layout.ENTRANCE_OUTSIDE
        at_exit = math.hypot(feet_x - out_x, feet_y - out_y) <= self.EXIT_RANGE
        if self.exit_prompt.update(dt, at_exit, self.controls.interact_seconds):
            if self.progress.cooking_started:
                self._called_back()
            else:
                self._go_outside()
            return
        nearest, best = None, self.STATION_RANGE
        for name in self.available_stations():
            stand_x, stand_y = layout.STAND_SPOTS[name]
            distance = math.hypot(feet_x - stand_x, feet_y - stand_y)
            if distance <= best:
                nearest, best = name, distance
        for name, prompt in self.prompts.items():
            if prompt.update(dt, name == nearest, self.controls.interact_seconds):
                self.open_station(name)
                return
        pass_x, pass_y = layout.PASS_STAND
        at_pass = (self.progress.stage == pr.SERVE and not self.progress.tray_taken
                   and math.hypot(feet_x - pass_x, feet_y - pass_y) <= self.STATION_RANGE)
        if self.pickup_prompt.update(dt, at_pass, self.controls.interact_seconds):
            self._pick_up_tray()
            return
        serve_x, serve_y = layout.SERVE_STAND
        at_table = (self.carrying is not None
                    and math.hypot(feet_x - serve_x, feet_y - serve_y) <= self.STATION_RANGE)
        if self.serve_prompt.update(dt, at_table, self.controls.interact_seconds):
            self._serve()
            return
        talking = (nearest is None and not at_pass and not at_table
                   and self.family.in_reach(feet_x, feet_y))
        if self.talk_prompt.update(dt, talking, self.controls.interact_seconds):
            self._talk()

    def _pick_up_tray(self):
        """The three dishes onto a tray, held up over the player's head."""
        self.controls.clear()
        self.pickup_prompt.reset()
        self.carrying = Tray()
        self.progress.tray_taken = True
        self.character.WALK_SPEED = KitchenCharacter.WALK_SPEED * self.CARRY_SPEED
        sounds.play("plate_place")

    def _serve(self):
        """Hold E at the table with the tray: the feast plays by itself."""
        self.controls.clear()
        self.serve_prompt.reset()
        self.feast = FeastSequence(self)

    def finish_evening(self):
        """The end of the game: back to the title. There is no replaying the
        kitchen on its own; a new game starts from the beginning."""
        open_title(self)

    def _talk(self):
        """A hint from the table for where the evening has got to."""
        missing = [dish for dish in DISHES if not self.progress.dish_done(dish)]
        line = story.hint(self.progress.stage, missing)
        if line is None:
            return
        speaker, text = line
        self.controls.clear()
        self.talk_prompt.reset()
        self.dialogue = DialogueBox(story.say(text, self.state), (), self._end_talk,
                                    speaker=speaker, voice=self.family.by_name[speaker].voice)

    def _advance_talk(self):
        """Show the rest of the line first, then close it."""
        if not self.dialogue.finished:
            self.dialogue.skip()
        else:
            self._end_talk()

    def _end_talk(self, _answer=None):
        self.dialogue = None
        self.controls.clear()

    def show_toast(self, message, seconds=1.6):
        self.toast = [message, seconds]

    # -- effects that answer events -------------------------------------------
    def _on_step_finished(self, station, step, result):
        """Glints round the result card; a Perfect also lands with a tiny
        freeze and a shake."""
        left, bottom, right, top = PANEL_AREA
        x, y = (left + right) / 2, (bottom + top) / 2 + 30
        if result.perfect:
            self.fx.screen.burst(presets.GLINTS, x, y, count=12)
            self.fx.freeze(0.05)
            self.fx.shake_screen(6)
            self.post.flash(0.5, 0.35)
        else:
            self.fx.screen.burst(presets.STEAM, x, y - 40, count=6)

    def _on_dish_completed(self, dish, stars):
        x, y = SCREEN_WIDTH / 2, self.banner.ICON_Y
        self.fx.screen.burst(presets.PETALS, x, y)
        self.fx.screen.burst(presets.HEARTS, x, y, count=2 + 2 * stars)
        self.fx.screen.burst(presets.GLINTS, x, y, count=10)

    def _on_rice_ready(self):
        x, y = SCREEN_WIDTH / 2, self.banner.ICON_Y
        self.fx.screen.burst(presets.STEAM, x, y - 30, count=12)
        self.fx.screen.burst(presets.GLINTS, x, y, count=10)

    def _on_rice_cooked(self, station):
        self.post.flash(0.6, 0.4)

    def _on_sauce_poured(self, station):
        self.post.flash(0.5, 0.3)

    def _on_lid_lifted_early(self, station):
        self.show_toast("A little hard in the middle...", 2.0)

    def _emit_rice_steam(self, dt):
        """Cooked rice keeps steaming: in the kama until it goes into the
        hangiri, then in the hangiri while the dishes are being cooked."""
        if self.progress.rice_ready:
            if self.progress.stage != pr.DISHES:
                return
            x, y, _half_w, half_h = layout.HANGIRI_OPENING
            y += half_h * 0.3 - layout.HANGIRI_RICE_DEPTH
        elif self.progress.is_done("kama"):
            x, y = layout.STATION_ANCHORS["kama"]
            y += 30
        else:
            return
        self._rice_steam += dt
        if self._rice_steam >= 0.35:
            self._rice_steam = 0.0
            self.fx.world.burst(presets.STEAM, x, y, count=1)

    def _draw_map_rice(self):
        """The seasoned rice in the hangiri on the map, once it is ready: in
        chunky 3 px pixels, like the painting round it."""
        if self.progress.rice_ready:
            draw_rice(*layout.HANGIRI_OPENING, layout.HANGIRI_RICE_DEPTH, pixel=3)

    def _draw_pass_dishes(self):
        """Finished dishes wait at the pass on the map until they are served."""
        if self.progress.tray_taken:
            return
        if self.progress.dish_done("nigiri"):
            platter = nigiri_platter()
            x, y = layout.PASS_DISHES["nigiri"]
            scale = layout.PASS_PLATTER_WIDTH / platter.width
            width, height = platter.width * scale, platter.height * scale
            # A soft shadow under the board, so it sits on the counter
            # instead of floating above it.
            arcade.draw_ellipse_filled(x, y - height / 2 + 4, width, 10, (30, 18, 10, 110))
            arcade.draw_texture_rect(platter, arcade.XYWH(x, y, width, height),
                                     pixelated=True)
        if self.progress.dish_done("fried_rice"):
            # Behind the gyudon, so drawn first.
            plate = art.prop_texture(DISH_ICONS["fried_rice"], layout.PASS_PLATE_HEIGHT)
            x, y = layout.PASS_DISHES["fried_rice"]
            arcade.draw_ellipse_filled(x, y - plate.height / 2 + 4, plate.width * 0.8, 8,
                                       (30, 18, 10, 110))
            arcade.draw_texture_rect(plate, arcade.XYWH(x, y, plate.width, plate.height),
                                     pixelated=True)
        if self.progress.dish_done("gyudon"):
            bowl = art.prop_texture(DISH_ICONS["gyudon"], layout.PASS_BOWL_HEIGHT)
            x, y = layout.PASS_DISHES["gyudon"]
            arcade.draw_ellipse_filled(x, y - bowl.height / 2 + 4, bowl.width * 0.8, 9,
                                       (30, 18, 10, 110))
            arcade.draw_texture_rect(bowl, arcade.XYWH(x, y, bowl.width, bowl.height),
                                     pixelated=True)

    def _animate_pass(self, dt):
        """The dishes waiting at the pass: a slow glint on the nigiri (sushi
        is served cool, so no steam) and thin wisps of steam off the gyudon
        and the fried rice."""
        if self.progress.tray_taken:
            return
        self._pass_sparkle += dt
        if self._pass_sparkle >= 1.2:
            self._pass_sparkle = 0.0
            if self.progress.dish_done("nigiri"):
                x, y = layout.PASS_DISHES["nigiri"]
                self.fx.world.burst(presets.GLINTS, x, y + 10, count=1)
        self._pass_steam += dt
        if self._pass_steam >= 0.45:
            self._pass_steam = 0.0
            for dish, height in (("gyudon", layout.PASS_BOWL_HEIGHT),
                                 ("fried_rice", layout.PASS_PLATE_HEIGHT)):
                if self.progress.dish_done(dish):
                    x, y = layout.PASS_DISHES[dish]
                    self.fx.world.burst(PASS_STEAM, x, y + height / 3, count=1)

    def _emit_station_motes(self, dt):
        """Dust drifting up round every station still to do."""
        self._mote_timer += dt
        if self._mote_timer < 0.3:
            return
        self._mote_timer = 0.0
        for name in self.available_stations():
            x, y = layout.STAND_SPOTS[name]
            self.fx.world.burst(presets.DUST_MOTES, x, y + 10)

    # ======================================================================
    # Input
    # ======================================================================
    def on_key_press(self, key, modifiers):
        # The checklist, while open, takes every key. ESCAPE always closes it;
        # TAB, I, ENTER or E close it once it has unfolded.
        if self.document is not None:
            closing_keys = (arcade.key.TAB, arcade.key.I, arcade.key.ENTER,
                            arcade.key.RETURN, arcade.key.E)
            if key == arcade.key.ESCAPE or (self.document.can_dismiss and key in closing_keys):
                self.document = None
                self.controls.clear()
            return
        # A hint from the table: E, ENTER or SPACE shows the rest of the line,
        # then closes it; ESCAPE closes it at once.
        if self.dialogue is not None:
            if key == arcade.key.ESCAPE:
                self._end_talk()
            elif key in (arcade.key.E, arcade.key.ENTER, arcade.key.RETURN, arcade.key.SPACE):
                self._advance_talk()
            return
        # The feast plays by itself: only pause and the presenter keys reach
        # it. The scorecard takes the keyboard for its buttons.
        if self.feast is not None and not self.feast.done:
            if not self.pause.on_key_press(key, modifiers):
                self.presenter.on_key_press(key)
            return
        if self.scorecard is not None:
            if self.pause.on_key_press(key, modifiers) or self.presenter.on_key_press(key):
                return
            self.scorecard.on_key_press(key)
            return
        # An open panel takes the keyboard, except ESCAPE (pause) and the
        # presenter keys.
        if self.panel is not None:
            if self.pause.on_key_press(key, modifiers):
                return
            if self.presenter.on_key_press(key):
                return
            self.panel.on_key_press(key, modifiers)
            return
        # The editor's toggle comes first so it can close itself. While open,
        # the editor owns the keyboard ahead of the pause overlay (ESCAPE
        # closes it), as in the restaurant.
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
        if self.presenter.on_key_press(key):
            return
        action = self.controls.on_key_press(key)
        if action == JUMP:
            self.character.jump()
        elif action == CHECKLIST and self.state.has_menu:
            self.controls.clear()
            self.document = DocumentPopup(MENU, self.state)

    def on_key_release(self, key, modifiers):
        super().on_key_release(key, modifiers)
        if self.panel is not None and not self.pause.active:
            self.panel.on_key_release(key, modifiers)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.editor.active or self.pause.on_mouse_motion(x, y, dx, dy):
            return
        if self.scorecard is not None:
            self.scorecard.on_mouse_motion(x, y)
        if self.panel is not None:
            self.panel.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.document is not None:
            if button == arcade.MOUSE_BUTTON_RIGHT or self.document.can_dismiss:
                self.document = None
                self.controls.clear()
            return
        if self.dialogue is not None:
            if button == arcade.MOUSE_BUTTON_RIGHT:
                self._end_talk()
            else:
                self._advance_talk()
            return
        if self.editor.on_mouse_press(x, y, button, modifiers):
            return
        if self.pause.on_mouse_press(x, y, button, modifiers):
            return
        if self.scorecard is not None:
            self.scorecard.on_mouse_press(x, y, button)
            return
        if self.panel is not None:
            self.panel.on_mouse_press(x, y, button, modifiers)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.editor.on_mouse_drag(x, y, dx, dy, buttons, modifiers):
            return
        if self.panel is not None and not self.pause.active:
            self.panel.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.editor.on_mouse_release(x, y, button, modifiers):
            return
        if self.panel is not None and not self.pause.active:
            self.panel.on_mouse_release(x, y, button, modifiers)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.panel is not None and not self.pause.active:
            self.panel.on_mouse_scroll(x, y, scroll_x, scroll_y)

    def _ensure_mask_overlay(self):
        """The red tint over the blocked floor, built the first time it is
        wanted."""
        if self.backdrop is not None and self.mask_overlay is None:
            self.mask_overlay = self.backdrop.blocked_overlay()

    def _toggle_mask(self):
        self._ensure_mask_overlay()
        self.show_mask = not self.show_mask

    # ======================================================================
    # The frame
    # ======================================================================
    def _duck_music(self, dt):
        """Ease the music down while a station panel is open, and back up
        when it closes."""
        target = sounds.PANEL_DUCK if self.panel is not None else 1.0
        step = dt / sounds.DUCK_SECONDS * (1.0 - sounds.PANEL_DUCK)
        self._duck += max(-step, min(step, target - self._duck))
        sounds.set_music_level(self.music, self._duck)

    def on_update(self, dt):
        if self.music is not None:
            self.music.keep_going(dt)
            self._duck_music(dt)
        # Frozen while paused, and while the editor is up: a box being dragged
        # should not also be walked away from.
        if self.pause.active or self.editor.active:
            if self.panel is not None:
                self.panel.silence()
            return
        self.elapsed += dt
        self.controls.update(dt)
        if self.toast is not None:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast = None
        self.banner.update(dt)
        self.hud.update(dt, self.progress.objective(), self.state.inventory)
        game_dt = self.fx.update(dt)     # 0 during a hit freeze
        self.post.update(dt)
        busy = (self.panel is not None or self.dialogue is not None
                or self.document is not None or self.feast is not None)
        self.family.update(dt, self.panel is not None, busy)

        if self.document is not None:
            self.document.update(dt)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return

        if self.dialogue is not None:
            self.dialogue.update(dt)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            return

        if self.panel is not None:
            # The player waits at the station while its panel is open.
            self.panel.update(game_dt)
            self.panel_view.update(self.panel)
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            if self.panel.closed:
                self._close_panel()
            return

        if self.feast is not None:
            # The meal, then the scorecard: the player waits at the table.
            self.character.walk(0, 0, dt)
            self.character.update_animation(dt)
            if not self.feast.done:
                self.feast.update(dt)
                if self.feast.done:
                    self.progress.show_scorecard()
                    self.scorecard = Scorecard(self)
            elif self.scorecard is not None:
                self.scorecard.update(dt)
            return

        if self.carrying is not None:
            feet_x, feet_y = self.character.feet
            self.carrying.update(dt, self.fx, feet_x, feet_y + self.character.height)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self.can_stand,
                            running=self.controls.running)
        self.character.update_animation(dt)
        self._update_station_prompts(dt)
        self._emit_station_motes(dt)
        self._emit_rice_steam(dt)
        self._animate_pass(dt)

    def pieces_hiding_player(self):
        """The furniture pieces the player is standing behind right now."""
        feet_x, feet_y = self.character.feet
        return [piece for piece in self.depth_pieces if piece.hides(feet_x, feet_y)]

    def on_draw(self):
        self.clear()
        camera = self.world_camera
        if self.panel is not None:
            camera.zoom_in, camera.amount = camera.ZOOM_IN, self.panel.zoom_amount
        elif self.feast is not None:
            camera.target, camera.zoom_in = self.feast.camera
            camera.amount = 1.0
        else:
            camera.amount = 0.0
        self.world_camera.offset = self.screen_camera.offset = self.fx.offset
        self._set_shader_inputs()
        post = self.post
        if self.fx.enabled and post.active:
            # The room into an image; graded and glowing (and blurred behind
            # a panel) into the frame; panels on top; then the frame onto
            # the screen through the heat shimmer.
            post.world_fbo.clear(color=(*self.FLOOR, 255))
            with self.world_camera.activate(post.world_fbo):
                self._draw_room()
            post.make_small_copy()
            post.frame_fbo.clear(color=(0, 0, 0, 255))
            with post.frame_fbo.activate():
                post.draw_world()
            with self.world_camera.activate(post.frame_fbo):
                self._draw_room_overlays()
            with self.screen_camera.activate(post.frame_fbo):
                self._draw_screen_layer()
            with self.window.canvas_camera.activate():
                post.draw_final()
        else:
            with self.world_camera.activate():
                self._draw_room()
            if self.fx.enabled:
                with self.window.canvas_camera.activate():
                    post.draw_stand_ins()
            with self.world_camera.activate():
                self._draw_room_overlays()
            with self.screen_camera.activate():
                self._draw_screen_layer()

        # The HUD, menus and messages: on top, never shaken or shaded.
        with self.window.canvas_camera.activate():
            if self.panel is None and self.feast is None:
                self.hud.draw(self.progress)
            draw_key_hints(self.FOOTER)
            if self.document is not None:
                self.document.draw()
            if self.dialogue is not None:
                self.dialogue.draw()
            self._draw_toast()
            self.editor.draw()
            self.pause.draw()

    def _draw_room(self):
        """The room itself: what the camera zooms, and the shaders shade."""
        if self.backdrop is not None:
            self.backdrop.draw(self.elapsed)
        else:
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, self.FLOOR)
        self._draw_map_rice()
        self._draw_pass_dishes()
        self._draw_table_dishes()
        if self.panel is None and self.feast is None:
            self._draw_station_glows()
            self._draw_furniture_over_glows()
        self._draw_player_and_furniture()
        self.fx.draw_world()

    def _draw_room_overlays(self):
        """Things pinned to the room that should stay sharp: prompts, debug."""
        if (self.show_mask or self.editor.active) and self.mask_overlay:
            self.mask_overlay.draw()
        if self.show_mask:
            self._draw_layout_debug()
        if self.feast is not None:
            self.feast.draw_world()
        self.family.draw_overlays()
        if self.panel is None and self.dialogue is None and self.feast is None:
            self._draw_station_prompts()

    def _draw_screen_layer(self):
        """The dimmed room behind a panel, the panel, banners and their effects."""
        if self.panel is not None:
            darkness = int(self.DARKEN * self.panel.zoom_amount)
            if darkness > 0:
                arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                                  (12, 8, 6, darkness))
            self.panel_view.draw(self.panel)
            self.family.draw_table_bubble(self.panel.context.area)
        if self.feast is not None:
            self.feast.draw_screen()
        if self.scorecard is not None:
            self.scorecard.draw()
        self.banner.draw()
        self.fx.draw_screen()

    def _set_shader_inputs(self):
        """Blur behind a panel, and where the heat shimmer goes this frame."""
        post = self.post
        post.blur = self.PANEL_BLUR * self.panel.zoom_amount if self.panel else 0.0
        if self.panel is None:
            post.heat = []
        else:
            post.heat = list(self.panel.context.heat)

    def _draw_player_and_furniture(self):
        """The player and the parents, back to front, each followed by every
        piece of furniture standing in front of them.

        A piece someone is in front of needs no drawing at all: it is already
        in the painted background, and they are drawn over it. A piece someone
        is behind is laid back down on top of them, back to front, so a nearer
        piece covers a farther one."""
        figures = [(self.character.feet, self._draw_player)]
        figures += [(parent.feet, parent.draw) for parent in self.family.parents]
        figures.sort(key=lambda figure: -figure[0][1])      # the farthest first
        for (feet_x, feet_y), draw in figures:
            draw()
            hiding = [piece for piece in self.depth_pieces if piece.hides(feet_x, feet_y)]
            for piece in hiding:
                piece.draw()
            if any(piece.name == "counter" for piece in hiding):
                self._draw_pass_dishes()    # still on the counter, in front of them
            if any(piece.name == "table" for piece in hiding):
                self._draw_table_dishes()   # still on the table, in front of them

    def _draw_player(self):
        self.character.draw_shadow()
        self.characters.draw(pixelated=True)
        if self.carrying is not None:
            feet_x, feet_y = self.character.feet
            self.carrying.draw(feet_x, feet_y + self.character.height)

    def _draw_table_dishes(self):
        if self.feast is not None:
            self.feast.draw_table()

    def _glow_spots(self):
        """(x, y, in reach) for every place there is something to do: the
        stations still to cook at, then the pass and the table when serving."""
        spots = [(*layout.STAND_SPOTS[name], self.prompts[name].in_range)
                 for name in self.available_stations()]
        if self.progress.stage == pr.SERVE and not self.progress.tray_taken:
            spots.append((*layout.PASS_STAND, self.pickup_prompt.in_range))
        if self.carrying is not None and self.feast is None:
            spots.append((*layout.SERVE_STAND, self.serve_prompt.in_range))
        return spots

    def _draw_station_glows(self):
        """A pulsing golden ring and a few sparkles on every station still to
        do; brighter on the one in reach."""
        pulse = 0.5 + 0.5 * math.sin(self.elapsed * 3.0)
        for x, y, near in self._glow_spots():
            alpha = int((120 if near else 60) + 70 * pulse)
            arcade.draw_ellipse_filled(x, y, 150, 54, (*self.GLOW, alpha // 3))
            arcade.draw_ellipse_outline(x, y, 150, 54, (*self.GLOW, alpha),
                                        4 if near else 3)
            if not self.fx.enabled:
                continue
            for index in range(3):
                angle = self.elapsed * 1.2 + index * math.tau / 3
                sparkle_x = x + math.cos(angle) * 72
                sparkle_y = y + math.sin(angle) * 26 + 10
                draw_sparkle(sparkle_x, sparkle_y, 6 + 3 * pulse,
                             (255, 240, 175, min(255, alpha + 40)))

    def _draw_furniture_over_glows(self):
        """Ensure furniture sitting on the floor (like the cutting counter)
        always masks any station floor rings behind it, so the ring stays
        behind the counter instead of popping onto the counter top."""
        if "counter" in self.available_stations():
            for piece in self.depth_pieces:
                if piece.name == "counter":
                    piece.draw()
                    self._draw_pass_dishes()
                    break

    def _draw_station_prompts(self):
        for name, prompt in self.prompts.items():
            x, y = layout.STATION_ANCHORS[name]
            prompt.draw(x, y + 100)
        out_x, out_y = layout.ENTRANCE_OUTSIDE
        self.exit_prompt.draw(out_x + 60, out_y + 180)
        self.talk_prompt.draw(*self.family.prompt_point)
        pass_x, pass_y = layout.PASS_ANCHOR
        self.pickup_prompt.draw(pass_x, pass_y + 110)
        table_x, table_y = layout.TABLE_CENTRE
        self.serve_prompt.draw(table_x, table_y + 150)

    def _called_back(self):
        """Once cooking has started there is no going out: a hungry parent
        calls the player back, with a different line each time."""
        self.controls.clear()
        self.exit_prompt.reset()
        speaker, line = story.leaving_line(self.progress.stage, self._leave_tries)
        self._leave_tries += 1
        self.family.by_name[speaker].show("hungry")
        self.family.say(speaker, story.say(line, self.state))

    def _go_outside(self):
        """Back out through the front door to Scene 1 (game.app.travel)."""
        if self._leaving:
            return
        self._leaving = True
        self.controls.clear()
        from game.app.travel import leave_kitchen
        leave_kitchen(self)

    def _draw_toast(self):
        if self.toast is None:
            return
        message, seconds = self.toast
        alpha = int(255 * min(1.0, seconds / 0.3))
        width = 30 + len(message) * 15
        middle_x, middle_y = SCREEN_WIDTH / 2, SCREEN_HEIGHT - 90
        arcade.draw_lrbt_rectangle_filled(middle_x - width / 2, middle_x + width / 2,
                                          middle_y - 26, middle_y + 26,
                                          (18, 26, 34, int(215 * alpha / 255)))
        draw_label(message, middle_x, middle_y, (240, 236, 224, alpha), 22)

    # -- F1: everything layout.py knows, over the art -------------------------
    def _draw_layout_debug(self):
        for outline, front in layout.DEPTH_PIECES.values():
            arcade.draw_polygon_outline(flip_points(outline), self.PIECE_INK, 2)
            arcade.draw_line_strip(sorted(flip_points(front)), self.FRONT_INK, 3)
        self.editor.draw_colliders(show_labels=False)

        for name, (anchor_x, anchor_y) in layout.STATION_ANCHORS.items():
            stand_x, stand_y = layout.STAND_SPOTS[name]
            arcade.draw_circle_outline(anchor_x, anchor_y, 14, self.ANCHOR_INK, 3)
            arcade.draw_line(anchor_x, anchor_y, stand_x, stand_y, self.ANCHOR_INK, 1)
            arcade.draw_circle_outline(stand_x, stand_y, self.STATION_RANGE,
                                       (*self.ANCHOR_INK, 90), 1)
            self._draw_cross(stand_x, stand_y, self.STAND_INK)
            draw_readable_text(name, anchor_x + 18, anchor_y + 6, self.ANCHOR_INK,
                               font_size=13)

        spots = {"outside": layout.ENTRANCE_OUTSIDE, "inside": layout.ENTRANCE_INSIDE,
                 "pass": layout.PASS_STAND, "serve": layout.SERVE_STAND,
                 **layout.PARENT_SEATS}
        for name, (x, y) in spots.items():
            self._draw_cross(x, y, self.SPOT_INK)
            draw_readable_text(name, x + 12, y + 6, self.SPOT_INK, font_size=13)
        arcade.draw_circle_outline(*layout.PASS_ANCHOR, 12, self.SPOT_INK, 2)
        for x, y in layout.DISH_SPOTS:
            arcade.draw_circle_outline(x, y, 9, self.SPOT_INK, 2)

        feet_x, feet_y = self.character.feet
        arcade.draw_lrbt_rectangle_outline(
            feet_x - layout.FOOT_HALF_WIDTH, feet_x + layout.FOOT_HALF_WIDTH,
            feet_y - layout.FOOT_AHEAD, feet_y + layout.FOOT_BEHIND, self.FEET_INK, 2)
        behind = ", ".join(piece.name for piece in self.pieces_hiding_player())
        draw_readable_text(f"feet {int(feet_x)}, {int(feet_y)}   behind: {behind or 'nothing'}",
                           24, SCREEN_HEIGHT - 40, self.FEET_INK, font_size=16)

    @staticmethod
    def _draw_cross(x, y, colour, size=9):
        arcade.draw_line(x - size, y, x + size, y, colour, 2)
        arcade.draw_line(x, y - size, x, y + size, colour, 2)
