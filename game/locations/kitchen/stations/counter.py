"""The cutting counter: the fish caught earlier, made into nigiri.

Two steps:
    SliceStep   each fish arrives whole: cut off its head and tail and slice
                along its back, and it becomes a block; then swipe along the
                dashed lines across the block to cut it into slices. A
                salmon, a red tuna and a white tuna, in turn.
    MouldStep   for each fish, press a ball of sushi rice twice as an
                approach ring closes on it, then lay its slices on top: the
                nigiri goes onto the geta board.

The rules and their scoring live in counter_rules.py. This file draws the
fish, the knife and the rice, turns input into those rules, and adds the
effects.
"""

import math
import random
import time
from dataclasses import dataclass

import arcade
from PIL import Image, ImageChops, ImageDraw

from game.locations.kitchen import art, progress, scoring, sounds
from game.locations.kitchen import events as ev
from game.locations.kitchen.fx import presets
from game.locations.kitchen.fx.trail import SlashTrail
from game.locations.kitchen.panel import CREAM, GOLD, INK, ease_out_back
from game.locations.kitchen.stations import counter_rules as rules
from game.locations.kitchen.stations.base import StationPanel, Step
from game.locations.kitchen.stations.hangiri import rice_ready_icon

# Where things are in the panel, as fractions of its area. The fish (and
# later the rice) lies in the middle of the cutting board painted into the
# backdrop; the finished slices line up on the clear worktop to its right,
# with the geta board behind them and the tub of sushi rice at the back left.
BOARD = (0.336, 0.363)
SLOTS = ((0.66, 0.27), (0.78, 0.27), (0.90, 0.27))
GETA = (0.78, 0.47)
RICE_SOURCE = (0.075, 0.70)

# The two stages of each fish, and how wide each is drawn (px).
WHOLE, BLOCK = "whole", "block"
WIDTHS = {WHOLE: 520, BLOCK: 360}
SLICES_HEIGHT = 90      # a finished plate of slices in its slot
GETA_WIDTH = 300
SUSHI_HEIGHT = 56       # a finished nigiri
RICE_SOURCE_HEIGHT = 100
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
    flesh: tuple    # the colour of the juice when it is cut
    lines: int      # lines across the block
    twist: str      # "all" show at once, "one by one", or "timed" one by one


