"""Mum and Dad at the dining table.

They sit on the two cushions and breathe, and they react to what happens in
the kitchen by listening to the event bus: a note for a three-star step,
hearts for a finished dish, the kama temptations, a cough at charred beef, a
hungry look when nothing has happened for a while. No station knows they are
there.
"""

import math
import random

import arcade
from PIL import Image

from game.locations.kitchen import art, layout, sounds, story
from game.locations.kitchen import events as ev
from game.locations.kitchen.bubbles import Emote, SpeechBubble
from game.shared.dialogue.voice import get_voice
from game.shared.world.npc import NPC

ACTIONS = ("idle", "eat", "happy")      # the sheet's columns; its rows are frames A and B
FRAME_SECONDS = {"idle": 0.6, "eat": 0.25, "happy": 0.3}
PARENT_HEIGHT = 104                     # px, seated
STAND_IN_SIZE = (80, PARENT_HEIGHT)
TALK_REACH = 130                        # px from a parent, or the serve spot, to talk

_frames = {}


def parent_frames(who):
    """{action: [frame A, frame B]} for "mum" or "dad", cut from their 3 x 2
    sheet. Every cell is cropped to the same box (the one round all six
    pictures), so the body stays put from frame to frame and every frame
    sits on the same seat line. A black box while the sheet is missing."""
    if who not in _frames:
        name = f"{who}_sheet"
        if art.exists(name):
            sheet = Image.open(art.path(name)).convert("RGBA")
            cell_w, cell_h = sheet.width // 3, sheet.height // 2
            cells = {(col, row): sheet.crop((col * cell_w, row * cell_h,
                                             (col + 1) * cell_w, (row + 1) * cell_h))
                     for col in range(3) for row in range(2)}
            boxes = [box for box in (cell.getchannel("A").getbbox() for cell in cells.values())
                     if box]
            union = ((min(b[0] for b in boxes), min(b[1] for b in boxes),
                      max(b[2] for b in boxes), max(b[3] for b in boxes))
                     if boxes else (0, 0, cell_w, cell_h))
            scale = PARENT_HEIGHT / (union[3] - union[1])
            size = (max(1, round((union[2] - union[0]) * scale)), PARENT_HEIGHT)
            frames = {action: [arcade.Texture(cells[(col, row)].crop(union).resize(size, Image.NEAREST),
                                              hash=f"kitchen-{who}-{action}-{row}")
                               for row in range(2)]
                      for col, action in enumerate(ACTIONS)}
        else:
            art._report_missing(name)
            box = arcade.Texture(art.stand_in_image(name, STAND_IN_SIZE),
                                 hash=f"kitchen-{who}-stand-in")
            frames = {action: [box, box] for action in ACTIONS}
        _frames[who] = frames
    return _frames[who]


class Parent:
    """One parent on a cushion: the shared NPC for the footprint, the
    breathing and the reach, with the sheet's frames, an emote and a
    speech bubble on top."""

    def __init__(self, who, speaker):
        self.who = who
        self.name = speaker
        self.frames = parent_frames(who)
        x, y = layout.PARENT_SEATS[who]
        texture = self.frames["idle"][0]
        self.npc = NPC(x, y, speaker, voice=None, lines=(), texture=texture,
                       interact_radius=TALK_REACH, foot_width=texture.width * 0.7,
                       foot_behind=10, foot_ahead=16)
        self.pitch = story.VOICE_PITCHES[speaker]
        self._voice = None
        self.action, self.action_left = "idle", 0.0
        self.clock = random.uniform(0.0, 1.0)   # so the two do not breathe in step
        self.emote = None
        self.bubble = None

    @property
    def voice(self):
        if self._voice is None:
            self._voice = get_voice(self.pitch)
        return self._voice

    @property
    def feet(self):
        return self.npc.feet

    @property
    def head(self):
        """Just above the top of the head."""
        x, y = self.npc.feet
        return x, y + self.npc.texture.height + 8

    def blocks(self, x, y):
        return self.npc.blocks(x, y)

    def play(self, action, seconds):
        """Play an action's frames for a while, then go back to idle."""
        self.action, self.action_left = action, seconds

    def show(self, kind):
        self.emote = Emote(kind)

    def say(self, text, seconds=2.5):
        self.bubble = SpeechBubble(text, voice=self.voice, seconds=seconds)

    def update(self, dt):
        self.clock += dt
        if self.action != "idle":
            self.action_left -= dt
            if self.action_left <= 0:
                self.action = "idle"
        frame = int(self.clock / FRAME_SECONDS[self.action]) % 2
        self.npc.sprite.texture = self.frames[self.action][frame]
        self.npc.update(dt)         # the breathing bob
        for attribute in ("emote", "bubble"):
            shown = getattr(self, attribute)
            if shown is not None:
                shown.update(dt)
                if shown.done:
                    setattr(self, attribute, None)

    def draw(self):
        self.npc.sprites.draw(pixelated=True)

    def draw_over(self):
        """The emote over the head, and any speech bubble above that."""
        x, y = self.head
        if self.emote is not None:
            self.emote.draw(x, y)
        if self.bubble is not None:
            self.bubble.draw(x + 16, y + (52 if self.emote is not None else 4))


