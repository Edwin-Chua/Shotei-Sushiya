"""The shared player controls: Shift held with the walk keys runs."""
import unittest

import arcade

from game.shared.player.controls import JUMP, PlayerControls


class RunningTests(unittest.TestCase):
    def test_either_shift_runs_until_it_is_let_go(self):
        controls = PlayerControls()
        self.assertFalse(controls.running)
        for shift in (arcade.key.LSHIFT, arcade.key.RSHIFT):
            with self.subTest(shift=shift):
                self.assertIsNone(controls.on_key_press(shift))
                self.assertTrue(controls.running)
                controls.on_key_release(shift)
                self.assertFalse(controls.running)

    def test_both_shifts_down_runs_until_both_are_let_go(self):
        controls = PlayerControls()
        controls.on_key_press(arcade.key.LSHIFT)
        controls.on_key_press(arcade.key.RSHIFT)
        controls.on_key_release(arcade.key.LSHIFT)
        self.assertTrue(controls.running)
        controls.on_key_release(arcade.key.RSHIFT)
        self.assertFalse(controls.running)

    def test_shift_is_not_a_direction_and_clear_drops_it(self):
        controls = PlayerControls()
        controls.on_key_press(arcade.key.LSHIFT)
        controls.on_key_press(arcade.key.D)
        self.assertEqual(controls.direction, (1, 0))
        controls.clear()
        self.assertFalse(controls.running)
        self.assertEqual(controls.direction, (0, 0))

    def test_other_keys_still_do_what_they_did(self):
        controls = PlayerControls()
        controls.on_key_press(arcade.key.LSHIFT)
        self.assertEqual(controls.on_key_press(arcade.key.SPACE), JUMP)


if __name__ == "__main__":
    unittest.main()
