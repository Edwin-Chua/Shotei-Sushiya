"""Exercise relocated screens, pause navigation and locations with a real window.

Run from the project root: python tools/check_gameplay.py
Previews are written to generated_assets/architecture-preview/.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arcade

from game.app.constants import GENERATED_DIR
from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.farm.barn import BarnInteriorScene
from game.locations.farm.scene import FarmIslandScene
from game.locations.fishing.catching import CatchingScene
from game.locations.fishing.scene import FishIslandScene
from game.locations.restaurant.scene import Scene1RestaurantScene
from game.screens.character_select import CharacterSelectScene
from game.screens.guide import GuideScene
from game.screens.sailing import SailingScene
from game.screens.settings import SettingsScene
from game.screens.title import TitleScene
from game.shared.journal.documents import MAP, MENU


def check_pause(window, scene):
    window.show_view(scene)
    scene.on_key_press(arcade.key.ESCAPE, 0)
    assert scene.pause.active
    elapsed = scene.elapsed
    feet = scene.character.feet
    scene.on_update(0.25)
    assert scene.elapsed == elapsed and scene.character.feet == feet
    for choice, screen_type in ((scene.pause.SETTINGS, SettingsScene),
                                (scene.pause.GUIDE, GuideScene)):
        scene.pause._handle_choice(choice)
        screen = window.current_view
        assert isinstance(screen, screen_type)
        assert screen.state is scene.state and screen.return_view is scene
        screen.on_draw()
        screen.on_key_press(arcade.key.ESCAPE, 0)
        assert window.current_view is scene and scene.pause.active
    scene.on_key_press(arcade.key.ESCAPE, 0)
    assert not scene.pause.active
    scene.on_key_press(arcade.key.W, 0)
    scene.on_key_release(arcade.key.W, 0)
    assert scene.controls.direction == (0, 0)


def run_until(window, scene, frames, done):
    for _ in range(frames):
        scene.on_update(1 / 60)
        if done():
            return
    raise AssertionError(f"{type(scene).__name__}: not done after {frames} frames")


def check_fishing(window, island, out):
    """Scene 2: walkable map, a fish hooked by sight, the encounter settled
    with Catch, the catch counted in the shared inventory, then a new day."""
    state = island.state
    assert island.island is not None and island.island.land.mean() > 0.02
    assert island._can_stand(*island.character.feet)
    run_until(window, island, 30, lambda: not island.fade.busy)
    island.on_draw()
    arcade.get_image().save(out / "fishing.png")

    island.on_key_press(arcade.key.Q, 0)
    island.on_key_release(arcade.key.Q, 0)
    assert island.character.rod_out
    fish = island.fish_list[0]
    mythical = fish.mythical
    before = (state.inventory.sushi_fish, state.inventory.mythical_fish)
    island.on_mouse_press(fish.center_x, fish.center_y, arcade.MOUSE_BUTTON_LEFT, 0)
    assert island.met is fish.art
    run_until(window, island, 120, lambda: window.current_view is not island)

    catching = window.current_view
    assert isinstance(catching, CatchingScene) and catching.state is state
    run_until(window, catching, 60, lambda: not catching.fade.busy)
    catching.dialogue.skip()
    catching.on_draw()
    arcade.get_image().save(out / "catching.png")
    check_pause(window, catching)
    assert catching.dialogue.options == [catching.CATCH_ANSWER, catching.RUN_ANSWER]
    catching.dialogue.picked = 0
    catching.on_key_press(arcade.key.ENTER, 0)
    assert catching.settled
    catching.dialogue.skip()
    catching.on_key_press(arcade.key.ENTER, 0)
    run_until(window, catching, 60, lambda: window.current_view is island)

    after = (state.inventory.sushi_fish, state.inventory.mythical_fish)
    assert after == (before[0] + (not mythical), before[1] + mythical), (before, after)
    assert island.caught_today == 1 and island.met is None
    island.on_key_press(arcade.key.ENTER, 0)
    tomorrow = window.current_view
    assert isinstance(tomorrow, FishIslandScene) and tomorrow is not island
    assert tomorrow.state is state and state.day == 2


def main():
    window = GameWindow()
    try:
        out = Path(GENERATED_DIR) / "architecture-preview"
        out.mkdir(parents=True, exist_ok=True)
        state = GameState()
        title = TitleScene(state)
        window.show_view(title)
        title.taken(title.START)
        picker = window.current_view
        assert isinstance(picker, CharacterSelectScene) and picker.state is state
        picker.on_key_press(arcade.key.ENTER, 0)
        restaurant = window.current_view
        assert isinstance(restaurant, Scene1RestaurantScene) and restaurant.state is state
        # Escape closes the active conversation first, preserving existing rules.
        restaurant.on_key_press(arcade.key.ESCAPE, 0)
        assert not restaurant.talking and not restaurant.pause.active
        check_pause(window, restaurant)
        for kind in (MAP, MENU):
            restaurant._receive(kind)
            restaurant._open_document(kind, scripted=False)
            restaurant.on_update(0.1)
            restaurant.on_draw()
            restaurant.on_key_press(arcade.key.ESCAPE, 0)
            assert restaurant.document is None and not restaurant.pause.active
        restaurant.on_draw()
        arcade.get_image().save(out / "restaurant.png")
        # The dock opens the map in travel mode; choosing Momoshima asks to
        # set sail, and the sailing cutscene lands the player on the island.
        restaurant._travel()
        travel_map = restaurant.document
        assert window.current_view is restaurant and travel_map is not None and travel_map.travel
        for _ in range(40):
            restaurant.on_update(1 / 30)
        x, y, _, _ = travel_map._island_box("fishing")
        restaurant.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
        assert restaurant.document is None and not travel_map.notice
        assert restaurant.dialogue.options == [restaurant.SAIL, restaurant.STAY]
        restaurant.dialogue.picked = 0
        restaurant.on_key_press(arcade.key.ENTER, 0)
        sailing = window.current_view
        assert isinstance(sailing, SailingScene) and sailing.destination == "fishing"
        sailing.on_key_press(arcade.key.ENTER, 0)      # skip to the arrival
        run_until(window, sailing, 60, lambda: window.current_view is not sailing)
        fishing = window.current_view
        assert isinstance(fishing, FishIslandScene) and fishing.state is state
        assert state.island == "fishing"
        check_pause(window, fishing)
        check_fishing(window, fishing, out)

        state.inventory.eggs = 2
        farm = FarmIslandScene(state)
        check_pause(window, farm)
        farm.on_update(1 / 60)
        farm.on_draw()
        arcade.get_image().save(out / "farm.png")
        farm._enter_barn()
        barn = window.current_view
        assert isinstance(barn, BarnInteriorScene) and barn.state is state
        check_pause(window, barn)
        barn.on_draw()
        barn._leave()
        assert isinstance(window.current_view, FarmIslandScene)
        assert window.current_view.state is state and state.inventory.eggs == 2

        returned_farm = window.current_view
        returned_farm.on_key_press(arcade.key.ESCAPE, 0)
        assert returned_farm.pause.active
        returned_farm.pause._handle_choice(returned_farm.pause.QUIT)
        assert isinstance(window.current_view, TitleScene)
        assert window.current_view.state is state
        print("PASS: title/character/restaurant, modal Escape, pause/settings/guide return, "
              "documents, fishing island/encounter/inventory/new day, farm/barn, quit to title, "
              "shared state, rendering")
    finally:
        window.close()


if __name__ == "__main__":
    main()
