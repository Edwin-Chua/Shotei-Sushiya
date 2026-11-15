"""Exercise relocated screens, pause navigation and locations with a real window.

Run from the project root: python tools/check_gameplay.py
Previews are written to generated_assets/architecture-preview/.
"""
from pathlib import Path
import math
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arcade
import numpy as np
from PIL import Image

from game.app.constants import ARCHIPELAGO_MAP, GENERATED_DIR, SCREEN_HEIGHT
from game.app.session import GameState
from game.app.window import GameWindow
from game.locations.farm.barn import BarnInteriorScene
from game.locations.farm.scene import FarmIslandScene
from game.locations.fishing.captain import DEAL, PASSAGE, REQUEST, RETURNING, SPEAKER
from game.locations.fishing.catching import CatchingScene
from game.locations.fishing.ferry import ABOARD, LANDING, CaptainsBoat
from game.locations.fishing.scene import FishIslandScene
from game.locations.fishing.storage import MYTHICAL
from game.locations.fishing.wind import GUST_RISE
from game.locations.kitchen.scene import KitchenScene
from game.locations.restaurant.scene import Scene1RestaurantScene
from game.screens.character_select import CharacterSelectScene
from game.screens.guide import GuideScene
from game.screens.sailing import DOCKS, SailingScene
from game.screens.settings import SettingsScene
from game.screens.title import TitleScene
from game.shared.audio import (
    get_hop_sound,
    get_rod_sound,
    get_sand_step_sound,
    get_sea_ambience,
    get_wood_step_sound,
)
from game.shared.journal.documents import MAP, MENU, DocumentPopup
from tools.map_fishing_island import ART, PAINTING_BOX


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
        if screen_type is GuideScene:
            check_guide_rows(screen, scene)
        screen.on_draw()
        screen.on_key_press(arcade.key.ESCAPE, 0)
        assert window.current_view is scene and scene.pause.active
    scene.on_key_press(arcade.key.ESCAPE, 0)
    assert not scene.pause.active
    scene.on_key_press(arcade.key.W, 0)
    scene.on_key_release(arcade.key.W, 0)
    assert scene.controls.direction == (0, 0)


def guide_rows(guide):
    return {row[2] for _heading, rows in guide.left + guide.right for row in rows}


def check_guide_rows(guide, scene):
    """The Controls guide opened from a scene shows that scene's keys only:
    the fishing rod on the fishing island alone, running wherever the hint
    bar lists Shift, the map only where it lists M."""
    name = type(scene).__name__
    shown = guide_rows(guide)
    assert ("Take out or put away the rod" in shown) == isinstance(scene, FishIslandScene), name
    assert ("Hold to run" in shown) == ("Hold SHIFT to run" in scene.FOOTER), name
    assert ("Open the island map" in shown) == (" M map" in scene.FOOTER), name
    # X punches a hooked fish, and only face to face with one.
    assert ("Punch a hooked fish to stun it" in shown) == isinstance(scene, CatchingScene), name
    assert 0 < guide.spacing <= 1.0, (name, guide.spacing)


def check_runs(window, scene):
    """Shift held with the walk keys runs, in every walking scene: the scene
    hands the shared character the shared controls' Shift. The pace itself
    is measured on the fishing island (check_fishing_run_and_journal). And
    Space hops to the sound of a hop - once, not again for a press made
    while still in the air."""
    window.show_view(scene)
    hops, hop = [], get_hop_sound()
    hop.play = lambda *args, **kwargs: hops.append(args)      # heard, not played
    try:
        for _ in range(2):              # the second press lands mid-hop
            scene.on_key_press(arcade.key.SPACE, 0)
            scene.on_key_release(arcade.key.SPACE, 0)
    finally:
        del hop.play
    assert len(hops) == 1 and scene.character.held == "jump", (type(scene).__name__, hops)
    for _ in range(round(scene.character.HOP_TIME * 60) + 2):    # and down again
        scene.on_update(1 / 60)
    calls, walk = [], scene.character.walk

    def spy(dx, dy, dt, can_stand=None, running=False):
        calls.append((dx, dy, running))
        return walk(dx, dy, dt, can_stand=can_stand, running=running)

    scene.character.walk = spy
    try:
        scene.on_key_press(arcade.key.LSHIFT, 0)
        scene.on_key_press(arcade.key.D, 0)
        assert scene.controls.running, type(scene).__name__
        scene.on_update(1 / 60)
        scene.on_key_release(arcade.key.D, 0)
        scene.on_key_release(arcade.key.LSHIFT, 0)
    finally:
        del scene.character.walk
    assert any(dx and running for dx, _dy, running in calls), (type(scene).__name__, calls)
    assert not scene.controls.running and "Hold SHIFT to run" in scene.FOOTER


def run_until(window, scene, frames, done):
    for _ in range(frames):
        scene.on_update(1 / 60)
        if done():
            return
    raise AssertionError(f"{type(scene).__name__}: not done after {frames} frames")


def white_tuna_swimming(island):
    return any(fish.art.name == "white_tuna" and not fish.mythical for fish in island.fish_list)


def missing_from_the_sea(island):
    """Every kind with no plain fish of its own in the water, and "mythical"
    if no rainbow one is swimming either. Empty when the sea is complete."""
    plain = {fish.art.name for fish in island.fish_list if not fish.mythical}
    missing = [art.name for art in island.shoal if art.name not in plain]
    if not any(fish.mythical for fish in island.fish_list):
        missing.append("mythical")
    return missing


