"""Cow grounding ignores faint matte pixels; stall settings stay safe."""

import json
from types import SimpleNamespace
import unittest
from unittest.mock import mock_open, patch

from PIL import Image, ImageDraw

from game.locations.farm.barn import BarnCow, BarnInteriorScene


class BarnCowTests(unittest.TestCase):
    def test_faint_pixels_below_hooves_do_not_make_cow_float(self):
        image = Image.new('RGBA', (100, 100))
        ImageDraw.Draw(image).rectangle((10, 10, 60, 79), fill=(80, 50, 30, 255))
        image.putpixel((90, 98), (255, 255, 255, 5))
        cow = BarnCow.__new__(BarnCow)
        cow._hoof_bounds = {}
        cow.clip = SimpleNamespace(texture=SimpleNamespace(image=image, height=100))
        cow.scale = 1
        cow.drawn_height = 100
        cow.y = 20
        self.assertEqual(cow._bounds(), (10, 10, 61, 80))
        self.assertEqual(cow._centre_y, 50)

    def test_outside_fence_settings_fall_back_to_safe_area(self):
        data = {'holstein': {'area': [0, 0, 1920, 1080], 'start': [960, 540]}}
        with patch('builtins.open', mock_open(read_data=json.dumps(data))):
            settings = BarnInteriorScene.cow_settings()
        self.assertEqual(settings['holstein'][0], BarnInteriorScene.COW_DEFAULT_AREAS['holstein'])

    def test_valid_custom_area_and_speed_are_used(self):
        data = {'brown': {'area': [1340, 445, 1380, 465], 'start': [1360, 450], 'speed': 6}}
        with patch('builtins.open', mock_open(read_data=json.dumps(data))):
            settings = BarnInteriorScene.cow_settings()
        self.assertEqual(settings['brown'], ((1340, 445, 1380, 465), (1360, 450), 6))


if __name__ == '__main__':
    unittest.main()
