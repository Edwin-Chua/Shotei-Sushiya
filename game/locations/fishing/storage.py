"""
[Member 2] Scene 2 - the fish storage: a button under the objective card,
and the record it opens of every fish landed on the island, by kind and how
many of each (state.inventory.fish_caught, kept by Inventory.add_fish, and
by the island for the mythical ones, under MYTHICAL and their kind).

The button is the objective card's sort of paper in a timber frame, with
the crate of fish off the jetty on it - cut out of the island's own picture
(crate_icon) - and, once anything has been caught, how many in a coral
bubble. Clicking it drops the record down beneath it; any click, or ESCAPE,
ENTER or E, puts it away. While it is open it has the mouse and the keys,
and the player stands still, as with the map and the checklist. A mythical
catch is listed apart from the ordinary ones of its kind, wearing its
rainbow sheen.
"""

import arcade
import numpy as np
from PIL import Image

from game.shared.text import label
from game.shared.widgets import panel
from game.locations.fishing.fish import FishArt
from game.locations.fishing.objective import LEFT

BUTTON_WIDTH, BUTTON_HEIGHT = 96, 88
BUTTON_GAP = 14            # under the objective card
ICON_SPECIES = "tuna"      # the fish on the button if there is no crate to show
ICON_SCALE = 1.4
LIFT = 3                   # the button rising under the pointer, or open

# The crate of fish at the jetty's far end, cut out of the island's picture
# for the button: searched for inside this box (canvas pixels, y DOWN, like
# the backdrop's OBSTACLES) as the rows and columns its dark outline runs
# along - it is a plain box, so its outline is its edge.
CRATE_SEARCH = (1786, 768, 1860, 838)
CRATE_OUTLINE = 75         # brightest channel a pixel of its outline has
CRATE_EDGE_RUN = 25        # how much outline a row or column along its edge holds

# How the island records a mythical catch in fish_caught: this, then the kind.
MYTHICAL = "mythical:"
MYTHICAL_FILL = (255, 236, 188)       # a mythical catch's row, a warm gold

PANEL_WIDTH = 700          # room for the longest name and its count
PANEL_GAP = 12             # under the button
HEADER = 78                # the panel's title, total and rule
ROW_HEIGHT = 54
COLUMNS = 2
ROW_ICON = (66, 30)        # the most room a fish's picture gets in a row
FOOTER = 46
EMPTY_ROWS = 2             # the room the empty record's two lines take

CLOSE_KEYS = (arcade.key.ESCAPE, arcade.key.ENTER, arcade.key.RETURN, arcade.key.E)
SOFT_INK = (130, 98, 72)


_CRATES = {}


