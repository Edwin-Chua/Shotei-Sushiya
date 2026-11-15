"""The sailing cutscene between islands (about five seconds, skippable).

Timeline (the dark moments add up to about 1.5 seconds):
  1. a circle closes onto the player on the island being left (0.5 s)
  2. the archipelago map fades in (0.25 s)
  3. a little sailing boat follows a curved route from the origin island's
     dock to the destination's, with a wake behind it, a dotted trail and
     the boat-sailing sound; cloud shadows and seagulls drift over the sea
  4. the boat settles at the destination with a splash; if the island is
     still loading in the background, the boat waits there, bobbing
  5. the map fades to black (0.25 s), the destination scene opens, and a
     circle grows from the player to the whole screen (0.5 s)

Everything is existing art: the map (assets/backgrounds/archipelago_map.png),
the empty-boat row of the postman's boat sheet, and the wake and splash rows
of the boat-water sheet. ENTER, SPACE, ESC or a click skips to the arrival.
"""

import math

import arcade
from PIL import Image, ImageOps

from game.app.constants import ARCHIPELAGO_MAP, ASSETS_DIR, CHARACTERS_DIR, SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.travel import ISLANDS, build_scene, focus, warm_up
from game.shared.audio import create_boat_sail_sound, stop_music
from game.shared.iris import draw_iris, ease, full_radius
from game.shared.journal.documents import MAP_ISLANDS
from game.shared.widgets import panel

# Where each island's dock is on the map image, as fractions (y up), and a
# bend point for each route so the boat sails around islands, not over them.
# Momoshima's dock is Captain Hook's jetty on its east side - every boat to
# or from the fishing island ties up there - so its routes run between the
# restaurant's island and the farm's to the farm, and down round the
# restaurant's west side to its dock.
DOCKS = {"home": (0.555, 0.10), "farming": (0.875, 0.49), "fishing": (0.36, 0.60)}
BENDS = {frozenset(("home", "farming")): (0.86, 0.20),
         frozenset(("home", "fishing")): (0.31, 0.10),
         frozenset(("fishing", "farming")): (0.62, 0.47)}

MAP_SCALE = 1.7                 # the 1120x550 map drawn at 1904x935
BOAT_HEIGHT = 112
SNAPSHOT_FADE, MAP_FADE, SAIL, SETTLE, FADE_OUT = 0.5, 0.25, 3.2, 0.6, 0.25
IRIS_OPEN = 0.5


def _sheet_cells(path, cols, rows, row, mirror):
    """One row of a sprite sheet as textures trimmed to their content."""
    sheet = Image.open(path).convert("RGBA")
    cell_w, cell_h = sheet.width / cols, sheet.height / rows
    frames = []
    for col in range(cols):
        box = (round(col * cell_w), round(row * cell_h),
               round((col + 1) * cell_w), round((row + 1) * cell_h))
        cell = sheet.crop(box)
        solid = cell.getchannel("A").point(lambda a: 255 if a > 96 else 0)
        bounds = solid.getbbox()
        if bounds:
            cell = cell.crop(bounds)
        if mirror:
            cell = ImageOps.mirror(cell)
        frames.append(arcade.Texture(cell, hash=f"sail-{path.name}-{row}-{col}-{mirror}"))
    return frames