# In the order they are cut, each one harder to slice than the last.
FISH = {
    "salmon": Fish("salmon_whole", "salmon_block", "salmon_slices",
                   (246, 128, 84), 3, "all"),
    "red_tuna": Fish("red_tuna_whole", "red_tuna_block", "red_tuna_slices",
                     (190, 36, 48), 3, "one by one"),
    "white_tuna": Fish("white_tuna_whole", "white_tuna_block", "white_tuna_slices",
                       (240, 212, 198), 4, "timed"),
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
# The size of the black box shown while a picture is still missing.
STAND_IN_SIZES = {WHOLE: (520, 176), BLOCK: (360, 150), "knife": (150, 150), "geta": (300, 70)}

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
            image = art.stand_in_image(name, STAND_IN_SIZES[stage])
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
    return art.prop_texture("knife", KNIFE_HEIGHT)


def slices_texture(fish, height):
    return art.prop_texture(FISH[fish].slices, height)


def sushi_texture(fish, height=SUSHI_HEIGHT):
    return art.prop_texture(f"{fish}_sushi", height)


def rice_ball_texture():
    """A hand-pressed ball of sushi rice in chunky pixels: a white oval with
    a cream edge, a highlight and a few grains."""
    if "rice_ball" not in _textures:
        width, height = 26, 16
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((0, 1, width - 1, height - 1), fill=(250, 249, 244), outline=(204, 196, 178))
        draw.ellipse((5, 3, 12, 7), fill=(255, 255, 255))
        grains = random.Random(9)
        for _ in range(16):
            x, y = grains.randint(3, width - 4), grains.randint(4, height - 4)
            if ((x - width / 2) / (width / 2 - 2)) ** 2 + ((y - height / 2) / (height / 2 - 2)) ** 2 < 1:
                image.putpixel((x, y), (214, 208, 192, 255))
        image = image.resize((width * 4, height * 4), Image.NEAREST)
        _textures["rice_ball"] = arcade.Texture(image, hash="kitchen-rice-ball")
    return _textures["rice_ball"]


def geta_image():
    """The geta board as a Pillow picture GETA_WIDTH px wide."""
    if "geta" not in _pictures:
        image = (art.trimmed_image("sushi_geta") if art.exists("sushi_geta")
                 else art.stand_in_image("sushi_geta", STAND_IN_SIZES["geta"]))
        height = max(1, round(image.height * GETA_WIDTH / image.width))
        _pictures["geta"] = image.resize((GETA_WIDTH, height), Image.NEAREST)
    return _pictures["geta"]


def geta_texture():
    if "geta" not in _textures:
        _textures["geta"] = arcade.Texture(geta_image(), hash="kitchen-geta")
    return _textures["geta"]


def geta_spot(index, geta_x, geta_y, geta_height):
    """Where the bottom middle of the nigiri number `index` (0-2) sits on a
    geta drawn with its middle at (geta_x, geta_y)."""
    # Spaced to leave an even margin at each end of the board, and standing
    # on the middle of its top rather than on its far edge.
    return geta_x + (index - 1) * GETA_WIDTH * 0.25, geta_y + geta_height * 0.02


def nigiri_platter():
    """The finished dish: the geta with the three nigiri on it, put together
    with Pillow, for the dish banner and the pass on the map."""
    if "platter" not in _textures:
        geta = geta_image()
        sushi = [art.trimmed_image(f"{fish}_sushi") if art.exists(f"{fish}_sushi")
                 else art.stand_in_image(fish, (90, 70)) for fish in FISH]
        sushi = [image.resize((max(1, round(image.width * SUSHI_HEIGHT / image.height)), SUSHI_HEIGHT),
                              Image.NEAREST) for image in sushi]
        rise = SUSHI_HEIGHT
        platter = Image.new("RGBA", (geta.width, geta.height + rise), (0, 0, 0, 0))
        platter.alpha_composite(geta, dest=(0, rise))
        for index, piece in enumerate(sushi):
            x, y = geta_spot(index, geta.width / 2, 0, geta.height)
            # Pillow counts y downwards from the platter's top: the geta's
            # middle is at rise + height / 2.
            bottom = rise + geta.height / 2 - y
            platter.alpha_composite(piece, dest=(max(0, round(x - piece.width / 2)),
                                                 max(0, round(bottom - piece.height))))
        _textures["platter"] = arcade.Texture(platter, hash="kitchen-nigiri-platter")
    return _textures["platter"]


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


class MouldStep(Step):
    id = "counter_mould"
    title = "Mould the nigiri"
    NAMES = {"salmon": "salmon", "red_tuna": "red tuna", "white_tuna": "white tuna"}
    BALL_RADIUS = 56        # px: the ring touches the rice ball here
    RING_REACH = 120        # px bigger than the ball when a ring starts
    SNAP = 40               # px: slices let go this near the ball land on it
    GRAB = 70               # px from a plate of slices to pick it up

    POP, RING, PAUSE, TOP, TOPPED, SLIDE, DONE = (
        "pop", "ring", "pause", "top", "topped", "slide", "done")
    POP_SECONDS = 0.3       # a rice ball popping onto the board
    PAUSE_SECONDS = 0.35    # after a press, before the next ring or the topping
    SQUASH_SECONDS = 0.15   # the ball springing back after a press
    TOPPED_SECONDS = 0.25   # the topped piece squashing and stretching into nigiri
    SLIDE_SECONDS = 0.35    # the nigiri sliding onto the geta
    DONE_SECONDS = 0.5      # the full geta on show, before the stars

    @property
    def fx(self):
        fx = self.context.fx if self.context is not None else None
        return fx if fx is not None and fx.enabled else None

    def on_start(self):
        self.order = list(FISH)
        self.piece = 0
        self.clock = 0.0            # the step's own clock: rings are timed on it
        self.ticked = time.perf_counter()
        self.score = rules.MouldScore()
        self.slices_left = list(self.order)
        self.on_geta = []
        self.dragging = None        # where the slices being dragged are
        self.squash = 0.0
        self.shown_drag_demo = False
        self._new_ball()

    @property
    def fish(self):
        return self.order[self.piece]

    def _set_stage(self, stage):
        self.stage, self.stage_time = stage, self.clock

    def _new_ball(self):
        self.rings_done = 0
        self.ring = None
        self._set_stage(self.POP)
        if self.fx is not None:
            x, y = self.context.at(*BOARD)
            self.fx.screen.burst(presets.GRAINS, x, y, count=8, floor=y - 30)

    # -- what the panel shows ------------------------------------------------
    @property
    def instruction(self):
        if self.stage == self.TOP:
            return f"Drag the {self.NAMES[self.fish]} slices onto the rice"
        if self.stage in (self.POP, self.RING, self.PAUSE):
            return "Press SPACE (or click) as the ring meets the rice"
        return ""

    @property
    def demo(self):
        if self.stage == self.TOP:
            left, bottom, right, top = self.context.area
            x, y = self.context.at(*SLOTS[self.piece])
            return ("drag", [((x - left) / (right - left), (y - bottom) / (top - bottom)), BOARD])
        if self.stage in (self.POP, self.RING, self.PAUSE):
            return ("key", "SPACE")
        return None

    # -- input ---------------------------------------------------------------
    def _now(self):
        """The time of an input on the step's clock: the clock is only moved
        on in each frame's update, so the time since that frame is added."""
        return self.clock + min(time.perf_counter() - self.ticked, 1 / 30)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE and self.stage == self.RING:
            self._press(self._now())

    def on_mouse_press(self, x, y, button, modifiers):
        if self.stage == self.RING:
            self._press(self._now())
        elif self.stage == self.TOP:
            slot_x, slot_y = self.context.at(*SLOTS[self.piece])
            if math.hypot(x - slot_x, y - slot_y) <= self.GRAB:
                self.dragging = (x, y)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.dragging is not None:
            self.dragging = (x, y)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.dragging is None:
            return
        self.dragging = None
        ball_x, ball_y = self.context.at(*BOARD)
        if math.hypot(x - ball_x, y - ball_y) <= self.SNAP:
            self._top()
        # Let go anywhere else and the slices go back to their plate.

    def _press(self, at):
        self._pressed(self.ring.judge(at))

    def _pressed(self, stars):
        """A press of the rice, or a ring left to run out (Good)."""
        self.score.press(stars)
        self.rings_done += 1
        self.squash = self.SQUASH_SECONDS
        sounds.play("rice_press")
        x, y = self.context.at(*BOARD)
        fx = self.fx
        if fx is not None:
            fx.screen.burst(presets.GRAINS, x, y, count=6, floor=y - 30)
            perfect = stars == 3
            fx.pop(f"{scoring.GRADES[stars]}!", x, y + 80, GOLD if perfect else CREAM)
            if perfect:
                fx.screen.burst(presets.GLINTS, x, y + 20, count=8)
        if stars == 3:
            self.context.events.emit(ev.PERFECT, station=self.context.station_id,
                                     step=self.id, kind="press")
        self._set_stage(self.PAUSE)

    def _top(self):
        """The slices land on the rice and it becomes a nigiri."""
        self.slices_left.remove(self.fish)
        self._set_stage(self.TOPPED)
        sounds.play("rice_press")
        if self.fx is not None:
            self.fx.screen.burst(presets.GLINTS, *self.context.at(*BOARD), count=12)

    def force_perfect(self):
        self.score.presses = [3] * (2 * len(FISH))
        self.finish(3, perfect=True, presses=list(self.score.presses), presenter=True)

    # -- the frame ---------------------------------------------------------------
    def on_update(self, dt):
        self.ticked = time.perf_counter()
        self.clock += dt
        self.squash = max(0.0, self.squash - dt)
        waited = self.clock - self.stage_time
        if self.stage == self.POP and waited >= self.POP_SECONDS:
            self._start_ring()
        elif self.stage == self.RING and self.ring.expired(self.clock):
            self._pressed(1)        # too late: the ring scores Good on its own
        elif self.stage == self.PAUSE and waited >= self.PAUSE_SECONDS:
            if self.rings_done < 2:
                self._start_ring()
            else:
                self._set_stage(self.TOP)
                if not self.shown_drag_demo:
                    # Show the ghost again, this time dragging the slices.
                    self.shown_drag_demo = True
                    self.touched, self.elapsed = False, 0.0
        elif self.stage == self.TOPPED and waited >= self.TOPPED_SECONDS:
            self._set_stage(self.SLIDE)
        elif self.stage == self.SLIDE and waited >= self.SLIDE_SECONDS:
            self.on_geta.append(self.fish)
            sounds.play("plate_place")
            if self.fx is not None:
                self.fx.screen.burst(presets.GLINTS, *self._geta_spot(len(self.on_geta) - 1),
                                     count=6)
            if len(self.on_geta) < len(self.order):
                self.piece += 1
                self._new_ball()
            else:
                self._set_stage(self.DONE)
        elif self.stage == self.DONE and waited >= self.DONE_SECONDS:
            self.finish(self.score.stars(), presses=list(self.score.presses))

    def _start_ring(self):
        self.ring = rules.ApproachRing(rules.RING_SECONDS[self.piece], start=self.clock)
        self._set_stage(self.RING)

    def _geta_spot(self, index):
        geta = geta_texture()
        x, y = self.context.at(*GETA)
        return geta_spot(index, x, y, geta.height)

    # -- drawing -------------------------------------------------------------------
    def draw(self):
        source = rice_ready_icon()
        x, y = self.context.at(*RICE_SOURCE)
        scale = RICE_SOURCE_HEIGHT / source.height
        arcade.draw_texture_rect(source, arcade.XYWH(x, y, source.width * scale,
                                                     source.height * scale), pixelated=True)
        self._draw_geta()
        self._draw_slices()
        self._draw_work()
        if self.dragging is not None:
            texture = slices_texture(self.fish, SLICES_HEIGHT)
            arcade.draw_texture_rect(texture, arcade.XYWH(*self.dragging, texture.width,
                                                          texture.height), pixelated=True)

    def _draw_geta(self):
        geta = geta_texture()
        x, y = self.context.at(*GETA)
        arcade.draw_texture_rect(geta, arcade.XYWH(x, y, geta.width, geta.height), pixelated=True)
        for index, fish in enumerate(self.on_geta):
            self._draw_sushi(fish, *self._geta_spot(index))

    def _draw_sushi(self, fish, x, bottom, scale_x=1.0, scale_y=1.0):
        texture = sushi_texture(fish)
        width, height = texture.width * scale_x, texture.height * scale_y
        arcade.draw_texture_rect(texture, arcade.LBWH(x - width / 2, bottom, width, height),
                                 pixelated=True)

    def _draw_slices(self):
        for index, fish in enumerate(self.order):
            if fish not in self.slices_left or (self.dragging is not None and fish == self.fish):
                continue
            texture = slices_texture(fish, SLICES_HEIGHT)
            x, y = self.context.at(*SLOTS[index])
            if self.stage == self.TOP and fish == self.fish:
                # The slices to use next glow, so it is clear which to drag.
                pulse = int(120 + 100 * math.sin(self.clock * 6))
                arcade.draw_circle_outline(x, y, 62, (*GOLD, pulse), 4)
            arcade.draw_texture_rect(texture, arcade.XYWH(x, y, texture.width, texture.height),
                                     pixelated=True)

    def _draw_work(self):
        """The rice ball on the board, its rings, and the nigiri it becomes."""
        x, y = self.context.at(*BOARD)
        waited = self.clock - self.stage_time
        if self.stage in (self.POP, self.RING, self.PAUSE, self.TOP):
            ball = rice_ball_texture()
            grow = ease_out_back(waited / self.POP_SECONDS) if self.stage == self.POP else 1.0
            squash = self.squash / self.SQUASH_SECONDS
            width = ball.width * grow * (1 + 0.2 * squash)
            height = ball.height * grow * (1 - 0.2 * squash)
            bottom = y - ball.height / 2
            arcade.draw_texture_rect(ball, arcade.LBWH(x - width / 2, bottom, width, height),
                                     pixelated=True)
        if self.stage == self.RING:
            self._draw_ring(x, y)
        elif self.stage == self.TOPPED:
            # Squash, then stretch back, as the slices press onto the rice.
            bounce = math.sin(math.pi * min(1.0, waited / self.TOPPED_SECONDS))
            self._draw_sushi(self.fish, x, y - rice_ball_texture().height / 2,
                             1 + 0.25 * bounce, 1 - 0.2 * bounce)
        elif self.stage == self.SLIDE:
            t = _smooth(waited / self.SLIDE_SECONDS)
            end_x, end_y = self._geta_spot(len(self.on_geta))
            start_y = y - rice_ball_texture().height / 2
            self._draw_sushi(self.fish, x + (end_x - x) * t, start_y + (end_y - start_y) * t)

    def _draw_ring(self, x, y):
        closed = self.ring.closed(self.clock)
        radius = self.BALL_RADIUS + self.RING_REACH * max(0.0, 1.0 - closed)
        fade_in = min(1.0, closed * 4)
        arcade.draw_circle_outline(x, y, self.BALL_RADIUS, (255, 255, 255, 90), 3)
        arcade.draw_circle_outline(x, y, radius, (*GOLD, int(255 * fade_in)), 6)


# ==========================================================================
# The station
# ==========================================================================
class CounterStation(StationPanel):
    title = "Cutting counter"
    backdrop = "closeup_counter"

    def make_steps(self):
        return [SliceStep(), MouldStep()]
