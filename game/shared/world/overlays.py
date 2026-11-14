"""
Foreground overlay art: the second copy of a thing already painted into the
map, drawn over the player when he stands behind it.

An overlay is invisible almost all the time. The map already contains the
barn, the rice mill and every tree; an overlay is those same pixels on a
transparent background, laid back down on top. Nothing changes until the
player walks behind the object, at which point the scene draws him first and
the overlay second, and the object hides him.

TWO LAYOUTS
-----------
FULL_MAP   A transparent copy of the whole map with one object painted at its
           own position. Needs no placing: sized to the canvas it lands pixel
           for pixel on the copy already in the background. Easy to export
           (hide every layer but one and save the same canvas) and wasteful in
           memory, since almost all of it is empty.

SPRITE     Just the object, cropped, carrying its own position. Small, and
           several can share one texture, but the position has to be right.

Both end up as a SpriteList drawn inside the scene's canvas camera, so both
follow the map under window scaling, fullscreen and a camera move.

WHY THE LIBRARY EXISTS
----------------------
Textures are cached per file. Two objects referencing one file - two cropped
trees from the same sprite, say - load the image once. The SpriteList per
object is still separate, because each object is drawn at its own moment in
the frame depending on where the player is standing.
"""

import os

import arcade
import numpy as np
from PIL import Image

from game.shared.art import make_sprite
from game.shared.world.collision import FULL_MAP, SPRITE
from game.app.constants import OVERLAYS_DIR, SCREEN_HEIGHT, SCREEN_WIDTH