def check_fishing(window, island, out):
    """Scene 2: walkable map, sixteen fish in the sea, a fish hooked by
    sight - the white tuna, which is always in the water - with the rod's
    sound as it comes out, the encounter settled with Catch, and the catch
    counted in the shared inventory and logged by kind for the checklist.
    There is no day's count and no new day any more."""
    state = island.state
    assert island.island is not None and island.island.land.mean() > 0.02
    assert island._can_stand(*island.character.feet)
    assert "white_tuna" in [art.name for art in island.shoal]
    assert len(island.fish_list) == island.SHOAL_SIZE == 16, len(island.fish_list)
    assert not missing_from_the_sea(island), missing_from_the_sea(island)
    run_until(window, island, 30, lambda: not island.fade.busy)
    island.on_draw()
    arcade.get_image().save(out / "fishing.png")

    rod_sounds = []
    rod_sound = get_rod_sound()
    rod_sound.play = lambda *args, **kwargs: rod_sounds.append(args)   # heard, not played
    island.on_key_press(arcade.key.Q, 0)
    island.on_key_release(arcade.key.Q, 0)
    del rod_sound.play
    assert island.character.rod_out and len(rod_sounds) == 1, rod_sounds
    # The white tuna the kitchen slices is always in the water. Left the
    # only plain one there, hooking it puts another one in.
    fish = next(fish for fish in island.fish_list
                if fish.art.name == "white_tuna" and not fish.mythical)
    for twin in [other for other in island.fish_list
                 if other.art is fish.art and not other.mythical and other is not fish]:
        island.fish_list.remove(twin)

    # The line reaches CAST_REACH from the boots and no further. A fish out
    # past that is too far to hook, and water out there too far to cast
    # into; pointing out there takes the hook only as far as the line goes.
    feet = island.character.feet
    far = [point for point in (island.island.random_sea_point() for _ in range(400))
           if math.dist(point, feet) > 2 * island.CAST_REACH]
    fish.center_x, fish.center_y = far[0]
    island.on_mouse_press(*far[0], arcade.MOUSE_BUTTON_LEFT, 0)
    assert island.met is None and island.notice == island.REACH_TEXT, island.notice
    open_water = next(point for point in far[1:] if island._fish_at(*point) is None)
    island.notice = ""
    island.on_mouse_press(*open_water, arcade.MOUSE_BUTTON_LEFT, 0)
    assert island.dialogue is None and island.notice == island.REACH_TEXT, island.notice
    island.on_mouse_motion(*open_water, 0, 0)
    assert math.dist((island.hook_x, island.hook_y), feet) < island.CAST_REACH
    assert island._hook_in_water()
    # Inland nothing is in reach: the water is too far to fish at all, and
    # the float hangs off the rod rather than the line crossing the island.
    island.character.place_feet(1200, 500)
    assert not island._at_the_shore() and not island._hook_in_water()
    island.on_mouse_press(*open_water, arcade.MOUSE_BUTTON_LEFT, 0)
    assert island.dialogue is None and island.notice == island.SHORE_TEXT, island.notice
    island.on_mouse_motion(*island._sea_near(1200, 500), 0, 0)
    assert not island._hook_in_water()
    island.on_draw()
    arcade.get_image().save(out / "fishing_out_of_reach.png")
    island.character.place_feet(*feet)
    # Swum within reach, the same fish can be hooked.
    fish.center_x, fish.center_y = island._sea_near(*feet)
    assert island._reaches(fish.center_x, fish.center_y)

    mythical = fish.mythical
    before = (state.inventory.sushi_fish, state.inventory.mythical_fish)
    island.on_mouse_press(fish.center_x, fish.center_y, arcade.MOUSE_BUTTON_LEFT, 0)
    assert island.met is fish.art
    assert fish not in island.fish_list and white_tuna_swimming(island)
    run_until(window, island, 120, lambda: window.current_view is not island)

    catching = window.current_view
    assert isinstance(catching, CatchingScene) and catching.state is state
    run_until(window, catching, 60, lambda: not catching.fade.busy)
    assert catching.dialogue.text.endswith("white tuna appeared!"), catching.dialogue.text
    # Met face to face, the player is drawn twice the island's size.
    assert catching.character.height >= 2 * island.character.height - 2, (
        catching.character.height, island.character.height)
    catching.dialogue.skip()
    catching.on_draw()
    arcade.get_image().save(out / "catching.png")
    check_pause(window, catching)
    assert catching.dialogue.options == [catching.PUNCH_ANSWER, catching.CATCH_ANSWER,
                                         catching.RUN_ANSWER]
    # Catch swings the net; whether it holds is a roll. Pinned here, since
    # this checks the flow - check_net_misses() takes the other branch. No
    # punches first: stunning the fish is optional.
    catching.chance = 1.0
    catching.dialogue.picked = catching.dialogue.options.index(catching.CATCH_ANSWER)
    catching.on_key_press(arcade.key.ENTER, 0)
    assert catching.swing_for > 0 and catching.dialogue is None
    run_until(window, catching, 90, lambda: catching.settled)
    assert catching.netted and catching.tries_left == catching.MAX_TRIES - 1
    catching.dialogue.skip()
    catching.on_key_press(arcade.key.ENTER, 0)
    run_until(window, catching, 60, lambda: window.current_view is island)

    after = (state.inventory.sushi_fish, state.inventory.mythical_fish)
    assert after == (before[0] + (not mythical), before[1] + mythical), (before, after)
    # A white tuna landed counts towards the kitchen's white tuna as well.
    assert state.inventory.white_tuna == (0 if mythical else 1), state.inventory.white_tuna
    # ...and is logged by kind for the fish storage - a mythical one apart.
    assert state.inventory.fish_caught.get("white_tuna", 0) == (0 if mythical else 1)
    assert state.inventory.fish_caught.get(MYTHICAL + "white_tuna", 0) == (1 if mythical else 0)
    assert island.met is None and not hasattr(island, "caught_today")
    # ENTER no longer starts a new day: the island stays as it is.
    island.on_key_press(arcade.key.ENTER, 0)
    island.on_key_release(arcade.key.ENTER, 0)
    assert window.current_view is island and state.day == 1


