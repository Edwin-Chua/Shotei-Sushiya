"""
In-game collision editor: draw, move, resize and delete the rectangles of a
game.shared.world.collision.ColliderLayer with the mouse, then save them to JSON.

Built for the job of putting a small box on each of forty tree trunks and
along a fence line, which is miserable to do by typing coordinates and quick
to do by dragging. It edits the same objects collision reads, so what is drawn
is what is enforced - there is no export step and nothing to keep in sync.

Not a level editor and not trying to become one: rectangles only, one layer at
a time, no undo history beyond the single last deletion. The scene stays in
charge of when it is active.

USING IT
--------
  F4              open and close the editor (the scene binds this)
  left drag       on empty ground, draw a new box
                  inside a box, move it
                  on a selected box's corner, resize it
  right click     select without moving (and dismiss a drag in progress)
  T / F / P       retype the selected box: tree / fence / prop
  arrow keys      nudge the selected box one pixel
  SHIFT+arrows    nudge its far corner instead, so it grows and shrinks
  DELETE          remove the selected box
  CTRL+Z          put back the last box deleted
  CTRL+S          save the layer to its JSON file
  ESCAPE          close the editor

WHY THE SCENE FREEZES WHILE THIS IS OPEN
----------------------------------------
The editor takes the mouse and most of the keyboard, and the player would
otherwise wander off while a box is being dragged. The scene checks
`editor.active` and skips its own movement - the same shape as its existing
check for the pause overlay.
"""

import arcade

from game.shared.world.collision import (
    BUILDING,
    FENCE,
    KINDS,
    PROP,
    TREE,
    WALKABLE,
    Collider,
    type_of,
)
from game.shared.world.overlays import OverlayLibrary
from game.app.constants import OVERLAYS_DIR, SCREEN_HEIGHT, SCREEN_WIDTH
from game.shared.widgets.menu import draw_footer, draw_readable_text


