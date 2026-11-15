"""Scene 4 kitchen layout: checks that need no window.

They read the same data the game does (kitchen_outline.json,
kitchen_obstacles.json, layout.py) and answer with plain geometry. Every
point the boots must reach really fits the boots and can be walked to from
the door, and the depth lines put the player on the correct side of the
counter. tools/check_kitchen.py asks the same questions of the running scene.
"""

import json
import unittest

from game.locations.kitchen import geometry, layout

GRID = 8   # px between reachability samples - smaller than the foot box


def _load_floor():
    with open(layout.OUTLINE_JSON, encoding="utf-8") as source:
        data = json.load(source)
    size = data["reference_size"]
    floor = geometry.image_to_canvas(data["points"], size)        # y DOWN
    blocked = {region["name"]: geometry.image_to_canvas(region["points"], size)
               for region in data.get("blocked_regions", [])}
    return size, floor, blocked


def _load_props():
    with open(layout.OBSTACLES_JSON, encoding="utf-8") as source:
        return json.load(source)["colliders"]


class KitchenLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.size, cls.floor, cls.blocked = _load_floor()
        cls.props = _load_props()

    # -- the same rule the scene applies, in plain geometry -----------------
    def standable(self, x, y):
        """Arcade point (y UP): on the floor, off the furniture, off the props."""
        down = geometry.flip(y)
        if not geometry.point_in_polygon(x, down, self.floor):
            return False
        if any(geometry.point_in_polygon(x, down, region)
               for region in self.blocked.values()):
            return False
        return not any(p["left"] <= x <= p["right"] and p["top"] <= down <= p["bottom"]
                       for p in self.props)

    def fits(self, x, y):
        return all(self.standable(px, py) for px, py in geometry.foot_box(
            x, y, layout.FOOT_HALF_WIDTH, layout.FOOT_AHEAD, layout.FOOT_BEHIND))

    # -- data shape ----------------------------------------------------------
    def test_outline_is_the_kitchen_picture(self):
        self.assertEqual(self.size, [2752, 1536])
        self.assertGreaterEqual(len(self.floor), 3)
        self.assertEqual(set(self.blocked),
                         {"cutting counter", "dining table", "folding screen"})

    def test_props_have_unique_ids(self):
        ids = [p["id"] for p in self.props]
        self.assertEqual(len(ids), len(set(ids)))

    def test_image_to_canvas_matches_the_backdrop_crop(self):
        corners = geometry.image_to_canvas([(0, 0), (2752, 1536)], (2752, 1536))
        self.assertEqual(corners, [(-7, 0), (1928, 1080)])

    # -- walking --------------------------------------------------------------
    def test_every_walk_target_fits_the_boots(self):
        for name, (x, y) in layout.WALK_TARGETS.items():
            with self.subTest(target=name):
                self.assertTrue(self.fits(x, y), f"{name} at {(x, y)} does not fit")

    def test_every_walk_target_is_reachable_from_the_door(self):
        start = layout.ENTRANCE_INSIDE
        self.assertTrue(self.fits(*start))
        reached = {start}
        frontier = [start]
        while frontier:
            x, y = frontier.pop()
            for nx, ny in ((x + GRID, y), (x - GRID, y), (x, y + GRID), (x, y - GRID)):
                if (nx, ny) not in reached and 0 <= nx <= 1920 and 0 <= ny <= 1080 \
                        and self.fits(nx, ny):
                    reached.add((nx, ny))
                    frontier.append((nx, ny))
        for name, (x, y) in layout.WALK_TARGETS.items():
            with self.subTest(target=name):
                nearest = min(abs(rx - x) + abs(ry - y) for rx, ry in reached)
                self.assertLessEqual(nearest, GRID, f"{name} cannot be walked to")

    def test_furniture_is_not_walkable(self):
        self.assertFalse(self.standable(*layout.TABLE_CENTRE))
        board_x, board_y = layout.STATION_ANCHORS["counter"]
        self.assertFalse(self.standable(board_x, board_y - 60))   # the counter's body

    # -- depth ---------------------------------------------------------------
    def test_depth_pieces_are_well_formed(self):
        for name, (outline, front) in layout.DEPTH_PIECES.items():
            with self.subTest(piece=name):
                self.assertGreaterEqual(len(outline), 3)
                self.assertGreaterEqual(len(front), 2)
                xs = [x for x, _ in outline]
                ys = [y for _, y in outline]
                for x, y in front:
                    self.assertTrue(min(xs) - 4 <= x <= max(xs) + 4)
                    self.assertTrue(min(ys) - 4 <= y <= max(ys) + 4)

    def test_counter_hides_the_player_from_behind(self):
        line = sorted(geometry.flip_points(layout.DEPTH_PIECES["counter"][1]))
        stand_x, stand_y = layout.STAND_SPOTS["counter"]
        # At the cutting board he is behind the counter: feet above the front line.
        self.assertGreater(stand_y, geometry.line_y_at(line, stand_x))
        # Between the counter and the stove he is behind it.
        self.assertTrue(self.fits(1250, 560))
        self.assertGreater(560, geometry.line_y_at(line, 1250))

    def test_parents_sit_behind_the_table(self):
        line = sorted(geometry.flip_points(layout.DEPTH_PIECES["table"][1]))
        for name, (x, y) in layout.PARENT_SEATS.items():
            with self.subTest(parent=name):
                self.assertGreater(y, geometry.line_y_at(line, x))

    # -- the helpers themselves ------------------------------------------------
    def test_line_y_at_interpolates_and_holds_level_past_the_ends(self):
        line = [(0, 10), (100, 30), (200, 20)]
        self.assertEqual(geometry.line_y_at(line, -50), 10)
        self.assertEqual(geometry.line_y_at(line, 50), 20)
        self.assertEqual(geometry.line_y_at(line, 150), 25)
        self.assertEqual(geometry.line_y_at(line, 999), 20)

    def test_point_in_polygon(self):
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertTrue(geometry.point_in_polygon(5, 5, square))
        self.assertFalse(geometry.point_in_polygon(15, 5, square))

    def test_flip_is_its_own_inverse(self):
        self.assertEqual(geometry.flip(geometry.flip(123)), 123)


if __name__ == "__main__":
    unittest.main()