def check_net_misses(window, island):
    """Every swing missing: the player is asked again each time - never told
    how many tries are left - and after the last the fish gets away with
    nothing added to the inventory."""
    state = island.state
    before = (state.inventory.sushi_fish, state.inventory.mythical_fish)
    window.show_view(island)
    island._meet(island.shoal[0], False)
    run_until(window, island, 120, lambda: window.current_view is not island)
    catching = window.current_view
    assert isinstance(catching, CatchingScene)
    run_until(window, catching, 60, lambda: not catching.fade.busy)
    catching.chance = 0.0
    for left in range(catching.MAX_TRIES - 1, -1, -1):
        catching.dialogue.skip()
        catching.dialogue.picked = catching.dialogue.options.index(catching.CATCH_ANSWER)
        catching.on_key_press(arcade.key.ENTER, 0)
        run_until(window, catching, 90,
                  lambda: catching.swing_for == 0 and catching.dialogue is not None)
        assert catching.tries_left == left
        if left:
            assert catching.dialogue.options
            assert catching.dialogue.text == (f"Missed! The {catching.called} "
                                              "slipped out of the net."), catching.dialogue.text
    assert catching.fleeing and catching.settled and not catching.dialogue.options
    run_until(window, catching, 240, lambda: window.current_view is island)
    assert (state.inventory.sushi_fish, state.inventory.mythical_fish) == before