def crate_icon(island):
    """The crate of fish off the island's jetty, as a texture - or None if
    the picture has no crate where CRATE_SEARCH looks. Cut once per run."""
    if id(island) not in _CRATES:
        view = np.asarray(island.view_image().convert("RGB"))
        left, top, right, bottom = CRATE_SEARCH
        region = view[top:bottom, left:right]
        outline = region.max(axis=2) < CRATE_OUTLINE
        rows = np.nonzero(outline.sum(axis=1) > CRATE_EDGE_RUN)[0]
        cols = np.nonzero(outline.sum(axis=0) > CRATE_EDGE_RUN)[0]
        texture = None
        if len(rows) >= 2 and len(cols) >= 2:
            crate = region[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
            texture = arcade.Texture(Image.fromarray(crate).convert("RGBA"),
                                     hash="fish-storage-crate")
        _CRATES[id(island)] = texture
    return _CRATES[id(island)]


class FishStorage:
    """The button and the record behind it. The island hands it its mouse
    and keys and draws it with its HUD; `top` is where the button hangs
    from, just under the objective card, and `icon` is what is on it - the
    crate of fish off the jetty, or a red tuna if there is none."""

    def __init__(self, state, shoal, top, icon=None):
        self.state = state
        self.top = top
        self.arts = {art.name: art for art in shoal}
        # What each fish is called on a line, and its picture: a shoal by
        # its fish's name, which is all a line has room for.
        self.looks = {art.name: (art.called.replace("shoal of ", "").capitalize(), art.east)
                      for art in shoal}
        fallback = next(iter(self.looks.values()), ("", None))
        self.icon = icon or self.looks.get(ICON_SPECIES, fallback)[1]
        self.icon_is_crate = icon is not None
        self.open = False
        self.hover = False
        self._texts = {}

    @property
    def caught(self):
        return getattr(self.state.inventory, "fish_caught", {})

    @property
    def button(self):
        """(left, bottom, right, top) of the button."""
        return LEFT, self.top - BUTTON_HEIGHT, LEFT + BUTTON_WIDTH, self.top

    def _on_button(self, x, y):
        left, bottom, right, top = self.button
        return left <= x <= right and bottom <= y <= top

    # -- input ----------------------------------------------------------------
    def on_mouse_motion(self, x, y):
        self.hover = self._on_button(x, y)

    def on_mouse_press(self, x, y):
        """True if the click was the storage's: any click while the record
        is open puts it away, and a click on the button takes it out."""
        if self.open:
            self.open = False
            return True
        if self._on_button(x, y):
            self.open = True
            return True
        return False

    def on_key_press(self, key):
        """While the record is open it takes every key; the closing ones put
        it away. True if the key was the storage's."""
        if not self.open:
            return False
        if key in CLOSE_KEYS:
            self.open = False
        return True

    # -- drawing --------------------------------------------------------------
    def _text(self, text, size, colour, **kwargs):
        key = (text, size, colour, tuple(sorted(kwargs.items())))
        item = self._texts.get(key)
        if item is None:
            item = label(text, 0, 0, colour, size, anchor_y="center", **kwargs)
            self._texts[key] = item
        return item

    def _put(self, text, size, colour, x, y, **kwargs):
        item = self._text(text, size, colour, **kwargs)
        item.position = (x, y)
        item.draw()

    @staticmethod
    def _fish(texture, x, y, most_w, most_h, scale=None):
        """A fish's picture centred on (x, y), as big as fits in most_w by
        most_h - or at `scale` - in whole pixels."""
        if texture is None:
            return
        if scale is None:
            scale = min(most_w / texture.width, most_h / texture.height, 1.6)
        arcade.draw_texture_rect(texture, arcade.XYWH(round(x), round(y),
                                                      round(texture.width * scale),
                                                      round(texture.height * scale)),
                                 pixelated=True)

    def draw(self, elapsed=0.0):
        """The button, and the record under it while it is open. `elapsed`
        runs the rainbow sheen along the mythical catches."""
        self._draw_button()
        if self.open:
            self._draw_record(elapsed)

    def _draw_button(self):
        left, bottom, right, top = self.button
        active = self.open or self.hover
        lift = LIFT if active else 0
        panel.draw_panel(left, bottom + lift, right, top + lift, radius=18,
                         fill=panel.HONEY if active else panel.PAPER, rim_width=3)
        middle = (left + right) / 2
        if self.icon_is_crate:
            # The crate as painted, one to one, over the label.
            self._fish(self.icon, middle, top + lift - 33, 0, 0, scale=1)
            self._put("FISH", 14, panel.CORAL, middle, bottom + lift + 15, anchor_x="center")
        else:
            self._fish(self.icon, middle, top + lift - 38, 0, 0, scale=ICON_SCALE)
            self._put("FISH", 14, panel.CORAL, middle, bottom + lift + 19, anchor_x="center")
        total = sum(self.caught.values())
        if total:
            x, y = right - 6, top + lift - 6
            arcade.draw_circle_filled(x, y, 17, panel.TIMBER)
            arcade.draw_circle_filled(x, y, 14, panel.CORAL)
            self._put(str(total), 13 if total < 100 else 10, panel.PAPER, x, y + 1,
                      anchor_x="center")

    def _draw_record(self, elapsed):
        caught = self.caught
        rows = max(EMPTY_ROWS, -(-len(caught) // COLUMNS))
        left = LEFT
        top = self.top - BUTTON_HEIGHT - PANEL_GAP
        bottom = top - HEADER - rows * ROW_HEIGHT - FOOTER
        right = left + PANEL_WIDTH
        panel.draw_panel(left, bottom, right, top, radius=22, rim_width=3)

        self._put("Fish caught", 26, panel.INK, left + 30, top - 38)
        total = sum(caught.values())
        if total:
            self._put(f"{total} in all", 19, SOFT_INK, right - 30, top - 38,
                      anchor_x="right")
        arcade.draw_line(left + 26, top - HEADER + 12, right - 26, top - HEADER + 12,
                         (214, 190, 150), 2)

        first_row = top - HEADER - ROW_HEIGHT / 2
        if not caught:
            self._put("Nothing caught yet.", 21, panel.INK, left + 30, first_row)
            self._put("Click the sea from the shore, or a fish with the rod out.", 17,
                      SOFT_INK, left + 30, first_row - ROW_HEIGHT, bold=False)
        column_width = (PANEL_WIDTH - 40) / COLUMNS
        for index, (caught_as, count) in enumerate(caught.items()):
            row, column = divmod(index, COLUMNS)
            x = left + 20 + column * column_width
            y = first_row - row * ROW_HEIGHT
            # A mythical catch is its kind under MYTHICAL: listed apart from
            # the ordinary ones of that kind, in gold, wearing its sheen.
            mythical = caught_as.startswith(MYTHICAL)
            species = caught_as[len(MYTHICAL):] if mythical else caught_as
            name, texture = self.looks.get(species,
                                           (species.replace("_", " ").capitalize(), None))
            art = self.arts.get(species)
            if mythical and art is not None:
                texture = art.shining("east")[FishArt.shine_frame(elapsed)]
            panel.draw_rounded(x + 4, y - ROW_HEIGHT / 2 + 5, x + column_width - 4,
                               y + ROW_HEIGHT / 2 - 5, 12,
                               MYTHICAL_FILL if mythical else panel.PAPER_SHADE)
            self._fish(texture, x + 16 + ROW_ICON[0] / 2, y, *ROW_ICON)
            text_x = x + 30 + ROW_ICON[0]
            if mythical:
                self._put("MYTHICAL", 12, panel.CORAL, text_x, y + 11)
                self._put(name, 18, panel.INK, text_x, y - 8, bold=False)
            else:
                self._put(name, 20, panel.INK, text_x, y, bold=False)
            self._put(f"×{count}", 20, panel.INK, x + column_width - 18, y,
                      anchor_x="right", bold=True)
        self._put("Click anywhere to close", 15, SOFT_INK, (left + right) / 2,
                  bottom + FOOTER / 2 + 2, anchor_x="center", bold=False)
