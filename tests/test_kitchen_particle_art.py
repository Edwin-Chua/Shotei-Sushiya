"""The particle drawings - no window needed."""

import unittest

from game.locations.kitchen import particle_art as art


class ParticleArtTests(unittest.TestCase):
    def test_every_cell_is_a_full_size_drawing(self):
        for name, cell in art.CELLS.items():
            with self.subTest(cell=name):
                self.assertEqual(len(cell), art.CELL)
                self.assertTrue(all(len(row) == art.CELL for row in cell))
                self.assertTrue(any(pixel[3] for row in cell for pixel in row), "empty drawing")

    def test_the_sheet_holds_every_cell(self):
        width, height = art.sheet_size()
        rows = art.sheet_rows()
        self.assertEqual((len(rows[0]), len(rows)), (width, height))
        for name in art.NAMES:
            left, top = art.cell_origin(name)
            self.assertEqual(rows[top + 8][left:left + art.CELL], art.CELLS[name][8])


if __name__ == "__main__":
    unittest.main()