def check_punch_and_stun(window, island, out):
    """Punching a hooked fish before the net, on the net's own formula: each
    punch stuns it by chance (a mythical fish's smaller) and the fifth always
    does. Punch is the first answer and X mashes it: a punch counts once per
    press - not for X held down, nor inside the last one's cooldown - and
    lands with its flash and X, a shake of the screen, the fish knocked back
    and its sound. A net that misses a fish not yet stunned starts the
    punching over. Stunned: still, wobbling, stars over its head, Catch or
    Run only, the stun heard once - and the net cannot miss it. The dice are
    pinned throughout (random.random), so every branch is taken."""
    window.show_view(island)
    island._meet(island.shoal[0], False)
    run_until(window, island, 120, lambda: window.current_view is not island)
    catching = window.current_view
    assert isinstance(catching, CatchingScene)
    run_until(window, catching, 60, lambda: not catching.fade.busy)
    assert "X punch" in catching.FOOTER
    assert catching.dialogue.options == [catching.PUNCH_ANSWER, catching.CATCH_ANSWER,
                                         catching.RUN_ANSWER]
    assert catching.MAX_PUNCHES == catching.MAX_TRIES == 5
    assert 0 < catching.MYTHICAL_STUN_CHANCE < catching.STUN_CHANCE < 1

    def cool_down(scene):
        for _ in range(round(scene.HIT_COOLDOWN * 60) + 1):
            scene.on_update(1 / 60)

    def mash(scene):
        scene.on_key_press(arcade.key.X, 0)
        scene.on_key_release(arcade.key.X, 0)

    def pick(scene, answer):
        scene.dialogue.skip()
        scene.dialogue.picked = scene.dialogue.options.index(answer)
        scene.on_key_press(arcade.key.ENTER, 0)

    punches, stuns = [], []
    punch, stun = catching.punch_sound, catching.stun_sound
    punch.play = lambda *args, **kwargs: punches.append(args)     # heard, not played
    stun.play = lambda *args, **kwargs: stuns.append(args)
    roll = random.random
    try:
        random.random = lambda: 0.999999      # no punch lucky, no swing landing
        start = catching.fish_sprite.center_x
        catching.on_key_press(arcade.key.X, 0)
        assert catching.hits == 1 and len(punches) == 1 and len(catching.impacts) == 1
        catching.on_update(1 / 60)
        assert catching.fish_sprite.center_x > start              # knocked away from the player
        assert catching.shake != (0.0, 0.0) and not catching.stunned
        catching.on_draw()
        arcade.get_image().save(out / "catching_punch.png")
        catching.on_key_press(arcade.key.X, 0)          # still held down: no punch
        catching.on_key_release(arcade.key.X, 0)
        mash(catching)                                  # inside the cooldown: no punch
        assert catching.hits == 1 and len(punches) == 1, (catching.hits, punches)
        cool_down(catching)
        mash(catching)
        assert catching.hits == 2 and len(punches) == 2 and not catching.stunned
        # A net that misses a fish not yet stunned starts the punching over.
        pick(catching, catching.CATCH_ANSWER)
        run_until(window, catching, 90,
                  lambda: catching.swing_for == 0 and catching.dialogue is not None)
        assert catching.hits == 0 and not catching.stunned
        assert catching.dialogue.options == [catching.PUNCH_ANSWER, catching.CATCH_ANSWER,
                                             catching.RUN_ANSWER]
        assert catching.dialogue.text == f"Missed! The {catching.called} slipped out of the net."
        # Picking Punch hits as X does, and puts the same box straight back.
        cool_down(catching)
        box = catching.dialogue
        pick(catching, catching.PUNCH_ANSWER)
        assert catching.hits == 1 and catching.dialogue is box
        for hit in range(2, catching.MAX_PUNCHES):
            cool_down(catching)
            mash(catching)
            assert catching.hits == hit and not catching.stunned, hit
        cool_down(catching)
        mash(catching)                                  # however unlucky, the fifth stuns
        assert catching.hits == catching.MAX_PUNCHES and catching.stunned and len(stuns) == 1
        assert catching.dialogue.options == [catching.CATCH_ANSWER, catching.RUN_ANSWER]
        assert catching.dialogue.text == f"The {catching.called} is stunned!"
        # Stunned: no riding the water, a slow wobble, and no more punches.
        for _ in range(round(catching.KNOCKBACK_SECONDS * 60) + 2):
            catching.on_update(1 / 60)
        heights, angles = set(), set()
        for _ in range(60):
            catching.on_update(1 / 60)
            heights.add(round(catching.fish_sprite.center_y, 3))
            angles.add(round(catching.fish_sprite.angle, 2))
        assert heights == {catching.FISH_SPOT[1]}, heights
        assert len(angles) > 10 and max(map(abs, angles)) <= catching.WOBBLE_DEGREES, angles
        mash(catching)
        assert catching.hits == catching.MAX_PUNCHES and len(stuns) == 1
        catching.on_draw()
        arcade.get_image().save(out / "catching_stunned.png")
        # Stunned, the net cannot miss - not with no chance of its own and
        # the unluckiest roll there is.
        catching.chance = 0.0
        assert catching._catch_chance() == 1.0
        pick(catching, catching.CATCH_ANSWER)
        run_until(window, catching, 90, lambda: catching.settled)
        assert catching.netted and catching.tries_left == catching.MAX_TRIES - 2

        # A lucky first punch stuns at once.
        lucky = CatchingScene(island.state, island.shoal[0], island)
        window.show_view(lucky)
        run_until(window, lucky, 60, lambda: not lucky.fade.busy)
        random.random = lambda: 0.0
        mash(lucky)
        assert lucky.stunned and lucky.hits == 1
        # A mythical fish is tougher: a roll that would stun an ordinary one
        # does not stun it - though its fifth punch still does.
        mythical = CatchingScene(island.state, island.shoal[0], island, mythical=True)
        assert mythical.stun_chance == mythical.MYTHICAL_STUN_CHANCE
        window.show_view(mythical)
        run_until(window, mythical, 60, lambda: not mythical.fade.busy)
        between = (mythical.MYTHICAL_STUN_CHANCE + mythical.STUN_CHANCE) / 2
        random.random = lambda: between
        for hit in range(1, mythical.MAX_PUNCHES):
            cool_down(mythical)
            mash(mythical)
            assert mythical.hits == hit and not mythical.stunned, hit
        cool_down(mythical)
        mash(mythical)
        assert mythical.stunned and len(stuns) == 3
    finally:
        random.random = roll
        del punch.play, stun.play
    window.show_view(island)


