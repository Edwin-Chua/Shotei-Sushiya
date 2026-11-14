"""The cutting counter: the fish caught earlier, cut into sashimi.

One step for now:
    SliceStep   each fish arrives whole: cut off its head and tail and slice
                along its back, and it becomes a block; then swipe along the
                dashed lines across the block to cut it into slices. A
                salmon, a red tuna and a white tuna, in turn.

The moulding step joins this station next; until then a visit ends after
the slicing and the station is not finished, so it can be played again.

The rules and their scoring live in counter_rules.py. This file draws the
fish and the knife, turns strokes into those rules, and adds the effects.
"""

import math
import random
from dataclasses import dataclass

import arcade
from PIL import Image, ImageChops, ImageDraw

from game.locations.kitchen import art, progress, sounds
from game.locations.kitchen import events as ev
from game.locations.kitchen.fx import presets
from game.locations.kitchen.fx.trail import SlashTrail
from game.locations.kitchen.panel import CREAM, GOLD, INK
from game.locations.kitchen.stations import counter_rules as rules
from game.locations.kitchen.stations.base import StationPanel, Step

# Where things are in the panel, as fractions of its area. The fish lies in
# the middle of the cutting board painted into the backdrop; the finished
# slices line up on the clear worktop to its right.
BOARD = (0.336, 0.363)
SLOTS = ((0.66, 0.36), (0.78, 0.36), (0.90, 0.36))

# The two stages of each fish, and how wide each is drawn (px).
WHOLE, BLOCK = "whole", "block"
WIDTHS = {WHOLE: 520, BLOCK: 360}
SLICES_HEIGHT = 90      # a finished plate of slices in its slot
TURN_HEIGHT = 120       # the slices where the block was, as it turns into them
KNIFE_HEIGHT = 150

# The knife picture: the tip of its blade, as fractions of the picture from
# its middle (y up), and the way the blade points (degrees, 0 to the right).
KNIFE_TIP = (-0.46, -0.46)
KNIFE_POINTING = 225


@dataclass(frozen=True)
class Fish:
    whole: str      # picture of the whole fish, head to the left
    block: str      # picture of the block cut from it
    slices: str     # picture of its slices
    skin: tuple     # colours of the stand-ins drawn until the pictures exist
    flesh: tuple    # (the flesh is also the colour of the juice)
    lines: int      # lines across the block
    twist: str      # "all" show at once, "one by one", or "timed" one by one


# In the order they are cut, each one harder to slice than the last.
FISH = {
    "salmon": Fish("salmon_whole", "salmon_block", "salmon_slices",
                   (196, 200, 210), (246, 128, 84), 3, "all"),
    "red_tuna": Fish("red_tuna_whole", "red_tuna_block", "red_tuna_slices",
                     (52, 70, 110), (190, 36, 48), 3, "one by one"),
    "white_tuna": Fish("white_tuna_whole", "white_tuna_block", "white_tuna_slices",
                       (96, 118, 150), (240, 212, 198), 4, "timed"),
}
FILLET_CUTS = 3         # head, tail and along the back
LINE_SECONDS = 2.5      # the white tuna block's timer for each line
GAP = 8                 # px the strips slide apart at each cut
MIN_STROKE = 20         # px: anything shorter is a click, not a swipe

ARRIVING, CUTTING, BREAKING, TURNING, LEAVING = (
    "arriving", "cutting", "breaking", "turning", "leaving")
ARRIVE_SECONDS = 0.4    # the fish sliding in from the right
BREAK_SECONDS = 0.4     # the head and tail going, the body becoming the block
TURN_SECONDS = 0.4      # the block's strips becoming the slices picture
LEAVE_SECONDS = 0.5     # the slices moving to their slot
END_SECONDS = 0.4       # after the last slices land, before the stars

WARNING = (255, 140, 110)
STEEL = (196, 204, 214)

_pictures = {}
_textures = {}


