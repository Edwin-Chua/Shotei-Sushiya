"""Objectives follow actual gathered stock and barn quest progress."""

import unittest

from game.app.session import GameState
from game.locations.farm.objective import farm_objective


class FarmObjectiveTests(unittest.TestCase):
    def test_gathering_steps_follow_stock(self):
        state = GameState()
        self.assertIn('carrot, onion, corn', farm_objective(state))
        state.inventory.carrot = 1
        self.assertEqual(farm_objective(state), 'Grow and harvest: onion, corn')
        state.inventory.onion = state.inventory.corn = 1
        self.assertIn('harvest paddy', farm_objective(state))
        state.inventory.paddy_rice = 1
        self.assertIn('Grind paddy', farm_objective(state))
        state.inventory.processed_rice = 1
        self.assertIn('(0/2)', farm_objective(state))
        state.inventory.eggs = 1
        self.assertIn('(1/2)', farm_objective(state))
        state.inventory.eggs = 2
        self.assertIn('brush both cows', farm_objective(state))
        state.inventory.beef = 1
        self.assertIn('Captain Hook', farm_objective(state))

    def test_completed_tasks_can_be_done_in_any_order(self):
        state = GameState()
        state.inventory.beef = state.inventory.processed_rice = 1
        state.inventory.eggs = 2
        self.assertIn('carrot, onion, corn', farm_objective(state))

    def test_barn_guides_brushing_and_reward_collection(self):
        state = GameState()
        self.assertIn('brush both cows', farm_objective(state, inside_barn=True))
        self.assertIn('collect your beef', farm_objective(state, inside_barn=True, beef_pending=True))
        state.cattle_cared = True
        self.assertIn('Head outside', farm_objective(state, inside_barn=True))


if __name__ == '__main__':
    unittest.main()