def check_fishing_run_and_journal(window, island, out):
    """Shift held with WASD runs (the shared controls and character), legs
    and all, RUN_FACTOR times a walk;
    steps on the beach are sand and on the jetty's boards wood; Tab and M
    open the checklist and the map (one that does not sail), which hold the
    player still until ESCAPE closes them."""
    state = island.state
    window.show_view(island)
    run_until(window, island, 30, lambda: not island.fade.busy)
    character = island.character
    wood, sand = get_wood_step_sound(), get_sand_step_sound()
    # The pier and the jetty are boards; the beach past the pier's end is
    # sand, and a few steps along it play its clip for real - from part-way
    # in, SAND_STEP_START, which must not cost the sound.
    assert island._on_planks(*island.island.START)
    beach = (island.island.START[0] + 280, island.island.START[1])
    assert island._can_stand(*beach) and not island._on_planks(*beach)
    character.place_feet(*beach)
    assert island._footstep_sound() is sand
    sand_steps, play_sand = [], sand.play
    sand.play = lambda stop_after=None: (sand_steps.append(stop_after), play_sand(stop_after))
    island.on_key_press(arcade.key.D, 0)
    for _ in range(20):
        island.on_update(1 / 60)
    island.on_key_release(arcade.key.D, 0)
    del sand.play
    assert sand_steps and not sand.silent, "no sand footsteps on the beach"
    # Out along the jetty, where there is room to run before the captain.
    character.place_feet(1420, island.captain.feet[1] + 18)
    assert island._footstep_sound() is wood
    steps = []
    wood.play = lambda stop_after=None: steps.append(stop_after)  # heard, not played
    island.on_key_press(arcade.key.D, 0)
    for _ in range(3):              # turned round to face along it first
        island.on_update(1 / 60)

    def stride(frames=10):
        x, phase = character.base_x, character.bob_phase
        for _ in range(frames):
            island.on_update(1 / 60)
        return character.base_x - x, character.bob_phase - phase

    walked, walk_bob = stride()
    island.on_key_press(arcade.key.LSHIFT, 0)
    assert island.controls.running
    ran, run_bob = stride()
    island.on_key_release(arcade.key.LSHIFT, 0)
    assert not island.controls.running
    island.on_key_release(arcade.key.D, 0)
    del wood.play
    assert walked > 0 and abs(ran / walked - character.RUN_FACTOR) < 0.05, (walked, ran)
    assert abs(run_bob / walk_bob - character.RUN_FACTOR) < 0.05, (walk_bob, run_bob)
    assert steps and island._on_planks(*character.feet), "no footsteps on the boards"

    assert state.has_menu and state.has_map
    island.on_key_press(arcade.key.TAB, 0)
    island.on_key_release(arcade.key.TAB, 0)
    assert island.journal.active and island.journal.document.kind == MENU
    x = character.base_x
    island.on_key_press(arcade.key.D, 0)
    for _ in range(120):            # unfolded, and up long enough to read
        island.on_update(1 / 60)
    island.on_key_release(arcade.key.D, 0)
    assert character.base_x == x, "walked while the checklist was open"
    island.on_draw()
    arcade.get_image().save(out / "fishing_checklist.png")
    island.on_key_press(arcade.key.ESCAPE, 0)
    assert not island.journal.active and not island.pause.active
    island.on_key_press(arcade.key.M, 0)
    assert island.journal.active and island.journal.document.kind == MAP
    assert not island.journal.document.travel
    island.on_key_press(arcade.key.ESCAPE, 0)
    assert not island.journal.active and not island.pause.active


def check_island_colliders(island):
    """The fishing island's colliders fit what is painted: the palms' trunks,
    the house, the boat shed and the crane's foot block the boots, and the
    sand round them is open - up to the house's door, beside the garden,
    between it and the shed, and under the crane's hook. Canvas points with
    y measured down, as backdrop.OBSTACLES is."""
    def stands(x, down):
        return island._can_stand(x, SCREEN_HEIGHT - down)

    for open_sand in ((1330, 410), (1700, 400), (1600, 495), (1410, 600), (1130, 300)):
        assert stands(*open_sand), f"{open_sand} should be open sand"
    for solid in ((1300, 300), (1600, 650), (1485, 680), (791, 365), (893, 410),
                  (937, 462), (939, 748), (1004, 705), (1081, 746),
                  # the palms' leaves, and the shade between them and the trunks
                  (830, 260), (1000, 600), (1100, 640), (795, 300), (940, 680)):
        assert not stands(*solid), f"{solid} should block the boots"


def check_island_ambience(window, island):
    """The fishing island's sea and wind. The sea washing in plays alongside
    the music (or keeps as quiet as it, on a machine with no sound) and stops
    with it; the swell's crests come up solid white; and a gust bends the
    palms' crowns and the grass, by whole pixels, which all stand still where
    they were painted with the effects off (F5)."""
    window.show_view(island)
    sea, music = island.sea, island.music
    assert sea is get_sea_ambience() and sea is not music
    assert sea.playing or sea.silent
    for _ in range(90):
        island.on_update(1 / 60)
    assert max(crest.alpha for crest in island.waves.sprites) == 255
    # ...and only ever over open water, never the jetty, the pier or the sand.
    for _ in range(600):
        island.on_update(1 / 60)
        for crest in island.waves.sprites:
            if crest.alpha:
                half = crest.width / 2
                assert all(island._is_sea(crest.center_x + along, crest.center_y)
                           for along in (-half, 0.0, half)), (crest.center_x, crest.center_y)

    wind = island.wind
    assert wind is not None and len(wind.pieces) >= 9 and len(wind.sprites) > 100
    wind.gust_at = wind.time
    for _ in range(round((GUST_RISE + 0.4) * 60)):
        island.on_update(1 / 60)
    assert wind.gust > 0.9, wind.gust
    moved = [sprite.center_x - rest for piece in wind.pieces
             for sprite, rest, _bend in piece.strips]
    assert max(moved) >= 3 and all(step == round(step) for step in moved), max(moved)
    island.on_key_press(arcade.key.F5, 0)            # effects off
    island.on_update(1 / 60)
    assert all(sprite.center_x == rest for piece in wind.pieces
               for sprite, rest, _bend in piece.strips)
    assert not wind.leaves and not wind.streaks
    island.on_draw()
    island.on_key_press(arcade.key.F5, 0)            # and on again
    island.on_hide_view()
    assert not sea.playing and not music.playing


