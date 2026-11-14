"""The gas-flame fire simulation."""

import unittest

from game.locations.kitchen import fire

WIDTH, HEIGHT = 80, 22


def burn(strength, steps=60, seed=1):
    grid = fire.FireGrid(WIDTH, HEIGHT, fire.jet_cells(WIDTH, 15, 65), seed=seed)
    grid.strength = strength
    for _ in range(steps):
        grid.step()
    return grid


def typical_body(strength, seed):
    """The middle body height (rows with 4+ burning cells) over a while."""
    grid = burn(strength, steps=40, seed=seed)
    heights = []
    for _ in range(120):
        grid.step()
        heights.append(grid.flame_height(cells=4))
    return sorted(heights)[len(heights) // 2]


class FireTest(unittest.TestCase):
    def test_no_gas_no_fire(self):
        grid = burn(0.0)
        self.assertEqual(grid.flame_height(), 0)
        self.assertFalse(any(any(row) for row in grid.heat))

    def test_more_gas_makes_taller_flames(self):
        gentle = sum(typical_body(0.3, seed) for seed in range(4))
        roaring = sum(typical_body(0.9, seed) for seed in range(4))
        self.assertGreater(roaring, gentle * 2)

    def test_the_body_of_a_full_flame_fits_the_grid(self):
        # Single wisps may reach the (faded) top rows; the flame itself
        # should stay well inside, so it is never cut off flat.
        for seed in range(4):
            self.assertLess(typical_body(1.0, seed), HEIGHT - fire.FADE_ROWS)

    def test_only_the_jets_burn(self):
        burns = fire.jet_cells(WIDTH, 15, 65)
        grid = burn(1.0)
        for x, value in enumerate(grid.heat[-1]):
            if not burns[x]:
                self.assertEqual(value, 0)

    def test_turning_off_dies_away(self):
        grid = burn(1.0)
        grid.strength = 0.0
        for _ in range(40):
            grid.step()
        self.assertEqual(grid.flame_height(), 0)

    def test_image_bytes_blue_base_and_faded_top(self):
        grid = burn(0.8)
        data = grid.rgba()
        self.assertEqual(len(data), WIDTH * HEIGHT * 4)
        bottom = HEIGHT - 1
        x = next(x for x, value in enumerate(grid.heat[bottom]) if value)
        start = (bottom * WIDTH + x) * 4
        self.assertEqual(tuple(data[start:start + 4]), fire.GAS_BLUE[0])
        grid.heat[0][0] = fire.LEVELS - 1          # a wisp in the top row
        self.assertLess(grid.rgba()[3], 255)        # is drawn faint

    def test_palette_bands(self):
        self.assertEqual(fire.fire_colour(0)[3], 0)
        self.assertEqual(fire.fire_colour(fire.LEVELS - 1), fire.FIRE_BANDS[-1][1])


if __name__ == "__main__":
    unittest.main()
