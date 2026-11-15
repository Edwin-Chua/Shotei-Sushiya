"""The sailing cutscene between islands (about five seconds, skippable).

Timeline (the dark moments add up to about 1.5 seconds):
  1. a circle closes onto the player on the island being left (0.5 s)
  2. the archipelago map fades in (0.25 s)
  3. a little sailing boat follows a route through open water from beside
     the origin island's dock to beside the destination's, with a wake
     behind it, a dotted trail and the boat-sailing sound; cloud shadows and
     seagulls drift over the sea. The route is found on the map picture
     itself (see sea_route), so it never crosses an island
  4. the boat settles at the destination with a splash; if the island is
     still loading in the background, the boat waits there, bobbing
  5. the map fades to black (0.25 s), the destination scene opens, and a
     circle grows from the player to the whole screen (0.5 s)

Everything is existing art: the map (assets/backgrounds/archipelago_map.png),
the empty-boat row of the postman's boat sheet, and the wake and splash rows
of the boat-water sheet. ENTER, SPACE, ESC or a click skips to the arrival.
"""

import heapq
import math

import arcade
import numpy as np
from PIL import Image, ImageOps

from game.app.constants import ARCHIPELAGO_MAP, ASSETS_DIR, CHARACTERS_DIR, SCREEN_HEIGHT, SCREEN_WIDTH
from game.app.travel import ISLANDS, build_scene, focus, warm_up
from game.shared.audio import create_boat_sail_sound, stop_music
from game.shared.iris import draw_iris, ease, full_radius
from game.shared.widgets import panel

# Where each island's dock is on the map image, as fractions (y up). The
# boat starts and stops in the open water nearest to it. Momoshima's dock is
# Captain Hook's jetty on its east side: every boat to or from the fishing
# island ties up there, his or the postman's.
DOCKS = {"home": (0.555, 0.10), "farming": (0.875, 0.49), "fishing": (0.36, 0.60)}

# -- finding a route through the water ------------------------------------------
SEA_CELL = 5            # map pixels per pathfinding cell (the map is 1120x550)
SHORE_CLEARANCE = 7     # cells (35 map px) the route keeps from land where it can
DOCK_CLEARANCE = 3      # cells off the shore where the boat starts and stops
TRAIL_SPACING = 30      # canvas pixels between the dots of the trail
_SEA = None
_ROUTES = {}


def _sea_cells():
    """(is sea, cells to the nearest land) for the map, one entry per cell.
    A cell counts as sea only if every pixel in it is sea blue; the pale
    shallows round each island count as sea, the sand and art do not."""
    global _SEA
    if _SEA is None:
        image = np.asarray(Image.open(ARCHIPELAGO_MAP).convert("RGB")).astype(np.int16)
        red, green, blue = image[..., 0], image[..., 1], image[..., 2]
        sea = (blue > red + 30) & (blue > 90) & (green > red)
        rows, cols = sea.shape[0] // SEA_CELL, sea.shape[1] // SEA_CELL
        sea = sea[:rows * SEA_CELL, :cols * SEA_CELL]
        sea = sea.reshape(rows, SEA_CELL, cols, SEA_CELL).all(axis=(1, 3))
        # Distance to land in cells, capped at SHORE_CLEARANCE, grown a ring
        # at a time from the land.
        distance = np.full(sea.shape, SHORE_CLEARANCE, dtype=np.int16)
        reached = ~sea
        for ring in range(SHORE_CLEARANCE):
            distance[reached & (distance == SHORE_CLEARANCE)] = ring
            grown = reached.copy()
            grown[1:, :] |= reached[:-1, :]
            grown[:-1, :] |= reached[1:, :]
            grown[:, 1:] |= reached[:, :-1]
            grown[:, :-1] |= reached[:, 1:]
            reached = grown
        _SEA = sea, distance
    return _SEA


def _nearest_open_water(cell, distance):
    """The cell at least DOCK_CLEARANCE from land that is closest to `cell`."""
    rows, cols = np.nonzero(distance >= DOCK_CLEARANCE)
    index = np.argmin((rows - cell[0]) ** 2 + (cols - cell[1]) ** 2)
    return int(rows[index]), int(cols[index])