def check_fish_storage(window, island, out):
    """The fish storage: a button under the objective card opening the
    record of every fish landed, by kind and how many. While it is open the
    player stands still and a click - even on the sea - only puts it away;
    ESCAPE puts it away too, before it would pause. The checklist no longer
    carries the record."""
    state = island.state
    window.show_view(island)
    island.on_update(1 / 60)
    storage = island.storage
    left, bottom, right, top = storage.button
    assert top < island.objective.bottom, "the button is not under the objective card"
    assert storage.icon_is_crate, "the button shows no crate of fish"
    for species in ("salmon", "salmon", "white_tuna"):
        state.inventory.add_fish(species)
    # A mythical catch goes in by its kind as well, apart from the ordinary
    # ones, and stays there whatever becomes of the fish.
    mythical_kind = island.shoal[0].name
    before = storage.caught.get(MYTHICAL + mythical_kind, 0)
    island.met, island.met_mythical = island.shoal[0], True
    island.came_back(True)
    island.dialogue = None
    assert storage.caught[MYTHICAL + mythical_kind] == before + 1, storage.caught
    middle = ((left + right) / 2, (bottom + top) / 2)
    island.on_mouse_press(*middle, arcade.MOUSE_BUTTON_LEFT, 0)
    assert storage.open and storage.caught["salmon"] >= 2
    island.on_update(1 / 60)
    island.on_draw()
    arcade.get_image().save(out / "fishing_storage.png")
    feet = island.character.feet
    island.on_key_press(arcade.key.D, 0)
    for _ in range(20):
        island.on_update(1 / 60)
    island.on_key_release(arcade.key.D, 0)
    assert island.character.feet == feet, "walked with the fish storage open"
    sea = island.island.random_sea_point()
    island.on_mouse_press(*sea, arcade.MOUSE_BUTTON_LEFT, 0)
    assert not storage.open and island.dialogue is None and island.bite_in == 0
    island.on_mouse_press(*middle, arcade.MOUSE_BUTTON_LEFT, 0)
    assert storage.open
    island.on_key_press(arcade.key.ESCAPE, 0)
    assert not storage.open and not island.pause.active
    assert not hasattr(DocumentPopup, "_draw_catch"), "the checklist still lists the catch"


def check_shoal_restocks(island):
    """Every kind of fish, and a mythical one, is always in the sea. A fresh
    sea starts with all of them, and hooking the last of any of them - a
    kind, or the last rainbow - puts another of it in, the water keeping its
    number."""
    assert len(island.shoal) == 10, [art.name for art in island.shoal]
    for _ in range(40):                       # whatever the dice say
        island.fish_list.clear()
        for _ in range(island.SHOAL_SIZE):
            island._spawn_fish()
        assert not missing_from_the_sea(island), missing_from_the_sea(island)
    for kind in [art.name for art in island.shoal] + ["mythical"]:
        def same(fish):
            return fish.mythical if kind == "mythical" else (
                fish.art.name == kind and not fish.mythical)
        last, *spare = [fish for fish in island.fish_list if same(fish)]
        for fish in spare:                    # leave it the last of its kind
            island.fish_list.remove(fish)
        count = len(island.fish_list)
        island._hook(last)
        island.met, island.mark_for = None, 0.0
        assert last not in island.fish_list and len(island.fish_list) == count, kind
        assert len([fish for fish in island.fish_list if same(fish)]) == 1, kind
        assert not missing_from_the_sea(island), (kind, missing_from_the_sea(island))


def check_map_art():
    """Momoshima on the archipelago map is drawn a map pixel to a pixel, like
    the farm and the restaurant, not in the two-pixel blocks that blurred it.
    In blocks, nearly every pixel matches the one beside it in its block."""
    image = np.asarray(Image.open(ARCHIPELAGO_MAP).convert("RGB")).astype(int)
    left, top, right, bottom = PAINTING_BOX
    painting = image[top:bottom, left:right]
    pairs = painting[:, 0:-1:ART] == painting[:, 1::ART]
    alike = pairs.all(axis=2).mean()
    assert alike < 0.6, f"{alike:.0%} of Momoshima's pixels repeat in pairs - blocky again"


def check_fishing_dev_keys(window, island):
    """F1-F6 on the fishing island: each does its job and draws."""
    window.show_view(island)
    shoal = len(island.fish_list)
    island.on_key_press(arcade.key.F2, 0)
    assert len(island.fish_list) == shoal + 1 and island.fish_list[-1].mythical
    for key in (arcade.key.F1, arcade.key.F3, arcade.key.F5, arcade.key.F6):
        island.on_key_press(key, 0)
    assert island.show_mask and island.show_footprints and island.show_objects
    assert not island.effects_on
    island.on_key_press(arcade.key.F4, 0)
    assert island.editor.active
    island.on_update(1 / 60)
    island.on_draw()
    island.on_key_press(arcade.key.F4, 0)
    assert not island.editor.active
    island.on_draw()