def _ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1.0 - (1.0 - t) ** 3


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ==========================================================================
# Pictures
# ==========================================================================
def _stand_in_fish(skin):
    """A whole fish until its picture exists: a plain fish shape in chunky
    pixels, head to the left."""
    width, height = 130, 44
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    back = tuple(max(0, c - 60) for c in skin)
    belly = tuple(min(255, c + 45) for c in skin)
    draw.polygon([(100, 22), (127, 3), (121, 22), (127, 41)], fill=back, outline=INK)
    draw.ellipse((2, 5, 112, 39), fill=skin, outline=INK)
    draw.chord((6, 18, 108, 37), 0, 180, fill=belly)
    draw.line([(28, 9), (25, 35)], fill=back, width=2)
    draw.ellipse((11, 14, 18, 21), fill=(250, 250, 250), outline=INK)
    return image.resize((width * 4, height * 4), Image.NEAREST)


def _stand_in_block(flesh):
    """A fish block until its picture exists: a rounded slab with fat
    stripes, in chunky pixels."""
    width, height = 90, 38
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    dark = tuple(max(0, c - 80) for c in flesh)
    light = tuple(min(255, c + 45) for c in flesh)
    draw.rounded_rectangle((1, 1, width - 2, height - 2), radius=6, fill=flesh)
    for x in range(6, width - 8, 12):
        draw.line([(x, 4), (x + 9, height - 5)], fill=light, width=3)
    draw.rounded_rectangle((1, 1, width - 2, height - 2), radius=6, outline=dark, width=2)
    return image.resize((width * 4, height * 4), Image.NEAREST)


def _stand_in_knife():
    """A yanagiba until the knife picture exists: the blade's tip at the
    lower left, the handle to the upper right."""
    size = 26
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.polygon([(1, 25), (16, 9), (18, 11), (4, 25)], fill=STEEL, outline=INK)
    draw.line([(3, 24), (16, 11)], fill=(240, 246, 250))
    draw.line([(17, 9), (19, 7)], fill=(60, 50, 44), width=3)
    draw.line([(19, 7), (25, 1)], fill=(206, 164, 112), width=3)
    return image.resize((size * 6, size * 6), Image.NEAREST)


def piece_image(fish, stage):
    """The whole fish or its block as a Pillow picture, as wide as its stage
    is drawn."""
    key = (fish, stage)
    if key not in _pictures:
        kind = FISH[fish]
        name = kind.whole if stage == WHOLE else kind.block
        if art.exists(name):
            image = art.trimmed_image(name)
        else:
            image = _stand_in_fish(kind.skin) if stage == WHOLE else _stand_in_block(kind.flesh)
        width = WIDTHS[stage]
        height = max(1, round(image.height * width / image.width))
        _pictures[key] = image.resize((width, height), Image.NEAREST)
    return _pictures[key]


def strip_textures(fish, stage, cuts):
    """The piece cut at `cuts`, each cut given as its x at the top and at the
    bottom of the picture: one texture per strip, left to right. Each is the
    size of the whole picture, clear outside its own strip."""
    key = (fish, stage, cuts)
    if key not in _textures:
        picture = piece_image(fish, stage)
        width, height = picture.size
        alpha = picture.getchannel("A")
        edges = [(-2, -2), *cuts, (width + 2, width + 2)]
        strips = []
        for index, ((left_top, left_bottom), (right_top, right_bottom)) in enumerate(
                zip(edges, edges[1:])):
            mask = Image.new("L", picture.size, 0)
            ImageDraw.Draw(mask).polygon([(left_top, -2), (right_top, -2),
                                          (right_bottom, height + 2), (left_bottom, height + 2)],
                                         fill=255)
            piece = picture.copy()
            piece.putalpha(ImageChops.multiply(alpha, mask))
            strips.append(arcade.Texture(piece, hash=f"kitchen-strip-{fish}-{stage}-{cuts}-{index}"))
        _textures[key] = strips
    return _textures[key]