def _shortest_path(start, goal, distance):
    """A* over the sea cells. A step costs more the nearer it is to land, so
    the route keeps to open water and only hugs a coast when it must."""
    height, width = distance.shape
    steps = [(dr, dc, math.hypot(dr, dc)) for dr in (-1, 0, 1) for dc in (-1, 0, 1)
             if dr or dc]
    best = {start: 0.0}
    came_from = {}
    queue = [(0.0, start)]
    while queue:
        _, here = heapq.heappop(queue)
        if here == goal:
            break
        for dr, dc, length in steps:
            there = (here[0] + dr, here[1] + dc)
            if not (0 <= there[0] < height and 0 <= there[1] < width):
                continue
            room = distance[there]
            if room == 0:
                continue                      # land
            cost = best[here] + length * (1 + 6 * (SHORE_CLEARANCE - room) / SHORE_CLEARANCE)
            if cost < best.get(there, math.inf):
                best[there] = cost
                came_from[there] = here
                guess = cost + math.hypot(goal[0] - there[0], goal[1] - there[1])
                heapq.heappush(queue, (guess, there))
    path = [goal]
    while path[-1] != start:
        path.append(came_from[path[-1]])
    return path[::-1]


def _smooth(points, passes=4):
    """Chaikin corner cutting: the grid's zigzags become gentle curves, ends kept."""
    for _ in range(passes):
        smoothed = [points[0]]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            smoothed.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            smoothed.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        smoothed.append(points[-1])
        points = smoothed
    return points


def sea_route(origin, destination):
    """The route from beside one island's dock to beside another's, as map
    fractions (y up), found once per pair and kept."""
    key = (origin, destination)
    if key not in _ROUTES:
        _, distance = _sea_cells()
        rows, cols = distance.shape

        def cell(fraction):
            x, y = fraction
            return (min(rows - 1, int((1 - y) * rows)), min(cols - 1, int(x * cols)))

        start = _nearest_open_water(cell(DOCKS[origin]), distance)
        goal = _nearest_open_water(cell(DOCKS[destination]), distance)
        path = [((c + 0.5) / cols, 1 - (r + 0.5) / rows)
                for r, c in _shortest_path(start, goal, distance)]
        _ROUTES[key] = _smooth(path)
    return _ROUTES[key]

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
        self.origin = origin
        self.destination = destination
        self.snapshot = snapshot
        self.t = 0.0 if snapshot is not None else SNAPSHOT_FADE
        self.done = False
        self.wait = 0.0
        self.destination_scene = None
        self.map = arcade.load_texture(ARCHIPELAGO_MAP)
        width, height = self.map.width * MAP_SCALE, self.map.height * MAP_SCALE
        self.map_box = ((SCREEN_WIDTH - width) / 2, (SCREEN_HEIGHT - height) / 2, width, height)

        self.path = [self._point(f) for f in sea_route(origin, destination)]
        self.lengths = [0.0]                  # distance along the route to each point
        for (x0, y0), (x1, y1) in zip(self.path, self.path[1:]):
            self.lengths.append(self.lengths[-1] + math.hypot(x1 - x0, y1 - y0))
        heading_right = self.path[-1][0] >= self.path[0][0]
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

    def _route(self, u):
        """The point a share u (0..1) of the way along the route, by distance,
        so the boat keeps an even pace round the bends."""
        target = min(max(u, 0.0), 1.0) * self.lengths[-1]
        index = min(np.searchsorted(self.lengths, target), len(self.path) - 1)
        if index == 0:
            return self.path[0]
        before, after = self.lengths[index - 1], self.lengths[index]
        share = (target - before) / (after - before) if after > before else 0.0
        (x0, y0), (x1, y1) = self.path[index - 1], self.path[index]
        return x0 + (x1 - x0) * share, y0 + (y1 - y0) * share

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
        self.window.show_view(self.destination_scene)
        self.window.iris_open(*focus(self.destination_scene), IRIS_OPEN)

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

        # Dotted trail behind the boat: evenly spaced, each dot with a soft
        # dark rim so it reads over the busy sea.
        total = self.lengths[-1]
        sailed = progress * total
        along = TRAIL_SPACING
        while along < sailed - 40:            # stop short of the boat's wake
            x, y = self._route(along / total)
            arcade.draw_circle_filled(x, y + 2, 8, (12, 36, 48, 70))
            arcade.draw_circle_filled(x, y, 6.5, (255, 248, 230, 235))
            arcade.draw_circle_filled(x, y, 4, (206, 70, 56, 245))
            along += TRAIL_SPACING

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
