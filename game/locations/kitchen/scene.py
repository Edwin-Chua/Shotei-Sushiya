"""
Main kitchen scene
"""

import arcade

from dev.collider_editor import ColliderEditor
from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.session import GameState
from game.gameplay import GameplayScene
from game.locations.kitchen import layout
from game.locations.kitchen.backdrop import get_kitchen_backdrop
from game.locations.kitchen.character import KitchenCharacter
from game.locations.kitchen.depth import get_depth_pieces
from game.locations.kitchen.geometry import flip_points, foot_box
from game.shared.player.art import get_character_art
from game.shared.player.controls import JUMP
from game.shared.widgets.menu import draw_footer, draw_readable_text
from game.shared.world.collision import PROP, ColliderLayer


class KitchenScene(GameplayScene):
    """Scene 4: the restaurant kitchen on the evening of the family dinner."""

    FOOTER = "WASD walk - SPACE hop - F1 floor mask - F4 edit props - ESCAPE pause"

    # Behind the letterboxed canvas, and the whole floor if the picture is
    # missing.
    FLOOR = (46, 30, 20)
    # Where the boots may go when there is no picture to read a floor from
    # (left, bottom, right, top; y UP).
    FALLBACK_AREA = (120, 160, 1640, 680)

    MASK_KEY = arcade.key.F1
    EDITOR_KEY = arcade.key.F4

    # F1 debug inks
    PIECE_INK = (110, 170, 255)
    FRONT_INK = (255, 70, 230)
    ANCHOR_INK = (255, 214, 96)
    STAND_INK = (255, 255, 255)
    SPOT_INK = (120, 230, 160)
    LANTERN_INK = (255, 150, 70)
    FEET_INK = (90, 240, 255)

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

    # ======================================================================
    # Lifecycle
    # ======================================================================
    def on_show_view(self):
        # Also runs on every return from the pause overlay's Settings and
        # Guide screens, so it only sets things that are safe to repeat.
        arcade.set_background_color(self.FLOOR)

    def on_hide_view(self):
        """The kitchen owns no sounds yet. Drop held keys so nothing is still
        walking when the view comes back."""
        self.controls.clear()

    # ======================================================================
    # Where the boots may go
    # ======================================================================
    def _standable(self, x, y):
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
    # Input
    # ======================================================================
    def on_key_press(self, key, modifiers):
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
        if self.controls.on_key_press(key) == JUMP:
            self.character.jump()

    def on_mouse_motion(self, x, y, dx, dy):
        if self.editor.active:
            return
        self.pause.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.editor.on_mouse_press(x, y, button, modifiers):
            return
        self.pause.on_mouse_press(x, y, button, modifiers)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.editor.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_release(self, x, y, button, modifiers):
        self.editor.on_mouse_release(x, y, button, modifiers)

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
    def on_update(self, dt):
        # Frozen while paused, and while the editor is up: a box being dragged
        # should not also be walked away from.
        if self.pause.active or self.editor.active:
            return
        self.elapsed += dt
        self.controls.update(dt)
        dx, dy = self.controls.direction
        self.character.walk(dx, dy, dt, can_stand=self.can_stand)
        self.character.update_animation(dt)

    def pieces_hiding_player(self):
        """The furniture pieces the player is standing behind right now."""
        feet_x, feet_y = self.character.feet
        return [piece for piece in self.depth_pieces if piece.hides(feet_x, feet_y)]

    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            if self.backdrop is not None:
                self.backdrop.draw(self.elapsed)
            else:
                arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                                  self.FLOOR)
            self._draw_player_and_furniture()
            if (self.show_mask or self.editor.active) and self.mask_overlay:
                self.mask_overlay.draw()
            if self.show_mask:
                self._draw_layout_debug()
            draw_footer(self.FOOTER)
            self.editor.draw()
            self.pause.draw()

    def _draw_player_and_furniture(self):
        """The player, then every piece of furniture he is behind.

        A piece he is in front of needs no drawing at all: it is already in
        the painted background, and he is drawn over it. A piece he is behind
        is laid back down on top of him, back to front, so a nearer piece
        covers a farther one."""
        hiding = self.pieces_hiding_player()
        self.character.draw_shadow()
        self.characters.draw(pixelated=True)
        for piece in hiding:
            piece.draw()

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
        for x, y in layout.LANTERNS:
            arcade.draw_circle_outline(x, y, 16, self.LANTERN_INK, 2)
        left, bottom, right, top = layout.SHOJI_WINDOW
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, self.LANTERN_INK, 2)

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