def knife_texture():
    if art.exists("knife"):
        return art.prop_texture("knife", KNIFE_HEIGHT)
    if "knife" not in _textures:
        _textures["knife"] = arcade.Texture(_stand_in_knife(), hash="kitchen-knife-stand-in")
    return _textures["knife"]


def slices_texture(fish, height):
    return art.prop_texture(FISH[fish].slices, height)


def draw_dashed(start, end, alpha, dash=12, gap=8):
    """A dashed cut line: cream dashes on a dark edge."""
    (x0, y0), (x1, y1) = start, end
    length = math.dist(start, end) or 1.0
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    for colour, width in (((*INK, alpha), 6), ((*CREAM, alpha), 3)):
        done = 0.0
        while done < length:
            stop = min(done + dash, length)
            arcade.draw_line(x0 + ux * done, y0 + uy * done, x0 + ux * stop, y0 + uy * stop,
                             colour, width)
            done += dash + gap


# ==========================================================================
# The fish on the board
# ==========================================================================
class Block:
    """One fish on the board: whole when it arrives, then the block cut from
    it. Keeps its lines and the strips it has been cut into."""

    def __init__(self, fish, centre, rng):
        self.fish = fish
        self.kind = FISH[fish]
        self.centre = centre
        self.rng = rng
        self.state = ARRIVING
        self.clock = 0.0
        self.set_stage(WHOLE)

    def set_stage(self, stage):
        """Lay the whole fish or its block on the board, with its lines."""
        self.stage = stage
        width, height = piece_image(self.fish, stage).size
        x, y = self.centre
        self.rect = (x - width / 2, y - height / 2, x + width / 2, y + height / 2)
        if stage == WHOLE:
            self.lines = rules.make_fillet_lines(self.rect)
        else:
            self.lines = sorted(rules.make_lines(self.rect, self.kind.lines, self.rng),
                                key=lambda line: line.middle[0])
        self.offsets = [0.0]        # each strip's slide, px, left to right
        self.timer = LINE_SECONDS   # the timed line's time left

    @property
    def all_cut(self):
        return all(line.cut for line in self.lines)

    def visible_lines(self):
        """The uncut lines the player can see now."""
        if self.state != CUTTING:
            return []
        uncut = [line for line in self.lines if not line.cut]
        if self.stage == WHOLE:
            # The head and the tail first; the cut along the back comes last.
            return [line for line in uncut if line.upright] or uncut
        return uncut if self.kind.twist == "all" else uncut[:1]

    def strip_of(self, line):
        """Which strip (from the left) a line lies on."""
        return sum(1 for other in self.lines
                   if other.cut and other.upright and other.middle[0] < line.middle[0])

    def shown(self, line):
        """A line where it is drawn: moved along with the strip it lies on."""
        shift = self.offsets[self.strip_of(line)]
        (x0, y0), (x1, y1) = line.start, line.end
        return rules.CutLine((x0 + shift, y0), (x1 + shift, y1))

    def cut(self, line):
        """An upright cut splits the strip under it in two, and they slide
        apart. (The cut along the back splits nothing: the body becomes the
        block straight after it.)"""
        if line.upright:
            index = self.strip_of(line)
            self.offsets.insert(index, self.offsets[index])
        line.cut = True
        self.timer = LINE_SECONDS

    def slide_strips(self, dt):
        middle = (len(self.offsets) - 1) / 2
        for index, offset in enumerate(self.offsets):
            target = (index - middle) * GAP
            self.offsets[index] = offset + (target - offset) * min(1.0, dt * 14)

    def cuts(self):
        """The upright cuts in picture pixels: (x at its top, x at its
        bottom), left to right."""
        left, bottom, _right, top = self.rect
        found = []
        for line in self.lines:
            if line.cut and line.upright:
                (x0, y0), (x1, y1) = line.start, line.end
                found.append(tuple(round(x0 + (x1 - x0) * (y - y0) / (y1 - y0) - left)
                                   for y in (top + 2, bottom - 2)))
        return tuple(found)


