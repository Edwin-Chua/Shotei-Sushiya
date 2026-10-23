"""
The tilled plot's tiles: what is planted where, what stage it is at, and the
sprite that stage shows.

This is the data model for Scene 3's plot - four PlotTile objects, one state
each - kept apart from FarmIslandScene so the scene file is about drawing
and input, not about what a tile is. The scene owns a list of these, moves a
cursor over them in tending mode, and asks a tile to plant()/update()/
harvest() and reads its state and stage_texture() to draw it.

GROWTH
------
Four stages once planted. Stage 1 is assets/items/plant/seed.png - a real,
hand-drawn seed icon, not sliced from anything - and stages 2-4 come from
assets/items/plant/plant_stage.png, sliced by tools/slice_plant_stages.py
into assets/items/plant/stages/:
    1  seed        assets/items/plant/seed.png, EVERY crop starts here - a
                    seed does not look different per crop before it has even
                    sprouted, so this is one shared icon rather than four
    2  plant_stage1 the sheet's own first-column sprout, ALSO shared - still
                    nearly identical across crops at this point, same reason
    3  <crop>_stage2 that crop's own sprouting/mid-growth look, per crop
    4  <crop>_stage3 that crop's own look ready to harvest, still on the
                    plant - this is READY, everything before it is GROWING
Each tile keeps its own elapsed timer (mirroring game/locations/farm/animals.py's
Hen.egg_cooldown - a per-instance clock, not a shared one), so four tiles
planted at different times ripen independently.

WATERING
--------
Only the seed (stage 1) needs watering to start growing - once wet, the
soil stays wet through every later stage all the way to READY. `watered` is
its own flag, separate from `state`: planting starts a tile dry, `water()`
wets it, and update(dt) only counts the stage timer while `watered` is
True. Unlike the stage timer itself, `watered` is NOT reset when a stage
completes - a tile that has been watered once keeps growing on its own from
then on, with no watering can in reach the rest of the way. A tile planted
but never watered simply sits at stage 1 indefinitely; nothing punishes
leaving it be. FarmIslandScene._draw_plot_crops draws water_hint_texture()
over any such tile (growing, stage 1, not yet watered) as the "needs
water" cue, tending mode or not - the icon disappears the moment water()
is called, and never reappears for that planting, the same one-shot rule
`watered` itself follows.

HARVEST
-------
harvest() takes a READY tile back to EMPTY and hands back the crop's
INVENTORY_FIELD and its finished icon (game/shared/art.py's plant_icon_texture) -
the actual pick, in-hand version living loose in assets/items/plant/, not a
growth-stage sprite - so the scene can add it to state.inventory and show
the collection banner the same take-then-celebrate order _collect_egg uses.
The bed's soil dries out again as part of the same reset - it stays wet for
exactly one planting's growth, then needs watering again the next time
something is planted there.

WHY FOUR CROPS BUT TWO INVENTORY FIELDS
----------------------------------------
game/app/session.py's Inventory has `paddy_rice` and `vegetables`, not one field
per crop - there was never a design call to grow the schema for this, and
four almost-identical vegetable counters would not tell a later cooking
scene anything the sprite on screen does not already. So the crop PICKER
still offers all four real crops (a much better choice than a generic
"Vegetables" option), and each one's own CropInfo.inventory_field says which
bucket it adds to once harvested: paddy -> paddy_rice, the other three ->
vegetables.
"""

import os
from dataclasses import dataclass

import arcade

from game.app.constants import ITEMS_DIR

# The states, as plain strings for the same reason game/locations/farm/animals.py's are:
# a debug overlay or a print can show one directly.
EMPTY = "empty"
GROWING = "growing"
READY = "ready"

