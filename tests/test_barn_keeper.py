"""The Barn Keeper's popup and completion flow and its one-shot reward."""

import unittest
from unittest.mock import Mock, patch

from game.app.session import GameState
from game.locations.farm.barn import BarnInteriorScene
from game.locations.farm.barn_keeper import ACCEPT_OPTION, DECLINE_OPTION
from game.locations.farm.cow_care import CowCarePopup


class BarnKeeperTests(unittest.TestCase):
    def scene_stub(self):
        scene = Mock()
        scene.state = GameState()
        scene.beef_pending = False
        return scene

    def test_declining_gives_no_reward(self):
        scene = self.scene_stub()
        with patch('game.locations.farm.barn.CowCarePopup') as popup:
            BarnInteriorScene._barn_keeper_chosen(scene, DECLINE_OPTION)
            popup.assert_not_called()
        self.assertFalse(scene.state.cattle_cared)
        self.assertEqual(scene.state.inventory.beef, 0)

    def test_accepting_opens_popup_without_reward(self):
        scene = self.scene_stub()
        with patch('game.locations.farm.barn.CowCarePopup') as popup:
            BarnInteriorScene._barn_keeper_chosen(scene, ACCEPT_OPTION)
            popup.assert_called_once()
        self.assertFalse(scene.state.cattle_cared)
        self.assertEqual(scene.state.inventory.beef, 0)

    def test_cancelling_care_gives_no_reward(self):
        scene = self.scene_stub()
        BarnInteriorScene._care_finished(scene, False)
        self.assertFalse(scene.state.cattle_cared)
        self.assertEqual(scene.state.inventory.beef, 0)

    def test_dismissing_thanks_collects_pending_reward(self):
        scene = self.scene_stub()
        scene.beef_pending = True
        BarnInteriorScene._dismissed(scene, None)
        scene._collect_beef.assert_called_once_with(None)

    def test_reward_is_given_only_once(self):
        scene = self.scene_stub()
        with patch('game.locations.farm.barn.beef_texture'), \
                patch('game.locations.farm.barn.get_voice'), \
                patch('game.locations.farm.barn.DialogueBox'):
            BarnInteriorScene._care_finished(scene, True)
            self.assertEqual(scene.state.inventory.beef, 0)
            scene.collection_popup.show.assert_not_called()
            self.assertTrue(scene.beef_pending)
            BarnInteriorScene._collect_beef(scene, None)
            BarnInteriorScene._collect_beef(scene, None)
            BarnInteriorScene._care_finished(scene, True)
        self.assertTrue(scene.state.cattle_cared)
        self.assertEqual(scene.state.inventory.beef, 1)

    def test_final_brushing_celebration_grants_completion(self):
        popup = CowCarePopup.__new__(CowCarePopup)
        popup.closed = False
        popup.current = 1
        popup.cows = [None, None]
        popup.brushed = [1200, 1200]
        popup.celebration = 1.7
        popup.fade_in = popup.stroke_time = 0
        popup.particles = []
        popup.brush_sound = Mock()
        popup.moo = Mock()
        popup.on_close = Mock()
        popup.update(.2)
        popup.on_close.assert_called_once_with(True)


if __name__ == '__main__':
    unittest.main()
