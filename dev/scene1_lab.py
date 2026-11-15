"""Scene 1 effects lab: the real Scene 1, walkable, with every visual effect
on a switch.

A test bench only - it runs Scene 1 through a subclass and changes nothing in
the game's own files. The effects themselves are the game's: tune them in
game/locations/restaurant/lighting.py (sunbeams) and RestaurantBackdrop in
game/locations/restaurant/backdrop.py (sea waves).

    python -m dev.scene1_lab

The story is skipped (you start next to the restaurant, as if back from a
trip). Walk with WASD as usual. Toggle effects with the number keys or by
clicking a row in the panel:

    1  Sea waves          the foam rolling onto the shore
    2  Sunbeams           the moving light shafts and the sun's glow
    3  Morning wash       the warm tint over the whole scene
    4  Lantern glow       the flickering halos on the lanterns
    5  Waterfalls         the animated water over the painted falls
    6  Waterfall mist     the spray drifting up from the falls
    7  Footstep dust      the puffs behind the player's boots
    8  Beam dust motes    specks floating in the sunbeams
    9  Clouds             shade passing over the sunbeams
    0  Hide / show this panel
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arcade

from game.app.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.session import GameState
from game.locations.restaurant.lighting import WARM, WASH_ALPHA
from game.locations.restaurant.scene import Scene1RestaurantScene

# (key, setting, label) in panel order.
ROWS = (
    (arcade.key.KEY_1, "waves", "Sea waves"),
    (arcade.key.KEY_2, "beams", "Sunbeams"),
    (arcade.key.KEY_3, "wash", "Morning wash"),
    (arcade.key.KEY_4, "lanterns", "Lantern glow"),
    (arcade.key.KEY_5, "waterfalls", "Waterfalls"),
    (arcade.key.KEY_6, "mist", "Waterfall mist"),
    (arcade.key.KEY_7, "footdust", "Footstep dust"),
    (arcade.key.KEY_8, "motes", "Beam dust motes"),
    (arcade.key.KEY_9, "clouds", "Clouds"),
)
NUMPAD = {getattr(arcade.key, f"NUM_{n}"): getattr(arcade.key, f"KEY_{n}") for n in range(10)}

PANEL_W, ROW_H = 330, 34
PANEL_RIGHT, PANEL_TOP = SCREEN_WIDTH - 20, SCREEN_HEIGHT - 20
NO_FOAM = arcade.SpriteList()


class Scene1Lab(Scene1RestaurantScene):
    def __init__(self):
        super().__init__(GameState(), spawn_at=Scene1RestaurantScene.START_AT)
        self.fx = {name: True for _, name, _ in ROWS}
        self.panel = True

    # -- switches ---------------------------------------------------------------
    def _toggle(self, name):
        self.fx[name] = not self.fx[name]
        self.sunbeams.wash = self.fx["wash"]
        self.sunbeams.dust = self.fx["motes"]
        self.sunbeams.clouds = self.fx["clouds"]
        for sprite in self.waterfall_sprites:
            sprite.visible = self.fx["waterfalls"]
        if self.fx["footdust"]:
            self.character.__dict__.pop("draw_dust", None)
        else:
            self.character.dust.clear()
            self.character.draw_dust = lambda: None

    def on_key_press(self, key, modifiers):
        key = NUMPAD.get(key, key)
        if not (self.pause.active or self.editor.active):
            if key == arcade.key.KEY_0:
                self.panel = not self.panel
                return
            for row_key, name, _ in ROWS:
                if key == row_key:
                    self._toggle(name)
                    return
        super().on_key_press(key, modifiers)

    def _row_at(self, x, y):
        """Which panel row a click lands on, if any (the window already hands
        mouse events over in canvas pixels)."""
        if not self.panel or not (PANEL_RIGHT - PANEL_W <= x <= PANEL_RIGHT):
            return None
        index = int((PANEL_TOP - 56 - y) // ROW_H)
        return ROWS[index][1] if 0 <= index < len(ROWS) and y <= PANEL_TOP - 56 else None

    def on_mouse_press(self, x, y, button, modifiers):
        name = None if self.pause.active or self.editor.active else self._row_at(x, y)
        if name:
            self._toggle(name)
            return
        super().on_mouse_press(x, y, button, modifiers)

    # -- the effects Scene 1 draws itself -----------------------------------------
    def on_update(self, dt):
        super().on_update(dt)
        if not self.fx["mist"]:
            self.mist.clear()

    def _draw_lanterns(self):
        if self.fx["lanterns"]:
            super()._draw_lanterns()

    def _draw_lighting(self):
        if self.fx["beams"]:
            super()._draw_lighting()
        elif self.fx["wash"]:
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                              (*WARM, WASH_ALPHA))

    # -- frame --------------------------------------------------------------------
    def on_draw(self):
        # The island draws its own foam; lend it an empty set while waves are off.
        surf = self.island.surf if self.island else None
        if surf is not None and not self.fx["waves"]:
            self.island.surf = NO_FOAM
        try:
            super().on_draw()
        finally:
            if surf is not None:
                self.island.surf = surf
        with self.window.canvas_camera.activate():
            self._draw_panel()

    def _draw_panel(self):
        if not self.panel:
            return
        left = PANEL_RIGHT - PANEL_W
        bottom = PANEL_TOP - 56 - ROW_H * len(ROWS) - 40
        arcade.draw_lrbt_rectangle_filled(left, PANEL_RIGHT, bottom, PANEL_TOP, (24, 16, 10, 205))
        arcade.draw_text("SCENE 1 EFFECTS", left + 16, PANEL_TOP - 34, (255, 226, 160), 18,
                         bold=True)
        y = PANEL_TOP - 56
        for number, (_, name, label) in enumerate(ROWS, start=1):
            on = self.fx[name]
            colour = (120, 220, 120) if on else (210, 110, 100)
            if name in ("motes", "clouds") and not self.fx["beams"]:
                colour = (150, 140, 130)          # only matters with the sunbeams on
            arcade.draw_text(f"{number}  {label}", left + 16, y - 24, (255, 246, 226), 16)
            arcade.draw_text("ON" if on else "OFF", PANEL_RIGHT - 16, y - 24, colour, 16,
                             anchor_x="right", bold=True)
            y -= ROW_H
        arcade.draw_text("number keys or click - 0 hides", left + 16, bottom + 14,
                         (200, 180, 160), 13)


def main():
    from game.app.window import GameWindow
    window = GameWindow()
    window.show_view(Scene1Lab())
    arcade.run()


if __name__ == "__main__":
    main()
