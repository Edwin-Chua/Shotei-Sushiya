"""Compare scene/mask behavior before and after an organizational refactor.

Run with --baseline before editing, then without it after editing.
The snapshot is kept in ignored generated_assets/.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arcade
from game.locations.farm.backdrop import FarmBackdrop
from game.locations.restaurant.backdrop import RestaurantBackdrop
from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.restaurant.scene import Scene1RestaurantScene


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def snapshot():
    result = {}
    for name in ('scene1_obstacles.json', 'scene1_outline.json'):
        result[name] = digest((Path('assets/data') / name).read_bytes())
    for cls in (RestaurantBackdrop, FarmBackdrop):
        backdrop = cls()
        result[cls.__name__] = {name: digest(getattr(backdrop, name).tobytes())
                                for name in ('land', 'sea', 'cliff', 'ponds')}
    for character in ('female', 'male'):
        state = GameState(character=character)
        scene = Scene1RestaurantScene(state)
        result[character] = {
            name: [list(beat) if beat[0] != 'do' else ['do', beat[1].__name__]
                   for beat in beats] for name, beats in scene.scripts.items()
        }
        window.show_view(scene)
        scene.dialogue.skip()
        scene.on_draw()
        scene._abort_presentation()
        assert scene.boat_mode == 'arriving'
        # Exercise delivery cancellation/resumption and one-time rewards.
        scene._begin_delivery()
        scene._abort_presentation()
        scene._begin_delivery()
        for kind in ('letter', 'map', 'menu'):
            scene._receive(kind)
            scene._receive(kind)
        assert state.has_letter and state.has_map and state.has_menu
        assert state.inventory.sushi_fish == 0
        assert scene.obstacles.path is not None
    return result


if __name__ == '__main__':
    window = GameWindow()
    try:
        current = snapshot()
        path = Path('generated_assets/scene1-cleanup-baseline.json')
        if '--baseline' in sys.argv:
            path.write_text(json.dumps(current, indent=2), encoding='utf-8')
            print('Baseline captured: masks, F4 data, both character scripts; smoke checks passed.')
        else:
            assert current == json.loads(path.read_text(encoding='utf-8')), 'Behavior snapshot changed'
            print('PASS: masks, saved F4 data, both story variants identical; scene rendering and delivery checks passed.')
    finally:
        window.close()
