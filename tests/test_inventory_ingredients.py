"""Specific ingredient stock stays consistent from collection to cooking."""

import unittest
from unittest.mock import Mock, patch

from game.app.session import GameState
from game.locations.farm.farming import CROPS
from game.locations.farm.scene import FarmIslandScene
from game.locations.kitchen.progress import Pantry


class IngredientTests(unittest.TestCase):
    def test_each_harvest_increments_its_own_stock_once(self):
        scene = Mock()
        scene.state = GameState()
        with patch('game.locations.farm.scene.harvested_texture'):
            for crop in CROPS:
                tile = Mock()
                tile.harvest.return_value = crop
                FarmIslandScene._harvest_tile(scene, tile)
                self.assertEqual(getattr(scene.state.inventory, crop.inventory_field), 1)
        self.assertEqual((scene.state.inventory.carrot, scene.state.inventory.onion,
                          scene.state.inventory.corn, scene.state.inventory.paddy_rice), (1, 1, 1, 1))

    def test_fried_rice_consumes_each_named_vegetable(self):
        state = GameState()
        pantry = Pantry(state)
        pantry.top_up()
        state.inventory.carrot = 3
        pantry.consume('stove_fried')
        self.assertEqual((state.inventory.carrot, state.inventory.onion,
                          state.inventory.corn, state.inventory.eggs), (2, 0, 0, 1))

    def test_mill_converts_one_paddy_to_one_processed_rice(self):
        scene = Mock()
        scene.state = GameState()
        scene.state.inventory.paddy_rice = 2
        scene.elapsed = 0
        scene.MILL_RUN_DURATION = scene.MILL_DUST_DURATION = 1
        with patch('game.locations.farm.scene.get_rice_mill_sound'):
            FarmIslandScene._use_rice_mill(scene)
        self.assertEqual((scene.state.inventory.paddy_rice,
                          scene.state.inventory.processed_rice), (1, 1))

    def test_empty_mill_does_not_create_rice(self):
        scene = Mock()
        scene.state = GameState()
        FarmIslandScene._use_rice_mill(scene)
        self.assertEqual((scene.state.inventory.paddy_rice,
                          scene.state.inventory.processed_rice), (0, 0))

    def test_kama_uses_processed_rice_and_leaves_paddy(self):
        state = GameState()
        state.inventory.paddy_rice = 3
        state.inventory.processed_rice = 1
        Pantry(state).consume('kama')
        self.assertEqual((state.inventory.paddy_rice, state.inventory.processed_rice), (3, 0))


if __name__ == '__main__':
    unittest.main()