def check_captain(window, island, out):
    """Scene 2's Captain Hook: the jetty walks out to him (and he turns to
    look), holding E by him gives his request, a Mythical Fish landed
    afterwards sends the player back to him, handing it over trades it for
    the boat ticket, and after that his chart sails the player to the farm
    in his boat, once the two of them have walked down the gangplank into
    it. The objective card follows along, changing only once each line is
    read."""
    state = island.state
    state.inventory.mythical_fish = 0
    window.show_view(island)

    def objective(starts):
        island.on_update(1 / 60)
        text = island.objective.text
        assert text == island._objective() and text.startswith(starts), text

    objective("Talk to Captain Hook")
    captain = island.captain
    # Landed on his jetty, the player is near enough for him to look at
    # them; out on the pier, nobody is, and he faces out from the jetty.
    assert captain.sprite.texture is not island.captain_looks["south"]
    island.character.place_feet(*island.island.START)
    island.on_update(1 / 60)
    assert captain.sprite.texture is island.captain_looks["south"]
    x, y = captain.feet
    assert not island._can_stand(x, y), "the captain's boots are walkable"
    # Out along the jetty from its west end, up to him - and he turns to look.
    island.character.place_feet(1420, y + 18)
    island.on_key_press(arcade.key.D, 0)
    run_until(window, island, 400, lambda: captain.in_range(*island.character.feet))
    island.on_key_release(arcade.key.D, 0)
    assert captain.sprite.texture is island.captain_looks["west"]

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

    def click_on(text):
        # A left click anywhere goes the way ENTER does: the first shows the
        # rest of a line still arriving, the next moves on.
        assert island.dialogue is not None and island.dialogue.text == text, text
        assert not island.dialogue.finished
        island.on_mouse_press(300, 900, arcade.MOUSE_BUTTON_LEFT, 0)
        assert island.dialogue.text == text and island.dialogue.finished, text
        island.on_mouse_press(300, 900, arcade.MOUSE_BUTTON_LEFT, 0)

    hold_e()
    assert island.dialogue.speaker == SPEAKER
    island.dialogue.skip()
    island.on_draw()
    arcade.get_image().save(out / "captain.png")
    # The card holds the old objective until the request has been read.
    assert island.objective.text.startswith("Talk to Captain Hook")
    read_on(REQUEST[0])
    click_on(REQUEST[1])          # the last line: the click ends the conversation
    assert island.dialogue is None and state.captain_met and not state.inventory.boat_ticket
    objective("Catch a shimmering Mythical Fish")

    island.met, island.met_mythical = island.shoal[0], True
    island.came_back(True)
    assert window.current_view is island and state.inventory.mythical_fish == 1
    click_on(RETURNING)
    assert island.dialogue is None
    objective("Bring the Mythical Fish")

    hold_e()
    assert island.character.held == "catch" and island.held_mythical
    read_on(DEAL)
    assert state.inventory.boat_ticket and state.captain_unlocked
    assert state.inventory.mythical_fish == 0 and island.popup.active
    run_until(window, island, 240, lambda: not island.popup.active)
    # Then the three fish the kitchen slices, named until each is caught.
    inventory = state.inventory
    inventory.salmon = inventory.red_tuna = inventory.white_tuna = 0
    objective("Catch a salmon, a red tuna and a white tuna.")
    island.on_draw()
    arcade.get_image().save(out / "fishing_objective.png")
    # The checklist keeps the traded fish's quest ticked.
    assert DocumentPopup(MENU, state)._quest_done()
    inventory.add_fish("white_tuna")
    objective("Catch a salmon and a red tuna.")
    inventory.add_fish("tuna")                 # the sheet's tuna is the red tuna
    objective("Catch a salmon.")
    inventory.add_fish("salmon")
    objective("Ask Captain Hook to sail you")

    # The ticket is passage: his chart - the travel map - opens on his line,
    # the farm is picked off it, and his own boat sails there.
    hold_e()
    read_on(PASSAGE)
    chart = island.journal.document
    assert island.journal.active and chart is not None and chart.travel
    for _ in range(40):
        island.on_update(1 / 30)
    x, y, _, _ = chart._island_box("farming")
    island.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    assert island.journal.confirm is not None
    island.journal.confirm.picked = 0
    island.character.carry_rod(True)
    island.on_key_press(arcade.key.ENTER, 0)
    # "Set sail": first the two of them walk down the gangplank into his
    # boat, the rod put away, and nothing the keys or the mouse do counts.
    boarding = island.boarding
    assert window.current_view is island and boarding is not None
    assert not island.journal.active and not island.journal.travel
    assert not island.character.rod_out
    first = boarding.order[0]
    run_until(window, island, 240, lambda: len(boarding.paths[first]) < 3)
    island.on_key_press(arcade.key.W, 0)
    assert island.controls.direction == (0, 0)
    island.on_key_release(arcade.key.W, 0)
    island.on_mouse_press(300, 900, arcade.MOUSE_BUTTON_LEFT, 0)
    assert island.dialogue is None and not island.journal.active
    island.on_draw()
    arcade.get_image().save(out / "captain_boarding.png")
    run_until(window, island, 600, lambda: window.current_view is not island)
    assert boarding.aboard and boarding.sailed
    for who, feet in (("player", island.character.feet), ("captain", island.captain.feet)):
        assert math.dist(feet, ABOARD[who]) < 1, (who, feet)
    assert island._on_planks(*island.character.feet)    # the boat's deck is wood
    sailing = window.current_view
    assert isinstance(sailing, CaptainsBoat) and sailing.destination == "farming"
    assert len(sailing.boat) == 4 and sailing.boat[0].height == 112
    # From his jetty: the sea route sets out from the open water off its tip.
    assert math.dist(sailing.path[0], sailing._point(DOCKS["fishing"])) < 40, sailing.path[0]
    while sailing._progress() < 0.5:
        sailing.on_update(1 / 30)
    sailing.on_draw()
    arcade.get_image().save(out / "captain_sailing.png")
    if sailing.loading is not None:
        sailing.loading.join(timeout=60)     # the farm loads while he sails
    sailing.on_key_press(arcade.key.ENTER, 0)
    run_until(window, sailing, 120, lambda: window.current_view is not sailing)
    assert isinstance(window.current_view, FarmIslandScene) and state.island == "farming"