# ==========================================================================
# The step
# ==========================================================================
class SliceStep(Step):
    id = "counter_slice"
    title = "Slice the fish"

    def __init__(self):
        super().__init__()
        self.cursor_hidden = False
        self.block = None           # the fish on the board, once the step starts

    @property
    def fx(self):
        fx = self.context.fx if self.context is not None else None
        return fx if fx is not None and fx.enabled else None

    def on_start(self):
        self.rng = random.Random()
        self.order = list(FISH)
        self.index = 0
        self.block = Block(self.order[0], self.context.at(*BOARD), self.rng)
        self.placed = []            # fish whose slices are in their slots
        self.score = rules.SliceScore()
        self.stroke = None          # the points of the swipe in progress
        self.trail = SlashTrail(self.context.area)
        self.cursor = self.context.at(BOARD[0] + 0.25, BOARD[1])
        self.heading = None         # degrees the knife is moving, while dragging
        self.knife_angle = 0.0
        self.ending = None

    # -- what the panel shows ------------------------------------------------
    @property
    def instruction(self):
        block = self.block
        if block is None:
            return "Swipe the knife along each dashed line in one smooth stroke"
        if block.stage == WHOLE:
            if any(line.upright and not line.cut for line in block.lines):
                return "Cut off the head and the tail - one smooth stroke each"
            return "Now slice along its back to fillet it"
        if block.kind.twist == "timed":
            return "Quick! Cut each line before its timer runs out"
        if block.kind.twist == "one by one":
            return "The lines appear one at a time - swipe along each"
        return "Swipe the knife along each dashed line in one smooth stroke"

    @property
    def demo(self):
        if self.block is None:
            return None
        left, bottom, right, top = self.context.area
        line = self.block.shown(self.block.lines[0])

        def fraction(point):
            return ((point[0] - left) / (right - left), (point[1] - bottom) / (top - bottom))
        return ("drag", [fraction(line.end), fraction(line.start)])

    # -- input ---------------------------------------------------------------
    def on_mouse_motion(self, x, y, dx, dy):
        self.cursor = (x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        self.cursor = (x, y)
        if self.block is not None and self.block.state == CUTTING:
            self.stroke = [(x, y)]
            self._mark_trail(x, y)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.cursor = (x, y)
        if self.stroke is not None:
            self.stroke.append((x, y))
            self._mark_trail(x, y)
            if dx or dy:
                self.heading = math.degrees(math.atan2(dy, dx))

    def on_mouse_release(self, x, y, button, modifiers):
        self.cursor = (x, y)
        if self.stroke is not None:
            points, self.stroke = self.stroke + [(x, y)], None
            self.heading = None
            self._judge(points)

    def _mark_trail(self, x, y):
        if self.fx is not None:
            self.trail.add(x, y)

    def _judge(self, points):
        block = self.block
        if block is None or block.state != CUTTING or rules.stroke_length(points) < MIN_STROKE:
            return
        shown = {id(line): line for line in block.visible_lines()}
        drawn = {id(line): block.shown(line) for line in shown.values()}
        target = rules.match_line(points, list(drawn.values()))
        if target is None:
            return
        line = next(shown[key] for key, value in drawn.items() if value is target)
        stars, grade, _coverage, _off = rules.evaluate_swipe(points, target)
        if stars == 0:
            self.score.miss()
            if self.fx is not None:
                self.fx.pop("Try again", *target.middle, WARNING)
            return
        self._cut(line, stars, grade, swiped=True)

    def _cut(self, line, stars, grade, swiped):
        block = self.block
        drawn = block.shown(line)
        block.cut(line)
        self.score.cut(stars)
        sounds.play("knife_slice", random.uniform(0.96, 1.04))
        perfect = swiped and stars == 3
        fx = self.fx
        if fx is not None:
            for share in (0.25, 0.5, 0.75):
                x = drawn.start[0] + (drawn.end[0] - drawn.start[0]) * share
                y = drawn.start[1] + (drawn.end[1] - drawn.start[1]) * share
                fx.screen.burst(presets.JUICE, x, y, count=random.randint(3, 4),
                                tint=block.kind.flesh)
            fx.shake_screen(3, 0.12)
            if perfect:
                fx.freeze(0.05)
                fx.screen.burst(presets.GLINTS, *drawn.end, count=8)
            fx.pop(f"{grade}!", drawn.end[0], drawn.end[1] + 30, GOLD if perfect else CREAM)
        if perfect:
            self.context.events.emit(ev.PERFECT, station=self.context.station_id,
                                     step=self.id, kind="cut")
        if block.all_cut:
            block.state = BREAKING if block.stage == WHOLE else TURNING
            block.clock = 0.0
            if fx is not None:
                fx.screen.burst(presets.GLINTS, *self.context.at(*BOARD), count=14)

    def force_perfect(self):
        """The presenter's skip: every cut Perfect, no misses."""
        lines = sum(FILLET_CUTS + kind.lines for kind in FISH.values())
        self.score.grades, self.score.misses = [3] * lines, 0
        self._finish(presenter=True)

    def _finish(self, **extra):
        score = self.score
        self.finish(score.stars(), perfect=score.knife_master, lines=list(score.grades),
                    misses=score.misses, knife_master=score.knife_master, **extra)
        if self.context.state is not None:
            progress.Pantry(self.context.state).consume("slice")

    def silence(self):
        self._hide_cursor(False)

    def _hide_cursor(self, hidden):
        """The knife is the pointer while slicing, so the mouse's own is hidden."""
        if hidden != self.cursor_hidden:
            self.cursor_hidden = hidden
            arcade.get_window().set_mouse_visible(not hidden)

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        self._hide_cursor(True)
        if self.fx is None:
            self.trail.clear()      # effects switched off mid-swipe
        self.trail.update(dt)
        target = 0.0 if self.heading is None else (KNIFE_POINTING - self.heading + 180) % 360 - 180
        turn = (target - self.knife_angle + 180) % 360 - 180
        self.knife_angle += turn * min(1.0, dt * 20)

        if self.block is None:
            self.ending -= dt
            if self.ending <= 0:
                self._finish()
            return
        block = self.block
        block.clock += dt
        if block.state in (CUTTING, BREAKING, TURNING):
            block.slide_strips(dt)      # the last cut still opens up as it fades
        if block.state == ARRIVING and block.clock >= ARRIVE_SECONDS:
            block.state, block.clock, block.timer = CUTTING, 0.0, LINE_SECONDS
        elif block.state == CUTTING:
            if block.stage == BLOCK and block.kind.twist == "timed":
                block.timer -= dt
                if block.timer <= 0:
                    # Too slow: the line is cut for you, and only scores Good.
                    self._cut(block.visible_lines()[0], 1, "Good", swiped=False)
        elif block.state == BREAKING and block.clock >= BREAK_SECONDS:
            block.set_stage(BLOCK)
            block.state, block.clock = CUTTING, 0.0
        elif block.state == TURNING and block.clock >= TURN_SECONDS:
            block.state, block.clock = LEAVING, 0.0
        elif block.state == LEAVING and block.clock >= LEAVE_SECONDS:
            self.placed.append(block.fish)
            self.index += 1
            if self.index < len(self.order):
                self.block = Block(self.order[self.index], self.context.at(*BOARD), self.rng)
            else:
                self.block, self.ending = None, END_SECONDS

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        for slot, fish in zip(SLOTS, self.placed):
            texture = slices_texture(fish, SLICES_HEIGHT)
            x, y = self.context.at(*slot)
            arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                                     pixelated=True)
        if self.block is not None:
            self._draw_block(self.block)
        self.trail.draw()
        if not self.finished:       # the mouse's own pointer is back for the stars
            self._draw_knife()

    def _draw_block(self, block):
        left, bottom, right, top = block.rect
        width, height = right - left, top - bottom
        slide = 0.0
        if block.state == ARRIVING:
            slide = (1.0 - _ease_out(block.clock / ARRIVE_SECONDS)) * 900

        if block.state in (ARRIVING, CUTTING, BREAKING, TURNING):
            strips = strip_textures(block.fish, block.stage, block.cuts())
            fade, away = 1.0, 0.0
            if block.state in (BREAKING, TURNING):
                fade = max(0.0, 1.0 - block.clock / (BREAK_SECONDS if block.state == BREAKING
                                                     else TURN_SECONDS))
            if block.state == BREAKING:
                away = 60 * _ease_out(block.clock / BREAK_SECONDS)   # head and tail go
            last = len(strips) - 1
            for index, (texture, offset) in enumerate(zip(strips, block.offsets)):
                push = -away if index == 0 else away if index == last else 0.0
                arcade.draw_texture_rect(texture, arcade.LBWH(left + offset + slide + push,
                                                              bottom, width, height),
                                         alpha=int(255 * fade), pixelated=True)
        if block.state == BREAKING:
            self._draw_new_block(block)
        if block.state in (TURNING, LEAVING):
            self._draw_turning(block)
        if block.state != CUTTING:
            return

        pulse = int(170 + 70 * math.sin(self.elapsed * 6))
        for line in block.visible_lines():
            drawn = block.shown(line)
            draw_dashed(drawn.start, drawn.end, pulse)
            if block.stage == BLOCK and block.kind.twist == "timed":
                self._draw_timer(drawn.end, block.timer)

    def _draw_new_block(self, block):
        """The block fading in where the fish's body was."""
        texture = strip_textures(block.fish, BLOCK, ())[0]
        x, y = self.context.at(*BOARD)
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                                 alpha=int(255 * min(1.0, block.clock / BREAK_SECONDS)),
                                 pixelated=True)

    def _draw_turning(self, block):
        """The slices picture fading in where the block was, then moving to
        its slot and shrinking to fit."""
        start_x, start_y = self.context.at(*BOARD)
        end_x, end_y = self.context.at(*SLOTS[self.index])
        if block.state == TURNING:
            t, alpha = 0.0, min(1.0, block.clock / TURN_SECONDS)
        else:
            t, alpha = _smooth(block.clock / LEAVE_SECONDS), 1.0
        texture = slices_texture(block.fish, TURN_HEIGHT)
        scale = 1.0 + (SLICES_HEIGHT / TURN_HEIGHT - 1.0) * t
        x, y = start_x + (end_x - start_x) * t, start_y + (end_y - start_y) * t
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width * scale,
                                                      texture.height * scale),
                                 alpha=int(255 * alpha), pixelated=True)

    def _draw_timer(self, at, left):
        """A ring over the top of the line, running out."""
        x, y = at[0], at[1] + 26
        colour = WARNING if left < 1.0 else GOLD
        arcade.draw_circle_filled(x, y, 18, (24, 16, 12, 205))
        share = max(0.0, left / LINE_SECONDS)
        if share > 0:
            arcade.draw_arc_outline(x, y, 32, 32, colour, 90 - 360 * share, 90, 6)

    def _draw_knife(self):
        texture = knife_texture()
        angle = self.knife_angle
        tip_x, tip_y = KNIFE_TIP[0] * texture.width, KNIFE_TIP[1] * texture.height
        turn = math.radians(angle)
        # The picture's middle goes wherever puts the blade's tip on the cursor.
        x = self.cursor[0] - (tip_x * math.cos(turn) + tip_y * math.sin(turn))
        y = self.cursor[1] - (-tip_x * math.sin(turn) + tip_y * math.cos(turn))
        arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                                 angle=angle, pixelated=True)


# ==========================================================================
# The station
# ==========================================================================
class CounterStation(StationPanel):
    title = "Cutting counter"
    backdrop = "closeup_counter"
    # Slicing alone does not make the nigiri: until the moulding step is
    # added, a visit can be played again and does not finish the station.
    completes = False

    def make_steps(self):
        return [SliceStep()]