class SailingScene(arcade.View):
    def __init__(self, state, origin, destination, snapshot=None, leaving_from=None):
        super().__init__()
        self.state = state
        # Where the closing circle centres: the player on the island being left.
        self.leaving_from = leaving_from or (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        # Load the destination's slow parts while the boat sails.
        self.loading = warm_up(destination)
        self.origin = origin if origin in DOCKS else "home"
        self.destination = destination
        self.snapshot = snapshot
        self.t = 0.0 if snapshot is not None else SNAPSHOT_FADE
        self.done = False
        self.wait = 0.0
        self.destination_scene = None
        self.map = arcade.load_texture(ARCHIPELAGO_MAP)
        width, height = self.map.width * MAP_SCALE, self.map.height * MAP_SCALE
        self.map_box = ((SCREEN_WIDTH - width) / 2, (SCREEN_HEIGHT - height) / 2, width, height)

        self.start, self.bend, self.end = (self._point(DOCKS[self.origin]),
                                           self._point(BENDS.get(frozenset((self.origin, destination)),
                                                                 self._midpoint(origin, destination))),
                                           self._point(DOCKS[destination]))
        heading_right = self.end[0] >= self.start[0]
        boat_sheet = CHARACTERS_DIR / "postman" / "postman-boat-sheet.png"
        water_sheet = ASSETS_DIR / "effects" / "boat-water-sheet.png"
        # The art faces left; mirror it when sailing to the right.
        self.boat = _sheet_cells(boat_sheet, 4, 3, 2, heading_right)
        self.wake = _sheet_cells(water_sheet, 6, 3, 1, heading_right)
        self.splash = _sheet_cells(water_sheet, 6, 3, 2, False)
        self.heading_right = heading_right
        self.sound = create_boat_sail_sound()
        self.caption = f"Sailing to {ISLANDS[destination].name}"

    # -- geometry -------------------------------------------------------------
    def _point(self, fraction):
        left, bottom, width, height = self.map_box
        return left + fraction[0] * width, bottom + fraction[1] * height

    @staticmethod
    def _midpoint(a, b):
        (ax, ay), (bx, by) = DOCKS.get(a, (0.5, 0.5)), DOCKS.get(b, (0.5, 0.5))
        return ((ax + bx) / 2, (ay + by) / 2)

    def _route(self, u):
        """A point along the curved route, u from 0 to 1."""
        (x0, y0), (x1, y1), (x2, y2) = self.start, self.bend, self.end
        a, b, c = (1 - u) ** 2, 2 * (1 - u) * u, u ** 2
        return a * x0 + b * x1 + c * x2, a * y0 + b * y1 + c * y2

    def _progress(self):
        """0..1 along the route, eased in and out."""
        u = min(max((self.t - SNAPSHOT_FADE - MAP_FADE) / SAIL, 0.0), 1.0)
        return u * u * (3 - 2 * u)

    # -- lifecycle ------------------------------------------------------------
    def on_show_view(self):
        arcade.set_background_color((20, 40, 52))
        stop_music()

    def on_update(self, dt):
        if self.done:
            return
        docked = SNAPSHOT_FADE + MAP_FADE + SAIL + SETTLE
        if self.t >= docked and self.destination_scene is None:
            if self._still_loading():
                self.wait += dt      # bob at the dock until the island has loaded
                return
            # Build the island while the map is still on screen, so the short
            # pause this takes shows the map rather than a black screen.
            self.state.island = self.destination
            self.destination_scene = build_scene(self.destination, self.state)
            return
        self.t += min(dt, 1 / 30)     # a slow frame never skips a fade
        sailing = SNAPSHOT_FADE <= self.t < docked
        self.sound.set_active(sailing)
        if self.t >= docked + FADE_OUT:
            self._arrive()

    @property
    def clock(self):
        """Animation time: keeps running while the boat waits at the dock."""
        return self.t + self.wait

    def _still_loading(self):
        return self.loading is not None and self.loading.is_alive()

    def _arrive(self):
        self.done = True
        self.sound.stop()
        scene = self.destination_scene or build_scene(self.destination, self.state)
        self.state.island = self.destination
        self.window.show_view(scene)
        centre = focus(scene) or (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        if hasattr(self.window, "iris_open"):
            self.window.iris_open(*centre, IRIS_OPEN)

    def _skip(self):
        self.t = max(self.t, SNAPSHOT_FADE + MAP_FADE + SAIL + SETTLE)

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ENTER, arcade.key.RETURN, arcade.key.SPACE, arcade.key.ESCAPE):
            self._skip()

    def on_mouse_press(self, x, y, button, modifiers):
        self._skip()

    # -- drawing --------------------------------------------------------------
    def on_draw(self):
        self.clear()
        with self.window.canvas_camera.activate():
            if self.t < SNAPSHOT_FADE and self.snapshot is not None:
                arcade.draw_texture_rect(self.snapshot, arcade.LRBT(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT))
                x, y = self.leaving_from
                draw_iris(x, y, (1.0 - ease(self.t / SNAPSHOT_FADE)) * full_radius(x, y))
                return
            self._draw_map()
            map_in = (self.t - SNAPSHOT_FADE) / MAP_FADE
            if map_in < 1.0:
                self._black(1.0 - map_in)
            fade_out = (self.t - SNAPSHOT_FADE - MAP_FADE - SAIL - SETTLE) / FADE_OUT
            if fade_out > 0:
                self._black(min(fade_out, 1.0))

    @staticmethod
    def _black(amount):
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT,
                                          (0, 0, 0, int(255 * min(max(amount, 0.0), 1.0))))

    def _draw_map(self):
        left, bottom, width, height = self.map_box
        arcade.draw_texture_rect(self.map, arcade.LBWH(left, bottom, width, height))
        self._draw_clouds()
        progress = self._progress()

        # Dotted trail behind the boat.
        steps = 40
        for i in range(1, steps):
            u = i / steps
            if u > progress:
                break
            x, y = self._route(u)
            arcade.draw_circle_filled(x, y, 5, (255, 248, 230, 200))
            arcade.draw_circle_filled(x, y, 3, (190, 60, 50, 220))

        x, y = self._route(progress)
        ahead = self._route(min(progress + 0.02, 1.0))
        angle = math.degrees(math.atan2(ahead[1] - y, ahead[0] - x)) if progress < 0.995 else 0
        sailing = SNAPSHOT_FADE + MAP_FADE < self.t < SNAPSHOT_FADE + MAP_FADE + SAIL
        bob = math.sin(self.clock * 5.0) * 3.0

        if sailing:
            wake = self.wake[int(self.clock * 10) % len(self.wake)]
            span = 150
            direction = math.radians(angle)
            # Centred just behind the boat, at the waterline, pointing along the route.
            wx = x - math.cos(direction) * span * 0.45
            wy = y - math.sin(direction) * span * 0.45 - 22
            tilt = -angle if self.heading_right else -(angle - 180)
            arcade.draw_texture_rect(wake, arcade.XYWH(wx, wy, span, span * wake.height / wake.width),
                                     angle=tilt, alpha=210, pixelated=True)

        settle = self.t - (SNAPSHOT_FADE + MAP_FADE + SAIL)
        if 0 <= settle < SETTLE:
            frame = self.splash[min(int(settle / SETTLE * len(self.splash)), len(self.splash) - 1)]
            arcade.draw_texture_rect(frame, arcade.XYWH(x, y - 30, 150, 150 * frame.height / frame.width),
                                     alpha=230, pixelated=True)

        boat = self.boat[int(self.clock * 6) % len(self.boat)]
        boat_w = BOAT_HEIGHT * boat.width / boat.height
        arcade.draw_ellipse_filled(x, y - 34 + bob * 0.3, boat_w * 0.9, 18, (10, 30, 40, 90))
        arcade.draw_texture_rect(boat, arcade.XYWH(x, y + bob, boat_w, BOAT_HEIGHT), pixelated=True)
        self._draw_gulls()
        panel.draw_ribbon(SCREEN_WIDTH / 2, SCREEN_HEIGHT - 70, self.caption, size=30)

    def _draw_clouds(self):
        for i, (y, speed, size) in enumerate(((820, 22, 1.0), (430, 15, 1.3), (230, 28, 0.8))):
            x = (self.clock * speed + i * 640) % (SCREEN_WIDTH + 600) - 300
            for dx, dy, r in ((0, 0, 70), (60, 12, 55), (-55, 8, 50), (25, 28, 45)):
                arcade.draw_ellipse_filled(x + dx * size, y + dy * size, r * 2.4 * size,
                                           r * 1.1 * size, (8, 28, 40, 18))

    def _draw_gulls(self):
        for i, (y, speed) in enumerate(((760, 70), (690, 55))):
            x = (self.clock * speed + i * 900 + 300) % (SCREEN_WIDTH + 200) - 100
            flap = math.sin(self.clock * 8 + i) * 6
            for side in (-1, 1):
                arcade.draw_line(x, y, x + side * 16, y + 6 + flap, (250, 250, 245), 3)