class Family:
    """Both parents, and how they react to the kitchen."""

    GREET_AFTER = 1.5           # seconds after arriving: a heart from each
    HUNGRY_AFTER = (30.0, 45.0)  # seconds with nothing happening, then a hungry look
    NOTE_CHANCE = 0.5           # a three-star step gets a note this often
    HAPPY_SECONDS = 1.2         # cheering at a finished dish

    def __init__(self, events):
        self.mum = Parent("mum", story.MUM)
        self.dad = Parent("dad", story.DAD)
        self.parents = (self.mum, self.dad)
        self.by_name = {story.MUM: self.mum, story.DAD: self.dad}
        self.table_bubble = None    # a line heard from the table while a panel is open
        self.panel_open = False
        self.greet_in = self.GREET_AFTER
        self.quiet = 0.0
        self.hungry_after = random.uniform(*self.HUNGRY_AFTER)
        for parent in self.parents:
            _ = parent.voice        # build the voices now rather than mid-line
        events.subscribe(ev.STEP_FINISHED, self._on_step_finished)
        events.subscribe(ev.STATION_CLOSED, self._on_progress)
        events.subscribe(ev.STAGE_CHANGED, self._on_progress)
        events.subscribe(ev.LID_BAIT, self._on_lid_bait)
        events.subscribe(ev.LID_LIFTED_EARLY, self._on_lid_lifted_early)
        events.subscribe(ev.BEEF_CHARRED, self._on_beef_charred)
        events.subscribe(ev.DISH_COMPLETED, self._on_dish_completed)

    # -- what they do ----------------------------------------------------------
    def say(self, speaker, text):
        """A line from one parent: over their head, or, while a panel is open,
        in a small bubble from the table at the panel's corner."""
        parent = self.by_name[speaker]
        if self.panel_open:
            self.table_bubble = SpeechBubble(text, speaker=speaker, voice=parent.voice)
        else:
            parent.say(text)

    def _on_step_finished(self, station, step, result):
        self.quiet = 0.0
        if result.stars == 3 and random.random() < self.NOTE_CHANCE:
            random.choice(self.parents).show("note")

    def _on_progress(self, **_data):
        self.quiet = 0.0

    def _on_lid_bait(self, which):
        self.say(*story.LID_BAIT[which])

    def _on_lid_lifted_early(self, station):
        self.say(*story.LID_LIFTED)

    def _on_beef_charred(self, station):
        self.dad.show("sweat")
        self.say(*story.CHARRED)
        sounds.play("cough")

    def _on_dish_completed(self, dish, stars):
        for parent in self.parents:
            parent.show("heart")
            parent.play("happy", self.HAPPY_SECONDS)

    # -- every frame -----------------------------------------------------------
    def update(self, dt, panel_open, busy):
        """`busy`: a panel, a dialogue or the checklist is up, so the wait
        before a hungry look starts again."""
        self.panel_open = panel_open
        for parent in self.parents:
            parent.update(dt)
        if self.table_bubble is not None:
            self.table_bubble.update(dt)
            if self.table_bubble.done:
                self.table_bubble = None
        if self.greet_in is not None:
            self.greet_in -= dt
            if self.greet_in <= 0:
                self.greet_in = None
                for parent in self.parents:
                    parent.show("heart")
        if busy:
            self.quiet = 0.0
            return
        self.quiet += dt
        if self.quiet >= self.hungry_after:
            self.quiet = 0.0
            self.hungry_after = random.uniform(*self.HUNGRY_AFTER)
            random.choice(self.parents).show("hungry")

    # -- where they are -----------------------------------------------------------
    def blocks(self, x, y):
        return any(parent.blocks(x, y) for parent in self.parents)

    def in_reach(self, x, y):
        """Whether boots at (x, y) are close enough to talk to them."""
        spots = [layout.SERVE_STAND, *(parent.feet for parent in self.parents)]
        return any(math.dist((x, y), spot) <= TALK_REACH for spot in spots)

    @property
    def prompt_point(self):
        """Where the "Talk" prompt floats: over the two of them."""
        (mum_x, mum_y), (dad_x, dad_y) = self.mum.head, self.dad.head
        return (mum_x + dad_x) / 2, max(mum_y, dad_y) + 30

    # -- drawing -------------------------------------------------------------------
    def draw_overlays(self):
        for parent in self.parents:
            parent.draw_over()

    def draw_table_bubble(self, area):
        """A line heard from the table, at the top-right of the open panel."""
        if self.table_bubble is not None:
            _left, _bottom, right, top = area
            self.table_bubble.draw(right - 230, top - 210)
