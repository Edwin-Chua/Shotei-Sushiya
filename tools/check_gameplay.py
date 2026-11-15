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
from game.locations.fishing.captain import DEAL, REQUEST, RETURNING, SPEAKER, TRADED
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


def check_captain(window, island, out):
    """Scene 2's Captain Hook: the jetty walks out to him, holding E by him
    gives his request, a Mythical Fish landed afterwards sends the player
    back to him, and handing it over trades it for the boat ticket."""
    state = island.state
    state.inventory.mythical_fish = 0
    window.show_view(island)
    captain = island.captain
    x, y = captain.feet
    assert not island._can_stand(x, y), "the captain's boots are walkable"
    # Out along the jetty from its west end, up to him.
    island.character.place_feet(1420, y + 18)
    island.on_key_press(arcade.key.D, 0)
    run_until(window, island, 400, lambda: captain.in_range(*island.character.feet))
    island.on_key_release(arcade.key.D, 0)

    def hold_e():
        # A few frames with E up first, as there always are between two
        # conversations in play: the prompt only re-arms after one, so a key
        # still held at the end of a conversation does not start the next.
        for _ in range(3):
            island.on_update(1 / 60)
        island.on_key_press(arcade.key.E, 0)
        run_until(window, island, 120, lambda: island.dialogue is not None)
        island.on_key_release(arcade.key.E, 0)

    def read_on(text):
        assert island.dialogue is not None and island.dialogue.text == text, text
        island.dialogue.skip()
        island.on_key_press(arcade.key.ENTER, 0)

    hold_e()
    assert island.dialogue.speaker == SPEAKER
    island.dialogue.skip()
    island.on_draw()
    arcade.get_image().save(out / "captain.png")
    for line in REQUEST:
        read_on(line)
    assert island.dialogue is None and state.captain_met and not state.inventory.boat_ticket

    island.met, island.met_mythical = island.shoal[0], True
    island.came_back(True)
    assert window.current_view is island and state.inventory.mythical_fish == 1
    read_on(RETURNING)

    hold_e()
    assert island.showing_catch
    read_on(DEAL)
    assert state.inventory.boat_ticket and state.captain_unlocked
    assert state.inventory.mythical_fish == 0 and island.popup.active
    run_until(window, island, 240, lambda: not island.popup.active)
    hold_e()
    read_on(TRADED)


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
        check_captain(window, FishIslandScene(state), out)

        state.inventory.eggs = 2
        farm = FarmIslandScene(state)
        check_pause(window, farm)
        farm.on_update(1 / 60)
        farm.on_draw()
        arcade.get_image().save(out / "farm.png")
        farm._enter_barn()
        doorway = window.current_view
        run_until(window, doorway, 120, lambda: isinstance(window.current_view, BarnInteriorScene))
        barn = window.current_view
        assert isinstance(barn, BarnInteriorScene) and barn.state is state
        check_pause(window, barn)
        barn.on_draw()
        barn._leave()
        doorway = window.current_view
        run_until(window, doorway, 120, lambda: isinstance(window.current_view, FarmIslandScene))
        assert isinstance(window.current_view, FarmIslandScene)
        assert window.current_view.state is state and state.inventory.eggs == 2

        returned_farm = window.current_view
        returned_farm.on_key_press(arcade.key.ESCAPE, 0)
        assert returned_farm.pause.active
        returned_farm.pause._handle_choice(returned_farm.pause.QUIT)
        assert isinstance(window.current_view, TitleScene)
        assert window.current_view.state is state
        print("PASS: title/character/restaurant, modal Escape, pause/settings/guide return, "
              "documents, fishing island/encounter/inventory/new day, Captain Hook's trade, "
              "farm/barn, quit to title, "
              "shared state, rendering")
    finally:
        window.close()


if __name__ == "__main__":
    main()