STAGES_DIR = os.path.join(str(ITEMS_DIR), "plant", "stages")
# The real seed icon - hand-drawn, not sliced from plant_stage.png, and
# loose in assets/items/plant/ rather than under stages/ for that reason:
# it did not come from the sheet everything else in stages/ did.
SEED_SPRITE = os.path.join(str(ITEMS_DIR), "plant", "seed.png")
# The sheet's own shared sprout, stage 2 - see the module docstring for why
# this is also one shared file rather than per-crop.
STAGE1_SPRITE = os.path.join(STAGES_DIR, "plant_stage1.png")
# A water-droplet icon shown over a planted-but-dry seed - the "needs
# water" cue, loose in assets/items/plant/ alongside seed.png rather than
# under stages/, for the same reason seed.png is: it is not a growth stage.
WATER_HINT_SPRITE = os.path.join(str(ITEMS_DIR), "plant", "water_hint.png")

# How long a tile spends on each growing stage before moving to the next.
# Three stages to get through before READY (seed -> stage1 -> stage2 ->
# stage3/READY), so the total time to harvest is three times this. Short,
# like the hens' EGG_COOLDOWN_SECONDS, for the same reason: a wait with
# nothing else to do in the meantime should not be a long one.
STAGE_SECONDS = 8.0


@dataclass
class CropInfo:
    """One crop's own art and where it goes once picked.

    `key` is what a PlotTile.crop holds and what CROPS/plant() are given;
    `label` is what the crop picker DialogueBox shows; `inventory_field` is
    the attribute name on game.app.session.Inventory a harvest adds one to -
    kept as a string and applied with setattr in FarmIslandScene rather than
    as four near-identical branches, since every crop's harvest does exactly
    the same thing to a different field."""

    key: str
    label: str
    inventory_field: str


CROPS = (
    CropInfo("onion", "Onion", "vegetables"),
    CropInfo("paddy", "Paddy", "paddy_rice"),
    CropInfo("corn", "Corn", "vegetables"),
    CropInfo("carrot", "Carrot", "vegetables"),
)

_CROPS_BY_KEY = {crop.key: crop for crop in CROPS}

# Texture cache, the same shape game/shared/art.py's _EGG_TEXTURE and
# game/shared/animation.py's _TEXTURES use: loaded once, shared by every tile that
# asks for that stage - four planted tiles of the same crop and stage
# should not each load their own copy of the same PNG.
_TEXTURES = {}


def _load(path):
    if path in _TEXTURES:
        return _TEXTURES[path]
    texture = arcade.load_texture(path) if os.path.isfile(path) else None
    _TEXTURES[path] = texture
    return texture


def seed_texture():
    """The real seed icon - stage 1, every crop's own "just planted" look,
    before it has even sprouted."""
    return _load(SEED_SPRITE)


def stage1_texture():
    """The shared sprout - stage 2, still the same for every crop."""
    return _load(STAGE1_SPRITE)


def rice_texture():
    """The milled rice icon (assets/items/plant/rice.png) - what
    game/locations/farm/scene.py's _use_rice_mill shows in the "Rice Collected!"
    banner, loaded the same way seed_texture()/stage1_texture() are rather
    than through harvested_texture(), since rice.png is the mill's own
    output and not a crop key harvested_texture() would resolve."""
    return _load(os.path.join(str(ITEMS_DIR), "plant", "rice.png"))


def water_hint_texture():
    """The droplet icon a dry, planted seed shows - see PlotTile.texture
    for why this is asked for separately from the stage sprite rather than
    baked into one of the stage images: a stage 1 tile draws BOTH the seed
    icon and this hint at once, one below the other, not one instead of
    the other."""
    return _load(WATER_HINT_SPRITE)


def stage_texture(crop_key, stage):
    """A crop's own sprite for stage 3 or 4 (sliced files "stage2"/"stage3" -
    see the module docstring for why the file names and the tile's own
    1-4 numbering are offset by one). Stages 1-2 are not handled here - they
    are always seed_texture()/stage1_texture(), regardless of crop - see
    PlotTile.texture, which is the one place that distinction matters."""
    sliced_stage = stage - 1   # tile stage 3 -> file "stage2", 4 -> "stage3"
    return _load(os.path.join(STAGES_DIR, f"{crop_key}_stage{sliced_stage}.png"))