def main():
    window = GameWindow()
    # One process here holds every island's art at once - the restaurant's
    # and the fishing island's backdrops stay cached, and the farm adds
    # eighteen full-canvas overlays (about 28 megapixels) - which comes to
    # more than an 8192x8192 texture atlas fits. Grown mid-run, from inside
    # one of arcade's repacks, the atlas fails to get its 16384 framebuffer
    # on this machine's driver, though the GPU has gigabytes free. Grown
    # here, before anything is in it, it works.
    window.ctx.default_atlas.resize((16384, 16384))
    try:
        out = Path(GENERATED_DIR) / "architecture-preview"
        out.mkdir(parents=True, exist_ok=True)
        state = GameState()
        # From the title screen the Controls guide lists every control.
        everything = guide_rows(GuideScene(state))
        assert {"Take out or put away the rod", "Hold to run", "Open the island map",
                "Back out of a question", "Punch a hooked fish to stun it"} <= everything, everything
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
        check_runs(window, restaurant)
        # The dock opens the map in travel mode; choosing Momoshima asks to
        # set sail, and the sailing cutscene lands the player on the island.
        restaurant._travel()
        travel_map = restaurant.document
        assert window.current_view is restaurant and travel_map is not None and travel_map.travel
        for _ in range(40):
            restaurant.on_update(1 / 30)
        x, y, _, _ = travel_map._island_box("fishing")
        restaurant.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
        assert restaurant.document is None
        assert restaurant.dialogue.options == [restaurant.SAIL, restaurant.STAY]
        restaurant.dialogue.picked = 0
        restaurant.on_key_press(arcade.key.ENTER, 0)
        sailing = window.current_view
        assert isinstance(sailing, SailingScene) and sailing.destination == "fishing"
        # Ties up at the jetty, Momoshima's dock on the map.
        assert math.dist(sailing.path[-1], sailing._point(DOCKS["fishing"])) < 40, sailing.path[-1]
        sailing.on_key_press(arcade.key.ENTER, 0)      # skip to the arrival
        run_until(window, sailing, 60, lambda: window.current_view is not sailing)
        fishing = window.current_view
        assert isinstance(fishing, FishIslandScene) and fishing.state is state
        assert state.island == "fishing"
        # Landed on the jetty, at the head of its gangplank - not the pier.
        assert math.dist(fishing.character.feet, LANDING) < 2, fishing.character.feet
        check_pause(window, fishing)
        check_fishing(window, fishing, out)
        check_net_misses(window, FishIslandScene(state))
        check_punch_and_stun(window, FishIslandScene(state), out)
        check_fishing_run_and_journal(window, FishIslandScene(state), out)
        check_captain(window, FishIslandScene(state), out)
        check_fishing_dev_keys(window, FishIslandScene(state))
        check_island_colliders(FishIslandScene(state))
        check_shoal_restocks(FishIslandScene(state))
        check_map_art()
        check_island_ambience(window, FishIslandScene(state))
        check_fish_storage(window, FishIslandScene(state), out)
        check_runs(window, FishIslandScene(state))

        state.inventory.eggs = 2
        farm = FarmIslandScene(state)
        check_pause(window, farm)
        check_runs(window, farm)
        farm.on_update(1 / 60)
        farm.on_draw()
        arcade.get_image().save(out / "farm.png")
        farm._enter_barn()
        doorway = window.current_view
        run_until(window, doorway, 120, lambda: isinstance(window.current_view, BarnInteriorScene))
        barn = window.current_view
        assert isinstance(barn, BarnInteriorScene) and barn.state is state
        check_pause(window, barn)
        check_runs(window, barn)
        barn.on_draw()
        barn._leave()
        doorway = window.current_view
        run_until(window, doorway, 120, lambda: isinstance(window.current_view, FarmIslandScene))
        assert isinstance(window.current_view, FarmIslandScene)
        assert window.current_view.state is state and state.inventory.eggs == 2
        returned_farm = window.current_view

        # A state of its own: building the kitchen tops up its pantry.
        kitchen = KitchenScene(GameState())
        check_pause(window, kitchen)
        check_runs(window, kitchen)
        window.show_view(returned_farm)

        returned_farm.on_key_press(arcade.key.ESCAPE, 0)
        assert returned_farm.pause.active
        returned_farm.pause._handle_choice(returned_farm.pause.QUIT)
        assert isinstance(window.current_view, TitleScene)
        assert window.current_view.state is state
        print("PASS: title/character/restaurant, modal Escape, pause/settings/guide return, "
              "documents, fishing island/white tuna/jetty landing/rod sound/encounter/catch log, net misses "
              "and getaway, punching a fish to stun it (X mashed, cooldown, a chance a punch "
              "and the fifth for certain, a mythical one tougher, a stunned one never missed), fishing run/sand and wood steps/checklist/map, Captain Hook's "
              "trade (clicked through), the walk aboard and his boat to the farm, the "
              "objective card, "
              "fishing F1-F6, island colliders (palms, house, shed), every kind and a mythical "
              "fish always in the sea, Momoshima sharp on the map, fish storage, sea ambience, solid "
              "wave crests and wind in the palms and grass, "
              "farm/barn, Shift runs and Space hops with its sound in "
              "restaurant/fishing/farm/barn/kitchen, "
              "the Controls guide per scene, quit to title, "
              "shared state, rendering")
    finally:
        window.close()


if __name__ == "__main__":
    main()