class OverlayLibrary:
    """Loads and caches overlay textures, and builds one SpriteList per
    object that has overlay art."""

    def __init__(self, base_dir=None):
        self.base_dir = str(base_dir or OVERLAYS_DIR)
        self._textures = {}
        self._bounds = {}
        self._missing = set()

    # -- what is actually painted in a file -----------------------------------
    def opaque_bounds(self, name):
        """Where an overlay's art actually is, as (left, top, right, bottom)
        in canvas pixels with y DOWNWARDS. None if the file is missing or
        wholly transparent.

        Read from the alpha channel, once per file. This is what makes it
        possible to tell whether a full-map overlay belongs to a given object:
        the art in a full-map overlay is at a fixed position, so if its opaque
        region is nowhere near the object it is attached to, the assignment is
        simply wrong."""
        if name in self._bounds:
            return self._bounds[name]
        path = self.resolve(name)
        if not os.path.isfile(path):
            return None
        image = Image.open(path).convert("RGBA")
        opaque = np.asarray(image)[..., 3] > 24
        if not opaque.any():
            self._bounds[name] = None
            return None
        rows, cols = np.nonzero(opaque)
        zoom = max(SCREEN_WIDTH / image.width, SCREEN_HEIGHT / image.height)
        self._bounds[name] = (round(int(cols.min()) * zoom),
                              round(int(rows.min()) * zoom),
                              round(int(cols.max()) * zoom),
                              round(int(rows.max()) * zoom))
        return self._bounds[name]

    # How much of an object's own rectangle the art has to actually cover
    # before the art is accepted as belonging to it.
    LEAST_COVERAGE = 0.10

    # How far a channel may differ before a pixel counts as not matching the
    # map, and the share of matching pixels a usable overlay needs. An overlay
    # is a second copy of the map, so almost every opaque pixel should match;
    # JPEG-ish rounding and a stray anti-aliased edge are fine, a different
    # drawing is not.
    MATCH_TOLERANCE = 16
    LEAST_MATCHING = 0.95

    # An overlay holds ONE object, so it is nearly all transparent - the barn,
    # the largest, is 3% of the canvas. Art above this share is not an overlay
    # at all but a copy of the map with its background left in, and drawing it
    # hides everything underneath: the player, the livestock, the lot.
    #
    # It has to be checked separately from the pixel match, because such a file
    # PASSES the match test perfectly - it really is an exact copy of the map.
    # That is precisely what makes it dangerous, and why it went unnoticed until
    # the chickens vanished behind one.
    MOST_OPAQUE = 0.50

    def verify(self, name, background_path):
        """Does this overlay actually line up with the map it is drawn over?

        Returns a dict: ok, reason, size, opaque, mean_diff, matching.

        Lives here rather than in the tools because two of them were asking the
        same question with their own copies of the arithmetic and their own
        tolerance constants - which is two things to keep in step and one place
        for them to disagree. The scene never calls this; it is for the asset
        pipeline."""
        path = self.resolve(name)
        result = {"ok": False, "reason": "", "size": None, "opaque": 0.0,
                  "mean_diff": None, "matching": None}
        if not os.path.isfile(path):
            result["reason"] = "not found"
            return result
        image = Image.open(path).convert("RGBA")
        result["size"] = image.size
        background = np.asarray(
            Image.open(background_path).convert("RGB")).astype(np.int16)
        if (image.height, image.width) != background.shape[:2]:
            result["reason"] = (
                f"{image.size} is not the map's layout "
                f"({background.shape[1]}x{background.shape[0]}) - re-export at "
                "the map's own canvas size")
            return result
        art = np.asarray(image)
        mask = art[..., 3] > 24
        result["opaque"] = float(mask.mean())
        if not mask.any():
            result["reason"] = "no opaque pixels at all"
            return result
        apart = np.abs(art[..., :3].astype(np.int16) - background)
        result["mean_diff"] = float(apart[mask].mean())
        result["matching"] = float(
            ((apart.max(axis=2) <= self.MATCH_TOLERANCE) & mask).sum()
            / mask.sum())
        if result["opaque"] > self.MOST_OPAQUE:
            result["reason"] = (
                f"{result['opaque']:.0%} of the image is opaque - this is a copy "
                "of the map with its background left in, not an overlay. Drawn "
                "as one it hides everything under it. Re-export with only the "
                "object visible and the rest transparent.")
            return result
        # bool(), not a numpy bool: `np.bool_(False) is False` is False, which
        # quietly breaks any caller that tallies with `is False`.
        result["ok"] = bool(result["matching"] >= self.LEAST_MATCHING)
        if not result["ok"]:
            result["reason"] = (
                "not a copy of what the map shows - re-export from the same "
                "source as the island art, same canvas, no resizing")
        return result

    def coverage(self, collider, name):
        """What fraction of the object's rectangle this art actually paints.

        The precise form of the question a bounding box only approximates. An
        overlay can hide the player standing at an object only if it has opaque
        pixels there, so that is what is measured - the art sampled over the
        object's own rectangle, not over the art's overall extent. A tree
        standing next to the barn overlaps the barn art's bounding box while
        having none of the barn painted on its trunk; this tells the two
        apart."""
        path = self.resolve(name)
        if not os.path.isfile(path):
            return 0.0
        key = ("cov", name, collider.left, collider.top,
               collider.right, collider.bottom)
        if key in self._bounds:
            return self._bounds[key]
        image = Image.open(path).convert("RGBA")
        zoom = max(SCREEN_WIDTH / image.width, SCREEN_HEIGHT / image.height)
        # The object's rectangle back in the art's own pixels.
        x0 = max(0, min(int(collider.left / zoom), image.width - 1))
        x1 = max(x0 + 1, min(int(collider.right / zoom) + 1, image.width))
        y0 = max(0, min(int(collider.top / zoom), image.height - 1))
        y1 = max(y0 + 1, min(int(collider.bottom / zoom) + 1, image.height))
        patch = np.asarray(image)[y0:y1, x0:x1, 3] > 24
        value = float(patch.mean()) if patch.size else 0.0
        self._bounds[key] = value
        return value

    def fits(self, collider, name):
        """Whether this overlay file could plausibly belong to this object.

        Only meaningful for full-map overlays, where the art's position is
        fixed: the art has to actually be painted over the object. A sprite
        overlay carries its own position, so any file can belong to any object
        and this always allows it.

        Used to stop a tree being handed the barn's canopy - a mistake that is
        invisible on screen, because the barn's art is painted somewhere else
        entirely, so it looks like nothing happened at all."""
        # Art that covers most of the canvas is refused outright, whatever its
        # mode: it would pass the coverage test below for every object on the
        # map and then hide the lot. See MOST_OPAQUE.
        if self.opaque_share(name) > self.MOST_OPAQUE:
            return False
        if collider.overlay_mode != FULL_MAP:
            return True
        return self.coverage(collider, name) >= self.LEAST_COVERAGE

    def opaque_share(self, name):
        """What fraction of an overlay file is actually painted, cached."""
        key = ("share", name)
        if key in self._bounds:
            return self._bounds[key]
        path = self.resolve(name)
        if not os.path.isfile(path):
            self._bounds[key] = 0.0
            return 0.0
        alpha = np.asarray(Image.open(path).convert("RGBA"))[..., 3] > 24
        self._bounds[key] = float(alpha.mean())
        return self._bounds[key]

    def available(self):
        """Every overlay file in the folder, as paths relative to it.

        Still walks subfolders, so art may be filed by type without anything
        here changing, and matches any PNG with "_overlay" in its name rather
        than only ones ending in "_overlay.png", so a numbered series like
        tree_overlay_2.png is picked up too."""
        found = []
        for root, _dirs, files in os.walk(self.base_dir):
            for name in files:
                low = name.lower()
                if low.endswith(".png") and "_overlay" in low:
                    relative = os.path.relpath(os.path.join(root, name),
                                               self.base_dir)
                    found.append(relative.replace(os.sep, "/"))
        return sorted(found)

    def candidates(self, collider):
        """The overlay files that could belong to this object, best first.

        Files whose art covers the object, ordered so anything named after the
        object's own kind comes first - so pressing the cycle key on a tree
        offers a tree's canopy before anything else."""
        kind = collider.kind.lower()
        fitting = [name for name in self.available() if self.fits(collider, name)]
        return sorted(fitting, key=lambda n: (kind not in n.lower(), n))

    def resolve(self, name):
        """An overlay's file path.

        Names in the data file are relative to the overlay folder, normally
        just a file name: "tree_overlay.png".

        If the stored name does not resolve, the folder is searched for a file
        of the same base name. That is what lets art be reorganised without
        breaking every entry that already referenced it - a path saved as
        "trees/tree_overlay.png" before the art was gathered into one folder
        still finds it. Worth having because the alternative is a canopy that
        silently stops drawing, which looks like a depth-sorting bug rather
        than a missing file."""
        if os.path.isabs(name):
            return name
        direct = os.path.join(self.base_dir, name)
        if os.path.isfile(direct):
            return direct
        wanted = os.path.basename(name).lower()
        for relative in self.available():
            if os.path.basename(relative).lower() == wanted:
                return os.path.join(self.base_dir, relative)
        return direct

    def texture(self, name):
        """The texture for an overlay file, loaded once. None if it is not
        there - a missing canopy should cost the tree its overlay, not stop
        the scene opening - and reported once rather than every frame."""
        if name in self._textures:
            return self._textures[name]
        path = self.resolve(name)
        if not os.path.isfile(path):
            if name not in self._missing:
                self._missing.add(name)
                print(f"{os.path.relpath(path)} not found - "
                      "no overlay for the objects referencing it.")
            return None
        texture = arcade.load_texture(path)
        self._textures[name] = texture
        return texture

    def sprites_for(self, collider):
        """One object's overlay as a SpriteList, or None if it has no art.

        Kept per object rather than merged into one list per file, because the
        whole point is that each object is drawn at its own point in the frame
        - before the player if he is in front of it, after if he is behind."""
        if not collider.has_overlay:
            return None
        # Refuse art that is mostly opaque. Loading it would draw a copy of the
        # whole map over the player and the livestock, which on screen looks
        # like the sprites have stopped rendering rather than like a bad file.
        share = self.opaque_share(collider.overlay)
        if share > self.MOST_OPAQUE:
            print(f"{collider.obj_id}: {collider.overlay} is {share:.0%} "
                  "opaque - not an overlay, skipped. Re-export with only the "
                  "object visible (see tools/check_overlay.py).")
            return None
        texture = self.texture(collider.overlay)
        if texture is None:
            return None

        sprites = arcade.SpriteList()
        if collider.overlay_mode == FULL_MAP:
            # Sized to the canvas, centred. The art is drawn to the map's own
            # layout, which is exactly 16:9, so this reproduces the
            # cover-crop the background itself goes through.
            sprite = make_sprite(texture, SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
            sprite.width = SCREEN_WIDTH
            sprite.height = SCREEN_HEIGHT
        elif collider.overlay_mode == SPRITE:
            # Positioned art: the stored point is the sprite's centre in
            # canvas pixels with y DOWNWARDS, so it is flipped into Arcade's
            # y-up here - the one place that conversion is needed.
            sprite = make_sprite(texture,
                                 collider.overlay_x,
                                 SCREEN_HEIGHT - collider.overlay_y,
                                 scale=collider.overlay_scale)
        else:
            print(f"{collider.obj_id}: unknown overlay mode "
                  f"'{collider.overlay_mode}' - skipped.")
            return None
        sprites.append(sprite)
        return sprites

    def layers_for(self, layer):
        """Every overlay-bearing object in a ColliderLayer, as
        (collider, SpriteList) pairs, back to front.

        The scene turns these into its depth layers. Objects whose art is
        missing are dropped here rather than carried as empty lists, so the
        scene's draw loop has nothing to guard against."""
        built = []
        for collider in layer.with_overlays():
            sprites = self.sprites_for(collider)
            if sprites is not None:
                built.append((collider, sprites))
        return built