def harvested_texture(crop_key):
    """The finished, picked icon for a crop - loose in assets/items/plant/,
    not under stages/, since it is not a growth stage: it is what the
    collection banner shows and what an inventory screen would show later."""
    return _load(os.path.join(str(ITEMS_DIR), "plant", f"{crop_key}.png"))


class PlotTile:
    """One bed of the tilled plot: empty ground, or a crop growing through
    its stages towards harvest.

    `label` is the tile's own name ("plot tile nw", from
    game/locations/farm/colliders.py's PLOT_TILES) - not shown to the player, but
    worth carrying for the same reason WanderingAnimal carries `name`: a
    debug print of a bare state machine says nothing about which one."""

    # 1 seed, 2 the shared sprout, 3 the crop's own mid-growth, 4 the crop's
    # own ready-to-harvest look - see the module docstring.
    LAST_STAGE = 4

    def __init__(self, label):
        self.label = label
        self.state = EMPTY
        self.crop = None      # a CROPS key, once planted
        self.stage = 0        # 1-4 while growing/ready; 0 when empty
        self.elapsed = 0.0    # time in the current stage
        self.watered = False  # whether THIS stage's timer is running

    @property
    def empty(self):
        return self.state == EMPTY

    @property
    def growing(self):
        return self.state == GROWING

    @property
    def ready(self):
        return self.state == READY

    def crop_info(self):
        return _CROPS_BY_KEY.get(self.crop)

    def crop_label(self):
        """The chosen crop's display name, or None if nothing is planted."""
        info = self.crop_info()
        return info.label if info else None

    def plant(self, crop):
        """Put a crop in the ground. Callers should check `empty` first -
        this does not check it itself, the same way Hen.collect_egg trusts
        its own caller rather than re-deriving egg_ready. Starts dry -
        planting and watering are two separate actions, so a freshly
        planted seed waits for water before its first stage even begins."""
        self.crop = crop
        self.state = GROWING
        self.stage = 1
        self.elapsed = 0.0
        self.watered = False

    def water(self):
        """Wet the soil, starting growth. Callers should check `growing and
        not watered` first, the same convention plant()/harvest() lean on -
        there is nothing to water on an empty bed, and a bed already
        watered has nothing more watering would do. Stays watered through
        every later stage - see the module's own WATERING note."""
        self.watered = True

    def update(self, dt):
        """Advance the growth timer - but only once watered; a dry, freshly
        planted tile simply waits at stage 1, however long that takes.
        Watering is a one-time unlock, not something that has to be redone
        per stage - `watered` is never cleared here, only by harvest().
        A no-op once READY regardless: the last stage is the end of the
        line until harvested, the same way Hen.egg_ready simply stays True
        until collect_egg() is called rather than ticking on."""
        if self.state != GROWING or not self.watered:
            return
        self.elapsed += dt
        if self.elapsed < STAGE_SECONDS:
            return
        self.elapsed = 0.0
        self.stage += 1
        if self.stage >= self.LAST_STAGE:
            self.stage = self.LAST_STAGE
            self.state = READY

    def harvest(self):
        """Take the finished crop out and reset the bed to empty, dry
        ground. Returns the CropInfo that was growing, so the caller can
        add one to the right Inventory field and show the right icon in
        the banner - taken BEFORE the tile resets, the same
        take-then-celebrate order FarmIslandScene._collect_egg already uses
        for eggs. Callers should check `ready` first, as with plant()."""
        info = self.crop_info()
        self.crop = None
        self.state = EMPTY
        self.stage = 0
        self.elapsed = 0.0
        self.watered = False
        return info

    def texture(self):
        """What this tile should be drawn with right now: nothing while
        empty, the shared seed or sprout at stages 1-2, otherwise the
        crop's own sprite for stage 3 or 4."""
        if self.empty or self.crop is None:
            return None
        if self.stage <= 1:
            return seed_texture()
        if self.stage == 2:
            return stage1_texture()
        return stage_texture(self.crop, self.stage)