class ColliderEditor:
    """Mouse editing for one ColliderLayer, drawn over the running scene."""

    # One colour per kind, so a glance says what is what. Trees green, fences
    # a timber brown, anything else grey.
    KIND_INK = {
        TREE: (120, 230, 120),
        FENCE: (235, 170, 90),
        BUILDING: (235, 120, 120),
        PROP: (190, 190, 200),
        WALKABLE: (90, 170, 255),    # opens ground up rather than blocking it
    }
    UNKNOWN_INK = (255, 90, 200)     # a kind not in KINDS - loud on purpose
    SELECTED_INK = (255, 240, 120)
    NEW_INK = (120, 220, 255)
    PANEL = (14, 18, 26, 225)

    # How near a corner counts as grabbing it rather than the box body.
    HANDLE = 16
    # Anything smaller than this in either direction is treated as a stray
    # click rather than an intended box, and dropped on release.
    LEAST_SIZE = 6

    # What a new box is called and typed. Tree first because there are the
    # most of them.
    DEFAULT_KIND = TREE

    KIND_KEYS = {arcade.key.T: TREE, arcade.key.F: FENCE,
                 arcade.key.B: BUILDING, arcade.key.P: PROP,
                 arcade.key.W: WALKABLE}
    NUDGE_KEYS = {
        arcade.key.LEFT: (-1, 0), arcade.key.RIGHT: (1, 0),
        arcade.key.UP: (0, 1), arcade.key.DOWN: (0, -1),
    }

    def __init__(self, layer, on_overlay_changed=None, overlay_dir=None,
                 overlay_art=None, default_kind=None):
        self.layer = layer
        # What a freshly drawn box is typed as. A scene that is mostly blocking
        # off painted scenery (not planting trunks) passes PROP.
        self.default_kind = default_kind or self.DEFAULT_KIND
        # Told to the scene when an object's art changes, so it can rebuild its
        # draw order. Optional: the editor works standalone without it.
        self.on_overlay_changed = on_overlay_changed
        self.overlay_dir = str(overlay_dir or OVERLAYS_DIR)
        # Shared with the scene where possible, so the alpha scan behind
        # candidates() is paid for once per file for the whole run.
        self.overlay_art = overlay_art or OverlayLibrary(self.overlay_dir)
        self.active = False
        self.selected = None
        self.status = ""
        # A drag in progress: ("new"|"move"|"resize", anchor point, the
        # collider as it was when the drag started).
        self._mode = None
        self._anchor = None
        self._origin = None
        self._draft = None          # the box being drawn, before it is added
        self._deleted = None        # one level of undo for a deletion
        self._dirty = False         # edited since the last save

    # -- opening and closing --------------------------------------------------
    def toggle(self):
        self.active = not self.active
        self._cancel_drag()
        if self.active:
            counts = self.layer.count_by_kind()
            self.status = (f"editing {len(self.layer)} colliders  "
                           + "  ".join(f"{k}:{n}" for k, n in counts.items()))
        return self.active

    def _cancel_drag(self):
        self._mode = self._anchor = self._origin = self._draft = None

    # -- mouse ----------------------------------------------------------------
    def on_mouse_press(self, x, y, button, modifiers):
        """True if the editor took the click."""
        if not self.active:
            return False
        if button == arcade.MOUSE_BUTTON_RIGHT:
            self._cancel_drag()
            self.selected = self.layer.pick(x, y)
            self.status = ("selected " + self._describe(self.selected)
                           if self.selected else "nothing there")
            return True
        if button != arcade.MOUSE_BUTTON_LEFT:
            return False

        corner = self._corner_at(x, y)
        if corner is not None:
            self._mode, self._anchor, self._origin = "resize", corner, self.selected
            return True

        hit = self.layer.pick(x, y)
        if hit is not None:
            self.selected = hit
            self._mode, self._anchor, self._origin = "move", (x, y), hit
            self.status = "moving " + self._describe(hit)
            return True

        # Empty ground: start a new box. Held as a draft until release, so a
        # click that turns out to be a click and not a drag leaves nothing.
        down = SCREEN_HEIGHT - y
        self._mode, self._anchor = "new", (x, y)
        self._draft = Collider(self.default_kind, self._next_label(
            self.default_kind), x, down, x, down)
        self.status = "drawing"
        return True

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if not self.active or self._mode is None:
            return False
        if self._mode == "new":
            anchor_x, anchor_y = self._anchor
            self._draft = Collider(
                self._draft.kind, self._draft.label,
                anchor_x, SCREEN_HEIGHT - anchor_y, x, SCREEN_HEIGHT - y)
        elif self._mode == "move" and self._origin is not None:
            anchor_x, anchor_y = self._anchor
            moved = self._origin.moved_by(x - anchor_x, y - anchor_y)
            self.selected = self.layer.replace(self.selected, moved)
        elif self._mode == "resize" and self._origin is not None:
            self.selected = self.layer.replace(
                self.selected, self._resized(self.selected, self._anchor, x, y))
        self._dirty = True
        return True

    def on_mouse_release(self, x, y, button, modifiers):
        if not self.active or self._mode is None:
            return False
        if self._mode == "new" and self._draft is not None:
            box = self._draft.normalised()
            if box.width >= self.LEAST_SIZE and box.height >= self.LEAST_SIZE:
                self.selected = self.layer.add(box)
                self._dirty = True
                self.status = "added " + self._describe(self.selected)
            else:
                self.status = "too small - discarded"
        self._cancel_drag()
        return True

    def _corner_at(self, x, y):
        """Which corner of the selected box the pointer is on, as a
        (horizontal, vertical) pair of edge names, or None."""
        if self.selected is None:
            return None
        left, right, bottom, top = self.selected.lrbt
        near_x = ("left" if abs(x - left) <= self.HANDLE
                  else "right" if abs(x - right) <= self.HANDLE else None)
        near_y = ("bottom" if abs(y - bottom) <= self.HANDLE
                  else "top" if abs(y - top) <= self.HANDLE else None)
        if near_x and near_y:
            return (near_x, near_y)
        return None

    @staticmethod
    def _resized(collider, corner, x, y):
        """The collider with the dragged corner put under the pointer. The
        opposite corner stays where it is, which is how every drawing program
        behaves."""
        horizontal, vertical = corner
        down = SCREEN_HEIGHT - y
        bounds = {"left": collider.left, "right": collider.right,
                  "top": collider.top, "bottom": collider.bottom}
        bounds[horizontal] = round(x)
        # lrbt's "bottom" is the y-down `bottom` field and "top" the `top`
        # field, so the vertical edge name maps straight across.
        bounds["bottom" if vertical == "bottom" else "top"] = round(down)
        return Collider(collider.kind, collider.label, **bounds)

    def _next_label(self, kind):
        """A unique-ish name, so the debug view has something to print. Counted
        off how many of that kind already exist rather than tracking a
        sequence, which keeps it stable across a reload."""
        return f"{kind} {len(self.layer.of_kind(kind)) + 1}"

    # -- keyboard -------------------------------------------------------------
    def on_key_press(self, key, modifiers):
        """True if the editor took the key."""
        if not self.active:
            return False
        control = modifiers & arcade.key.MOD_CTRL
        shift = modifiers & arcade.key.MOD_SHIFT

        if key == arcade.key.ESCAPE:
            self.active = False
            self._cancel_drag()
            return True
        if control and key == arcade.key.S:
            self._save()
            return True
        if control and key == arcade.key.Z:
            self._undo_delete()
            return True
        if key in (arcade.key.DELETE, arcade.key.BACKSPACE):
            self._delete_selected()
            return True
        if key in self.KIND_KEYS and self.selected is not None:
            kind = self.KIND_KEYS[key]
            from dataclasses import replace as _replace
            self.selected = self.layer.replace(
                self.selected, _replace(self.selected, kind=kind,
                                        label=self._next_label(kind)))
            self._dirty = True
            self.status = "now " + self._describe(self.selected)
            return True
        if key == arcade.key.O:
            if self.selected is None:
                # Said out loud rather than ignored: a key that silently does
                # nothing reads as a broken key.
                self.status = "select an object first, then press O"
            else:
                self._cycle_overlay()
            return True
        if key in self.NUDGE_KEYS and self.selected is not None:
            dx, dy = self.NUDGE_KEYS[key]
            if shift:
                # Grow or shrink: move the far edges only.
                from dataclasses import replace as _replace
                edited = _replace(self.selected,
                                  right=self.selected.right + dx,
                                  bottom=self.selected.bottom - dy)
            else:
                edited = self.selected.moved_by(dx, dy)
            self.selected = self.layer.replace(self.selected, edited)
            self._dirty = True
            return True
        # Swallow everything else while open, so stray keys cannot drive the
        # player around behind the editor.
        return True

    def _overlay_choices(self, collider):
        """The overlay files this object could actually use, plus "" for none.

        Filtered and ordered by the library: only art whose opaque region
        covers the object, kind-matching names first. That is deliberately
        narrow. A full-map overlay paints its subject at one fixed spot, so
        handing a tree the barn's overlay changes nothing visible near the
        tree - it just quietly draws the barn a second time. Refusing the
        assignment is better than letting it look like the key did nothing."""
        return [""] + self.overlay_art.candidates(collider)

    def _cycle_overlay(self):
        """Step the selected object through the overlay art it could use.

        Refused for a kind the registry says cannot carry art - a fence rail
        is too thin to hide anyone behind, so letting one take a canopy would
        only produce a puzzle later."""
        from dataclasses import replace as _replace

        if not type_of(self.selected.kind).supports_overlay:
            self.status = (f"{self.selected.kind} cannot have an overlay "
                           "(see OBJECT_TYPES)")
            return
        choices = self._overlay_choices(self.selected)
        if len(choices) == 1:
            available = self.overlay_art.available()
            if not available:
                self.status = f"no *_overlay.png files in {self.overlay_dir}"
            else:
                self.status = (f"no overlay art covers {self.selected.obj_id} - "
                               f"{len(available)} file(s) exist but none is "
                               "painted here")
            return
        current = self.selected.overlay if self.selected.overlay in choices else ""
        nxt = choices[(choices.index(current) + 1) % len(choices)]
        self.selected = self.layer.replace(self.selected,
                                           _replace(self.selected, overlay=nxt))
        self._dirty = True
        self.status = (f"{self.selected.obj_id} overlay = {nxt or 'none'}"
                       f"   ({len(choices) - 1} available)")
        if self.on_overlay_changed:
            self.on_overlay_changed()

    def _delete_selected(self):
        if self.selected is None:
            self.status = "nothing selected"
            return
        self._deleted = self.selected
        self.layer.remove(self.selected)
        self.status = "deleted " + self._describe(self.selected) + "  (CTRL+Z)"
        self.selected = None
        self._dirty = True

    def _undo_delete(self):
        if self._deleted is None:
            self.status = "nothing to put back"
            return
        self.selected = self.layer.add(self._deleted)
        self.status = "restored " + self._describe(self.selected)
        self._deleted = None
        self._dirty = True

    def _save(self):
        try:
            where = self.layer.save()
        except (OSError, ValueError) as broken:
            self.status = f"could not save ({broken})"
            return
        self._dirty = False
        self.status = f"saved {len(self.layer)} colliders to {where}"

    # -- drawing --------------------------------------------------------------
    def _ink(self, collider):
        if collider.kind not in KINDS:
            return self.UNKNOWN_INK
        return self.KIND_INK[collider.kind]

    def _describe(self, collider):
        if collider is None:
            return "nothing"
        art = f" art={collider.overlay}" if collider.overlay else ""
        return (f"{collider.obj_id} {collider.label} [{collider.kind}] "
                f"{collider.left},{collider.top} "
                f"{collider.width}x{collider.height}{art}")

    def draw_colliders(self, show_labels=True):
        """Every obstacle as an outline, coloured by kind.

        Split out from draw() so the scene's own debug view (F3) can show the
        obstacles without the editor being open."""
        for collider in self.layer:
            left, right, bottom, top = collider.lrbt
            ink = self._ink(collider)
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, ink, 2)
            if show_labels:
                # A star marks an object carrying overlay art, so it is
                # obvious at a glance which trees are wired up and which are
                # still collision-only.
                star = " *" if collider.has_overlay else ""
                draw_readable_text(f"{collider.obj_id}{star}",
                                   left + 4, top + 4, ink, font_size=12)

    def draw(self):
        """The editor proper: obstacles, the selection and its handles, the
        box being drawn, and the help line. Nothing when closed."""
        if not self.active:
            return
        self.draw_colliders()

        if self.selected is not None:
            left, right, bottom, top = self.selected.lrbt
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top,
                                               self.SELECTED_INK, 3)
            for corner_x in (left, right):
                for corner_y in (bottom, top):
                    arcade.draw_circle_filled(corner_x, corner_y, 6,
                                              self.SELECTED_INK)

        if self._draft is not None:
            left, right, bottom, top = self._draft.normalised().lrbt
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top,
                                               self.NEW_INK, 2)

        self._draw_help()

    def _draw_help(self):
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH,
                                          SCREEN_HEIGHT - 132,
                                          SCREEN_HEIGHT - 40, self.PANEL)
        unsaved = "  *unsaved*" if self._dirty else ""
        draw_readable_text(f"COLLIDER EDITOR{unsaved}", 24,
                           SCREEN_HEIGHT - 74, self.SELECTED_INK,
                           font_size=20)
        draw_readable_text(self.status, 320, SCREEN_HEIGHT - 72,
                           (225, 232, 240), font_size=15)
        draw_readable_text(
            "drag empty ground = new   drag inside = move   drag a corner = "
            "resize   T/F/B/P retype   W = walkable (opens ground)   O cycle overlay   arrows nudge "
            "(SHIFT resize)",
            24, SCREEN_HEIGHT - 104, (190, 200, 214), font_size=14)
        draw_footer("DELETE remove - CTRL+Z undo delete - CTRL+S save - "
                    "F4/ESCAPE close editor")
