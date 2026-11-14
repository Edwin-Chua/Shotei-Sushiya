"""Farm collection artwork."""

import os

import arcade

from game.app.constants import ITEMS_DIR, PROJECT_DIR


from game.shared.art import build_texture

_EGG_TEXTURE = None

# The hand-drawn egg sprite for the collection popup. A drawn asset now
# exists (assets/items/animal/egg.png); the earlier procedural placeholder
# built with build_texture() is gone, so if that file is ever removed this
# falls back to the fallback path below rather than silently drawing nothing.
EGG_SPRITE = os.path.join(str(ITEMS_DIR), "animal", "egg.png")

# A small procedural egg icon used when the authored artwork is missing.
EGG_GRID = [
    "..DDDD..",
    ".DWWWWD.",
    "DWWWWWWD",
    "DWWWWWWD",
    "DWWWWWWD",
    ".DWWWWD.",
    "..DDDD..",
]
EGG_PALETTE = {
    "D": (196, 154, 92, 255),    # shell outline, a warm brown
    "W": (250, 236, 208, 255),   # the shell itself
}


def egg_texture():
    """The egg icon for the collection popup: the drawn sprite if it is
    there, a small procedural placeholder if it is not - the same
    missing-asset fallback pattern every other drawn asset in this project
    uses, so a fresh checkout without art still runs."""
    global _EGG_TEXTURE
    if _EGG_TEXTURE is None:
        if os.path.isfile(EGG_SPRITE):
            _EGG_TEXTURE = arcade.load_texture(EGG_SPRITE)
        else:
            print(f"{os.path.relpath(EGG_SPRITE, PROJECT_DIR)} not found - "
                  "using a procedural placeholder icon.")
            _EGG_TEXTURE = build_texture("egg_icon", EGG_GRID, EGG_PALETTE,
                                         scale=12)
    return _EGG_TEXTURE
