"""Graphical checks for Scene 4, the kitchen, with a real window.

Run from the project root:
    python tools/check_kitchen.py              # every phase built so far
    python tools/check_kitchen.py --phase 01

Previews are written to generated_assets/kitchen-preview/. This needs a
desktop with OpenGL (on Windows if WSL has no display) and may play game
audio. Each phase adds one check_phase_NN function and registers it in
CHECKS.
"""

import argparse
import json
import math
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arcade

from dev.run_kitchen import seeded_state
from game.app.constants import GENERATED_DIR
from game.app.window import GameWindow
from game.locations.kitchen import events as kitchen_events
from game.locations.kitchen import geometry, layout
from game.locations.kitchen.fx import presets
from game.locations.kitchen.scene import KitchenScene
from game.locations.kitchen.stations import base as station_base
from game.locations.kitchen.stations import kama_rules
from game.locations.kitchen.stations.demo import ClickTargetStep, PracticeStation
from game.locations.kitchen.stations.counter import BOARD, SLOTS, MouldStep, SliceStep
from game.locations.kitchen.stations.fried_rice import PlateStep, TossStep
from game.locations.kitchen.stations.gyudon import BEEF_PLATE, SPOTS, EggStep, SlideStep
from game.locations.kitchen.stations.hangiri import SeasonStep
from game.locations.kitchen.stations.kama import SCOOP_REST, HeatStep, RestStep
from game.locations.kitchen import progress as kitchen_progress
from game.locations.kitchen import scoring
from tools.check_gameplay import check_pause

OUT = Path(GENERATED_DIR) / "kitchen-preview"
STEP = 1 / 60


def save(scene, name):
    """Draw one frame and keep it as a preview."""
    scene.on_draw()
    path = OUT / name
    arcade.get_image().save(path)
    print(f"  preview {path.relative_to(Path(GENERATED_DIR).parent).as_posix()}")


def furniture_regions():
    """The outline's furniture regions (canvas pixels, y DOWN), converted the
    way the backdrop converts them."""
    with open(layout.OUTLINE_JSON, encoding="utf-8") as source:
        data = json.load(source)
    return {region["name"]: geometry.image_to_canvas(region["points"],
                                                     data["reference_size"])
            for region in data.get("blocked_regions", [])}


def place(scene, point, facing=None):
    scene.character.place_feet(*point)
    if facing:
        scene.character.face(facing)
    scene.character.update_animation(0.0)


def deep_inside(x, y_down, region, margin=2):
    """Inside the polygon by more than `margin` px in every direction.

    The rasterised mask and the exact polygon may disagree by a pixel along
    an edge, so a point right on the edge proves nothing either way."""
    return all(geometry.point_in_polygon(x + dx, y_down + dy, region)
               for dx, dy in ((0, 0), (margin, 0), (-margin, 0), (0, margin), (0, -margin)))


def walk(scene, keys, seconds, regions):
    """Hold `keys` for `seconds` of scene time.

    After every frame the boots must still fit, and must be outside every
    piece of furniture. Returns where he ended up."""
    for key in keys:
        scene.on_key_press(key, 0)
    try:
        for _ in range(int(seconds / STEP)):
            scene.on_update(STEP)
            x, y = scene.character.feet
            assert scene.can_stand(x, y), f"boots left the floor at {(round(x), round(y))}"
            for name, region in regions.items():
                assert not deep_inside(x, geometry.flip(y), region), \
                    f"walked into the {name} at {(round(x), round(y))}"
    finally:
        for key in keys:
            scene.on_key_release(key, 0)
    return scene.character.feet


def reachable(scene, start, step=8):
    """Every grid point the boots can be walked to from `start`, judged by
    the running scene's own can_stand."""
    reached = {start}
    frontier = [start]
    while frontier:
        x, y = frontier.pop()
        for nx, ny in ((x + step, y), (x - step, y), (x, y + step), (x, y - step)):
            if (nx, ny) not in reached and 0 <= nx <= 1920 and 0 <= ny <= 1080 \
                    and scene.can_stand(nx, ny):
                reached.add((nx, ny))
                frontier.append((nx, ny))
    return reached


def check_phase_01(window):
    regions = furniture_regions()
    for character in ("female", "male"):
        scene = KitchenScene(seeded_state(character))
        window.show_view(scene)
        assert scene.backdrop is not None, "kitchen.jpg did not load"
        assert scene.depth_pieces, "no depth pieces were cut"
        height = scene.character.height
        assert 100 <= height <= 160, f"player is {height:.0f} px tall, expected about 130"

        for name, point in layout.WALK_TARGETS.items():
            assert scene.can_stand(*point), f"{name} {point} does not fit the boots"
        reached = reachable(scene, layout.ENTRANCE_INSIDE)
        for name, (x, y) in layout.WALK_TARGETS.items():
            nearest = min(abs(rx - x) + abs(ry - y) for rx, ry in reached)
            assert nearest <= 8, f"{name} cannot be walked to from the door"

        # Push into the table, the counter, the walls and the front edge:
        # never through them.
        place(scene, layout.SERVE_STAND)
        walk(scene, (arcade.key.S, arcade.key.D), 2.5, regions)
        place(scene, layout.STAND_SPOTS["counter"])
        walk(scene, (arcade.key.W,), 2.0, regions)
        place(scene, layout.ENTRANCE_INSIDE)
        walk(scene, (arcade.key.W, arcade.key.A), 3.0, regions)
        place(scene, layout.PASS_STAND)
        walk(scene, (arcade.key.S,), 2.0, regions)

        # Depth: in front of the counter at the board, behind it from the
        # stove side.
        counter = next(piece for piece in scene.depth_pieces if piece.name == "counter")
        place(scene, layout.STAND_SPOTS["counter"], "north-east")
        assert counter not in scene.pieces_hiding_player(), \
            "the counter hides the player standing at the board"
        save(scene, f"01_front_{character}.png")
        place(scene, (1250, 560), "south-west")
        assert counter in scene.pieces_hiding_player(), \
            "the counter does not hide the player standing behind it"
        save(scene, f"01_behind_{character}.png")

        place(scene, layout.ENTRANCE_INSIDE, "north-east")
        check_pause(window, scene)
        if character == "female":
            save(scene, "01_walkable.png")
            scene.on_key_press(arcade.key.F1, 0)
            save(scene, "01_mask.png")
            scene.on_key_press(arcade.key.F1, 0)
            scene.on_key_press(arcade.key.F4, 0)
            assert scene.editor.active, "F4 did not open the collider editor"
            scene.on_key_press(arcade.key.ESCAPE, 0)   # closes the editor, not pause
            assert not scene.editor.active and not scene.pause.active
    print("PASS phase 01: both characters load at about 1.5x; every stand spot fits "
          "and is reachable from the door; table, counter, walls and front edge hold; "
          "counter depth correct from both sides; pause/settings/guide return; "
          "F1 mask; F4 editor opens and closes")


def run(scene, seconds):
    for _ in range(round(seconds / STEP)):
        scene.on_update(STEP)


def run_until(scene, condition, limit=10.0, what="condition"):
    for _ in range(round(limit / STEP)):
        if condition():
            return
        scene.on_update(STEP)
    raise AssertionError(f"timed out waiting for {what}")


def tap(scene, key):
    scene.on_key_press(key, 0)
    scene.on_key_release(key, 0)


def hold(scene, key, seconds):
    scene.on_key_press(key, 0)
    run(scene, seconds)
    scene.on_key_release(key, 0)


def practice_at(scene, *names):
    """Put the two-step practice station back at these spots, so the station
    framework and the cooking order can still be checked on their own."""
    scene.STATIONS = {**scene.STATIONS, **{name: PracticeStation for name in names}}
    return scene


def practice_kama(scene):
    return practice_at(scene, "kama")


def check_phase_02(window):
    scene = practice_kama(KitchenScene(seeded_state("female")))
    window.show_view(scene)
    finished, closed = [], []
    scene.events.subscribe(kitchen_events.STEP_FINISHED,
                           lambda **data: finished.append(data["result"]))
    scene.events.subscribe(kitchen_events.STATION_CLOSED,
                           lambda **data: closed.append(data["station"]))

    # Away from every station, holding E does nothing.
    place(scene, layout.ENTRANCE_INSIDE)
    hold(scene, arcade.key.E, 1.0)
    assert scene.panel is None, "a station opened away from any stand spot"

    # At the kama the prompt fills and the practice station opens, zooming in.
    place(scene, layout.STAND_SPOTS["kama"], "north")
    run(scene, 0.1)
    save(scene, "02_glow.png")
    scene.on_key_press(arcade.key.E, 0)
    run_until(scene, lambda: scene.panel is not None, 2.0, "the kama to open")
    scene.on_key_release(arcade.key.E, 0)
    assert scene.panel.station_id == "kama"
    run(scene, 0.22)
    assert 0.0 < scene.panel.zoom_amount < 1.0, "the camera is not mid-zoom"
    save(scene, "02_zoom.png")

    # Step 1, by keyboard. SPACE goes to the panel, not to the player's hop.
    panel = scene.panel
    run_until(scene, lambda: panel.accepts_input, 2.0, "the first step")
    run(scene, 0.5)
    assert panel.demo_alpha > 0.0, "no ghost demo at the start of the step"
    save(scene, "02_panel_space.png")
    tap(scene, arcade.key.SPACE)
    run(scene, 0.1)
    assert panel.phase == station_base.RESULT and panel.results[-1].stars == 3
    run(scene, 0.6)
    save(scene, "02_result.png")

    # Step 2, by mouse: a click in the middle of the target.
    run_until(scene, lambda: panel.accepts_input, 2.0, "the second step")
    run(scene, 0.5)
    save(scene, "02_panel_target.png")
    x, y = panel.context.at(*ClickTargetStep.TARGET)
    scene.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    scene.on_mouse_release(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    run_until(scene, lambda: panel.phase == station_base.SUMMARY, 3.0, "the summary")
    save(scene, "02_summary.png")
    run_until(scene, lambda: scene.panel is None, 4.0, "the panel to close")
    assert [result.stars for result in finished] == [3, 3]
    assert closed == ["kama"]
    assert scene.world_camera.amount == 0.0

    # The finished kama stays shut; the hangiri is next.
    hold(scene, arcade.key.E, 1.0)
    assert scene.panel is None, "the finished kama opened again"
    assert scene.available_stations() == ["hangiri"]

    # Presenter keys, and pause in the middle of a panel.
    scene = practice_kama(KitchenScene(seeded_state("male")))
    window.show_view(scene)
    place(scene, layout.ENTRANCE_INSIDE)
    tap(scene, arcade.key.F7)
    assert scene.panel is not None, "F7 did not open the next station"
    assert scene.character.feet == layout.STAND_SPOTS["kama"]
    panel = scene.panel
    run_until(scene, lambda: panel.accepts_input, 2.0, "the first step")
    tap(scene, arcade.key.ESCAPE)
    assert scene.pause.active and scene.panel is panel, "ESCAPE closed the panel"
    frozen = (panel.timer, panel.current.elapsed)
    run(scene, 1.0)
    assert (panel.timer, panel.current.elapsed) == frozen, "the panel ran while paused"
    tap(scene, arcade.key.ESCAPE)
    assert not scene.pause.active
    feet = scene.character.feet
    hold(scene, arcade.key.W, 0.3)
    assert scene.character.feet == feet, "the player walked while a panel was open"
    tap(scene, arcade.key.F8)
    run(scene, 0.05)
    assert panel.results[-1].details.get("presenter"), "F8 did not finish the step"
    for _ in range(6):          # rush the result beat, step 2 and the summary
        tap(scene, arcade.key.F8)
        run(scene, 0.05)
    run_until(scene, lambda: scene.panel is None, 3.0, "the panel to close")
    assert [result.stars for result in panel.results] == [3, 3]
    print("PASS phase 02: kama glows and opens on a held E, camera zooms in and out, "
          "both practice steps score by keyboard and mouse, ghost demo, result and "
          "summary beats, finished station stays shut, pause freezes the panel, "
          "F7 opens the next station, F8 finishes steps")


def play_station(scene, name):
    """Walk to a station, hold E to open it, and rush it with F8."""
    place(scene, layout.STAND_SPOTS[name])
    scene.on_key_press(arcade.key.E, 0)
    run_until(scene, lambda: scene.panel is not None, 2.0, f"{name} to open")
    scene.on_key_release(arcade.key.E, 0)
    for _ in range(200):
        if scene.panel is None:
            return
        tap(scene, arcade.key.F8)
        run(scene, 0.05)
    raise AssertionError(f"{name} never closed")


def check_phase_03(window):
    state = seeded_state("female")
    state.inventory.eggs = 0
    scene = KitchenScene(state)
    window.show_view(scene)
    assert state.inventory.eggs == 0, "the kitchen topped up the pantry; it must not"
    assert scene.available_stations() == ["kama"]
    run(scene, 0.5)
    save(scene, "03_hud_start.png")

    # Rice first, then the dishes in an order of the player's choosing.
    for name in ("kama", "hangiri", "stove_fried", "counter"):
        assert name in scene.available_stations(), f"{name} should be open now"
        play_station(scene, name)
    run(scene, 0.4)
    save(scene, "03_banner.png")
    run(scene, 3.0)
    save(scene, "03_hud_mid.png")
    play_station(scene, "stove_gyudon")
    run(scene, 3.0)

    assert scene.progress.stage == "serve" and scene.available_stations() == []
    assert scene.progress.objective() == "Pick up the feast at the pass"
    inv = state.inventory
    assert (inv.processed_rice, inv.beef, inv.eggs) == (0, 0, 0)
    assert (inv.salmon, inv.red_tuna, inv.white_tuna, inv.carrot, inv.onion, inv.corn) == (0,) * 6
    assert (inv.dish_nigiri_sushi, inv.dish_gyudon, inv.dish_fried_rice) == (1, 1, 1)
    assert all(scene.progress.dish_stars(dish) == 3 for dish in ("nigiri", "gyudon", "fried_rice"))
    save(scene, "03_hud_serve.png")

    tap(scene, arcade.key.TAB)
    assert scene.document is not None, "TAB did not open the checklist"
    run(scene, 1.5)
    save(scene, "03_checklist.png")
    tap(scene, arcade.key.ESCAPE)
    assert scene.document is None and not scene.pause.active

    scene = KitchenScene(seeded_state("male"))
    scene.skip_to_stage("dishes")
    assert scene.progress.rice_ready and scene.progress.stage == "dishes"
    print("PASS phase 03: the kitchen does not top up the pantry, rice first then dishes "
          "in any order, ingredients used up, dishes recorded with stars, serving "
          "objective, Tab checklist, skip to a stage")


def check_phase_04(window):
    scene = KitchenScene(seeded_state("female"))
    window.show_view(scene)
    fx = scene.fx

    # Every preset once, in a labelled grid.
    for index, (name, preset) in enumerate(presets.ALL.items()):
        x, y = 260 + (index % 5) * 350, 820 - (index // 5) * 300
        fx.screen.burst(preset, x, y, floor=y - 70)
        fx.pop(name, x, y - 120)
    run(scene, 0.3)
    save(scene, "04_particles.png")

    tap(scene, arcade.key.F5)
    assert not fx.enabled and len(fx.screen) == 0, "F5 did not clear the effects"
    fx.screen.burst(presets.STEAM, 960, 540)
    assert len(fx.screen) == 0, "particles were made with effects off"
    save(scene, "04_fx_off.png")
    tap(scene, arcade.key.F5)
    assert fx.enabled

    for _ in range(30):
        fx.world.burst(presets.STEAM, 960, 540, count=50)
    assert len(fx.world) <= fx.world.CAP, "the particle cap did not hold"

    frames = 120
    started = time.perf_counter()
    for _ in range(frames):
        fx.world.burst(presets.SMOKE, 960, 540, count=5)
        scene.on_update(STEP)
        scene.on_draw()
    per_frame = (time.perf_counter() - started) / frames * 1000
    print(f"  {len(fx.world)} particles: {per_frame:.1f} ms per frame (update + draw)")

    # A finished practice step answers with effects.
    scene = practice_kama(KitchenScene(seeded_state("female")))
    window.show_view(scene)
    tap(scene, arcade.key.F7)
    run_until(scene, lambda: scene.panel.accepts_input, 2.0, "the first step")
    tap(scene, arcade.key.SPACE)
    run(scene, 0.05)
    assert len(scene.fx.screen) > 0, "finishing a step made no particles"
    print("PASS phase 04: every particle preset draws, F5 switches effects off and on, "
          "the cap holds, a finished step makes particles")


def frame_ms(scene, frames=60):
    started = time.perf_counter()
    for _ in range(frames):
        scene.on_update(STEP)
        scene.on_draw()
    return (time.perf_counter() - started) / frames * 1000


def check_phase_05(window):
    scene = KitchenScene(seeded_state("female"))
    window.show_view(scene)
    run(scene, 0.3)
    scene.on_draw()
    shaders = scene.post.active
    print("  shaders are working" if shaders
          else "  shaders are NOT available here - the fallback drawing is in use")
    save(scene, "05_shaders_on.png")

    tap(scene, arcade.key.F6)
    assert not scene.post.enabled, "F6 did not switch the shaders off"
    save(scene, "05_shaders_off.png")
    tap(scene, arcade.key.F6)
    assert scene.post.enabled

    # Behind an open panel the room blurs; a boiling kama gets heat shimmer.
    tap(scene, arcade.key.F7)
    run_until(scene, lambda: scene.panel.accepts_input, 2.0, "the first step")
    scene.on_draw()
    assert scene.post.blur > 0.5, "the room is not blurred behind the panel"
    save(scene, "05_panel_blur.png")
    tap(scene, arcade.key.F8)
    run_until(scene, lambda: isinstance(scene.panel.current, HeatStep)
              and scene.panel.accepts_input, 3.0, "the heat step")
    hold(scene, arcade.key.D, 1.0)
    run(scene, 1.0)
    scene.on_draw()
    assert scene.post.heat, "no heat shimmer over the boiling kama"

    # The fallback must never crash.
    scene.post.available = False
    scene.on_draw()
    save(scene, "05_fallback.png")
    scene.post.available = shaders

    on = frame_ms(scene)
    scene.post.enabled = False
    off = frame_ms(scene)
    scene.post.enabled = True
    print(f"  frame time with shaders {on:.1f} ms, without {off:.1f} ms")
    print("PASS phase 05: shader pipeline (or its fallback) draws, F6 switches it, "
          "panel blur and heat shimmer are set, fallback draws without errors")


def drag(scene, start, end, steps=8, save_as=None):
    """Press at start, drag to end a frame at a time, release. With
    `save_as`, a preview is kept halfway."""
    x, y = start
    scene.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    for index in range(1, steps + 1):
        nx = start[0] + (end[0] - start[0]) * index / steps
        ny = start[1] + (end[1] - start[1]) * index / steps
        scene.on_mouse_drag(nx, ny, nx - x, ny - y, arcade.MOUSE_BUTTON_LEFT, 0)
        x, y = nx, ny
        scene.on_update(STEP)
        if save_as and index == steps // 2:
            save(scene, save_as)
    scene.on_mouse_release(x, y, arcade.MOUSE_BUTTON_LEFT, 0)


def kama_pour(scene, panel, level, save_as=None, pause_at=None):
    """Two scoops of rice by mouse, then water up to `level` with SPACE."""
    step = panel.current
    for _ in range(2):
        drag(scene, panel.context.at(*SCOOP_REST), (step.pot.x, step.pot.y + 60))
        run(scene, 0.1)
    assert step.scoops == 2 and step.pot.rice == 1.0, "the scoops did not land in the kama"
    scene.on_key_press(arcade.key.SPACE, 0)
    if pause_at is not None:
        run_until(scene, lambda: step.gauge.level >= pause_at, 6.0, "some water")
        tap(scene, arcade.key.ESCAPE)
        run(scene, 0.2)
        effect = step.water_sound.effect
        assert effect is None or effect.player is None, "water kept pouring while paused"
        tap(scene, arcade.key.ESCAPE)
    if save_as:
        run_until(scene, lambda: step.gauge.level >= level * 0.7, 6.0, "the water")
        save(scene, save_as)
    run_until(scene, lambda: step.gauge.level >= level, 6.0, "the water")
    scene.on_key_release(arcade.key.SPACE, 0)
    run_until(scene, lambda: step.finished, 1.0, "the pour to be judged")
    return step.result


def wait_for_step(scene, panel, kind):
    run_until(scene, lambda: isinstance(panel.current, kind) and panel.accepts_input,
              3.0, f"the {kind.__name__}")
    return panel.current


def band_middle(time):
    for _start, end, low, high, *_line in kama_rules.RHYME:
        if time < end:
            return (low + high) / 2
    return 0.0


def kama_heat_by_keys(scene, panel, save_at=None, save_as=None):
    """Steer the flame into the middle of each band with D and A."""
    step = wait_for_step(scene, panel, HeatStep)
    held = None
    for _ in range(round(30 / STEP)):
        if step.finished:
            break
        target = band_middle(step.rhyme.time)
        want = (arcade.key.D if step.flame < target - 0.02 else
                arcade.key.A if step.flame > target + 0.02 else None)
        if want != held:
            if held is not None:
                scene.on_key_release(held, 0)
            if want is not None:
                scene.on_key_press(want, 0)
            held = want
        scene.on_update(STEP)
        if save_as and save_at is not None and step.rhyme.time >= save_at:
            save(scene, save_as)
            save_at = None
    if held is not None:
        scene.on_key_release(held, 0)
    return step


def kama_heat_by_wheel(scene, panel, check_effects_off=False):
    """Gentle, then far too much flame at the start of the roar (it boils
    over), then back in the band, then off - all with the mouse wheel."""
    step = wait_for_step(scene, panel, HeatStep)

    def wheel(notches):
        scene.on_mouse_scroll(960, 540, 0, notches)

    wheel(3)
    run_until(scene, lambda: step.rhyme.time >= 6.0, 8.0, "the roar")
    wheel(10)
    run_until(scene, lambda: step.rhyme.time >= 8.2, 4.0, "the boil-over")
    wheel(-2)
    if check_effects_off:
        tap(scene, arcade.key.F5)
        run(scene, 0.5)
        scene.on_draw()
        assert len(scene.fx.screen) == 0, "effects were made with F5 off"
        assert step.rhyme.time > 8.6, "the heat step stopped with effects off"
        tap(scene, arcade.key.F5)
    run_until(scene, lambda: step.rhyme.time >= 15.0, 8.0, "the rest of the rhyme")
    wheel(-10)
    run_until(scene, lambda: step.finished, 6.0, "the heat step to end")
    return step


def check_phase_06(window):
    scene = KitchenScene(seeded_state("female"))
    window.show_view(scene)
    rice_before = scene.state.inventory.processed_rice
    seen = []
    for name in (kitchen_events.LID_BAIT, kitchen_events.LID_LIFTED_EARLY,
                 kitchen_events.RICE_COOKED, kitchen_events.BOILED_OVER):
        scene.events.subscribe(name, lambda name=name, **data: seen.append(name))

    # A perfect visit: water on the knuckle, the rhyme followed, the lid left on.
    tap(scene, arcade.key.F7)
    panel = scene.panel
    assert panel is not None and panel.title == "Kama rice", "F7 did not open the kama"
    run_until(scene, lambda: panel.accepts_input, 2.0, "the pour step")
    pour = kama_pour(scene, panel, kama_rules.WATER_TARGET, save_as="06_kama_pour.png")
    assert pour.stars == 3, f"pouring to the mark gave {pour.stars} stars"
    heat = kama_heat_by_keys(scene, panel, save_at=11.0, save_as="06_kama_heat.png")
    assert not heat.rhyme.boiled_over and heat.result.stars == 3, \
        f"following the rhyme gave {heat.result.stars} stars ({heat.rhyme.fraction:.2f} in band)"
    rest = wait_for_step(scene, panel, RestStep)
    run_until(scene, lambda: rest.ending == "reveal", 10.0, "the reveal")
    run(scene, 0.5)
    save(scene, "06_kama_reveal.png")
    run_until(scene, lambda: scene.panel is None, 6.0, "the kama to close")
    assert [r.stars for r in panel.results] == [3, 3, 3]
    assert seen.count(kitchen_events.LID_BAIT) == 2 and kitchen_events.RICE_COOKED in seen
    assert "choro_choro_pappa" in scoring.badges(scene.progress.results)
    assert scene.progress.stage == "rice_hangiri"
    assert scene.state.inventory.processed_rice == rice_before - 1
    print(f"  perfect visit: water {pour.details['level']}%, "
          f"{heat.rhyme.fraction:.0%} of the rhyme in band")

    # A sloppy visit: too much water, a boil-over, and a peek under the lid.
    scene = KitchenScene(seeded_state("male"))
    window.show_view(scene)
    seen.clear()
    for name in (kitchen_events.LID_BAIT, kitchen_events.LID_LIFTED_EARLY,
                 kitchen_events.RICE_COOKED, kitchen_events.BOILED_OVER):
        scene.events.subscribe(name, lambda name=name, **data: seen.append(name))
    tap(scene, arcade.key.F7)
    panel = scene.panel
    run_until(scene, lambda: panel.accepts_input, 2.0, "the pour step")
    pour = kama_pour(scene, panel, 76, pause_at=30)
    assert pour.stars == 1, f"pouring to 76% gave {pour.stars} stars"
    heat = kama_heat_by_wheel(scene, panel, check_effects_off=True)
    assert heat.rhyme.boiled_over and kitchen_events.BOILED_OVER in seen, "it never boiled over"
    assert kama_rules.heat_stars(heat.rhyme.fraction) == 3 and heat.result.stars == 2, \
        "a boil-over did not cost the third star"
    rest = wait_for_step(scene, panel, RestStep)
    run(scene, 3.0)
    tap(scene, arcade.key.E)
    run_until(scene, lambda: rest.finished, 2.0, "the lid to come off")
    assert rest.result.stars == 1
    assert kitchen_events.LID_LIFTED_EARLY in seen and kitchen_events.RICE_COOKED not in seen
    assert seen.count(kitchen_events.LID_BAIT) == 1
    run_until(scene, lambda: scene.panel is None, 6.0, "the kama to close")
    assert "choro_choro_pappa" not in scoring.badges(scene.progress.results)
    print(f"  sloppy visit: {[r.stars for r in panel.results]} "
          f"({heat.rhyme.fraction:.0%} in band, boiled over)")
    print("PASS phase 06: the kama scores a perfect and a sloppy visit, the boil-over caps "
          "the heat, both temptations fire, lifting early gives one star, F5 off keeps the "
          "step running, pause stops the water sound")


def open_hangiri(window, character):
    """A new kitchen with the rice cooked, and the hangiri open."""
    scene = KitchenScene(seeded_state(character))
    window.show_view(scene)
    scene.skip_to_stage("hangiri")
    tap(scene, arcade.key.F7)
    panel = scene.panel
    assert panel is not None and panel.title == "Hangiri", "F7 did not open the hangiri"
    run_until(scene, lambda: panel.accepts_input, 2.0, "the split step")
    return scene, panel


def hangiri_carry(scene, bench, container, steps, save_as=None):
    """Scoop rice out of the kama and drag it to a container in `steps`
    frames: 40 is a gentle carry, 3 a reckless one."""
    target = bench.rice(container, 1.0)[:2]
    drag(scene, (bench.pot.x, bench.pot.y), target, steps, save_as)
    run(scene, 0.05)


def fan(scene, strokes, gap, save_as=None, effects_off_at=None):
    """Alternate A and D `strokes` times, `gap` seconds apart."""
    key = arcade.key.A
    for index in range(strokes):
        if index == effects_off_at:
            tap(scene, arcade.key.F5)
        tap(scene, key)
        key = arcade.key.D if key == arcade.key.A else arcade.key.A
        if index == effects_off_at:
            assert len(scene.fx.screen) == 0, "effects were made with F5 off"
        if save_as and index == 8:
            run(scene, 0.1)
            assert scene.fx.screen.wind != 0, "fanning made no wind"
            save(scene, save_as)
            run(scene, gap - 0.1)
        else:
            run(scene, gap)
    if effects_off_at is not None:
        tap(scene, arcade.key.F5)


def check_phase_07(window):
    # A perfect visit: gentle carries, vinegar in the zone, a steady fan.
    scene, panel = open_hangiri(window, "female")
    seen = []
    scene.events.subscribe(kitchen_events.RICE_READY, lambda **data: seen.append("rice_ready"))
    bench, split = panel.bench, panel.current
    for index in range(3):
        hangiri_carry(scene, bench, "hangiri", 40, "07_split.png" if index == 2 else None)
    for _ in range(2):
        hangiri_carry(scene, bench, "ohitsu", 40)
    run_until(scene, lambda: split.finished, 2.0, "the split to be judged")
    assert split.result.stars == 3, f"a gentle split gave {split.result.stars} stars"
    assert bench.lid_time is not None, "the ohitsu lid never came down"

    season = wait_for_step(scene, panel, SeasonStep)
    scene.on_key_press(arcade.key.SPACE, 0)
    run_until(scene, lambda: season.vinegar.level >= 52, 4.0, "the vinegar")
    scene.on_key_release(arcade.key.SPACE, 0)
    run_until(scene, lambda: season.phase == season.FAN, 2.0, "the fan")
    fan(scene, 22, 0.35, save_as="07_fan.png")
    assert season.fan.in_band, f"22 steady strokes left the rice at {season.fan.temp:.1f} C"
    tap(scene, arcade.key.SPACE)
    run_until(scene, lambda: season.finished, 1.0, "the season step to end")
    assert season.result.stars == 3, f"seasoning gave {season.result.stars} stars"
    run_until(scene, lambda: scene.panel is None, 6.0, "the hangiri to close")
    run(scene, 0.5)
    save(scene, "07_rice_ready.png")
    assert [r.stars for r in panel.results] == [3, 3]
    assert seen == ["rice_ready"] and scene.state.inventory.hangiri_cooled_rice
    assert scene.progress.stage == "dishes" and scene.progress.rice_ready
    assert set(scene.available_stations()) == {"counter", "stove_gyudon", "stove_fried"}
    print(f"  perfect visit: vinegar {season.vinegar.level:.0f}%, "
          f"{season.fan.temp:.1f} C, gloss {season.fan.gloss:.2f}")

    # A sloppy visit: spills, a scoop too many, too much vinegar, frantic fanning.
    scene, panel = open_hangiri(window, "male")
    bench, split = panel.bench, panel.current
    for _ in range(3):
        hangiri_carry(scene, bench, "hangiri", 3)
    assert bench.split.spills == 3 and bench.split.counts["hangiri"] == 0, \
        "fast carries did not spill"
    for _ in range(4):
        hangiri_carry(scene, bench, "hangiri", 40)
    assert bench.split.counts["hangiri"] == 3 and bench.full_note["hangiri"] > 0, \
        "the full hangiri took a fourth scoop"
    for _ in range(2):
        hangiri_carry(scene, bench, "ohitsu", 40)
    run_until(scene, lambda: split.finished, 2.0, "the split to be judged")
    assert split.result.stars == 1

    season = wait_for_step(scene, panel, SeasonStep)
    scene.on_key_press(arcade.key.SPACE, 0)
    run_until(scene, lambda: season.vinegar.level >= 30, 4.0, "some vinegar")
    tap(scene, arcade.key.ESCAPE)
    run(scene, 0.2)
    effect = season.pour_sound.effect
    assert effect is None or effect.player is None, "the vinegar kept pouring while paused"
    tap(scene, arcade.key.ESCAPE)
    run_until(scene, lambda: season.vinegar.level >= 80, 4.0, "too much vinegar")
    scene.on_key_release(arcade.key.SPACE, 0)
    run_until(scene, lambda: season.phase == season.FAN, 2.0, "the fan")
    fan(scene, 30, 0.1, effects_off_at=10)
    tap(scene, arcade.key.SPACE)
    run_until(scene, lambda: season.finished, 1.0, "the season step to end")
    assert season.fan.frantic > 0 and season.fan.temp < 30, "frantic fanning did not overshoot"
    assert season.result.stars == 1, f"a sloppy season gave {season.result.stars} stars"
    run_until(scene, lambda: scene.panel is None, 6.0, "the hangiri to close")
    print(f"  sloppy visit: {[r.stars for r in panel.results]} "
          f"({bench.split.spills} spills, vinegar {season.vinegar.level:.0f}%, "
          f"{season.fan.temp:.1f} C)")
    print("PASS phase 07: the hangiri scores a perfect and a sloppy visit, fast carries spill, "
          "a full container refuses, fanning makes wind, frantic fanning overshoots, F5 off "
          "keeps the step running, pause stops the pour, Rice Ready opens the dishes")


def swipe(scene, start, end, steps=12, wobble=0.0, save_as=None):
    """Drag the knife from start to end, a frame per step. `wobble` swings
    the stroke that many px either side of the straight path."""
    (x0, y0), (x1, y1) = start, end
    length = math.dist(start, end) or 1.0
    side_x, side_y = -(y1 - y0) / length, (x1 - x0) / length
    path = []
    for index in range(steps + 1):
        t = index / steps
        off = wobble * math.sin(t * math.pi * 3)
        path.append((x0 + (x1 - x0) * t + side_x * off, y0 + (y1 - y0) * t + side_y * off))
    x, y = path[0]
    scene.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    for index, (nx, ny) in enumerate(path[1:], 1):
        scene.on_mouse_drag(nx, ny, nx - x, ny - y, arcade.MOUSE_BUTTON_LEFT, 0)
        x, y = nx, ny
        scene.on_update(STEP)
        if save_as and index == steps * 2 // 3:
            save(scene, save_as)
    scene.on_mouse_release(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    run(scene, 0.05)


def cut_block(scene, step, wobble=0.0, short_swipes=0, save_as=None):
    """Cut one fish all the way. First, cleanly, off with its head and tail
    and along its back; then the block: `short_swipes` misses first, then
    every line in turn."""
    run_until(scene, lambda: step.block is not None and step.block.state == "cutting",
              2.0, "a fish to cut")
    block = step.block
    for _ in range(200):
        if block.stage != "whole":
            break
        lines = block.visible_lines()
        if lines:
            line = block.shown(lines[0])
            swipe(scene, line.end, line.start, save_as=save_as)
            save_as = None
        else:
            run(scene, 0.05)
    run_until(scene, lambda: block.state == "cutting", 2.0, "the block")
    for _ in range(short_swipes):
        line = block.shown(block.visible_lines()[0])
        (x0, y0), (x1, y1) = line.start, line.end
        swipe(scene, (x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.35),
              (x0 + (x1 - x0) * 0.65, y0 + (y1 - y0) * 0.65))
    while block.visible_lines():
        line = block.shown(block.visible_lines()[0])
        swipe(scene, line.end, line.start, wobble=wobble, save_as=save_as)
        save_as = None
    run_until(scene, lambda: step.block is not block, 3.0, "the next block")


def open_counter(window, character):
    """A new kitchen at the dishes, with the cutting counter open."""
    scene = KitchenScene(seeded_state(character))
    window.show_view(scene)
    scene.skip_to_stage("dishes")
    tap(scene, arcade.key.F7)
    panel = scene.panel
    assert panel is not None and panel.station_id == "counter", "F7 did not open the counter"
    run_until(scene, lambda: panel.accepts_input, 2.0, "the slice step")
    return scene, panel


def check_phase_08(window):
    # A perfect visit: every line in one clean stroke.
    scene, panel = open_counter(window, "female")
    perfects = []
    scene.events.subscribe(kitchen_events.PERFECT,
                           lambda **data: perfects.append(data) if data.get("kind") == "cut" else None)
    step = panel.current
    assert isinstance(step, SliceStep)
    cut_block(scene, step, save_as="08_slice_trail.png")
    cut_block(scene, step)
    cut_block(scene, step)
    run_until(scene, lambda: step.block is None, 2.0, "the last slices to land")
    save(scene, "08_slices_done.png")
    run_until(scene, lambda: step.finished, 2.0, "the slicing to end")
    result = step.result
    assert result.stars == 3 and result.perfect and result.details["knife_master"], \
        f"clean strokes gave {result.stars} stars, details {result.details}"
    assert result.details["lines"] == [3] * 19 and len(perfects) == 19
    inventory = scene.state.inventory
    assert (inventory.salmon, inventory.red_tuna, inventory.white_tuna,
            inventory.sashimi_slices) == (0, 0, 0, 3), "slicing did not use one of each fish"
    rush_station(scene)
    print(f"  perfect visit: {result.details['lines']}")

    # A sloppy visit: three short swipes and wobbly cuts, on the white tuna too.
    scene, panel = open_counter(window, "male")
    step = panel.current
    cut_block(scene, step, wobble=22, short_swipes=3)
    run_until(scene, lambda: step.block is not None and step.block.state == "cutting",
              2.0, "the red tuna")
    tap(scene, arcade.key.F5)
    cut_block(scene, step, wobble=40)
    assert not step.trail.points, "the knife left a trail with effects off"
    tap(scene, arcade.key.F5)
    cut_block(scene, step, wobble=40)
    run_until(scene, lambda: step.finished, 4.0, "the slicing to end")
    result = step.result
    assert result.details["misses"] == 3 and len(result.details["lines"][-4:]) == 4
    assert not result.details["knife_master"] and result.stars == 1, \
        f"a sloppy visit gave {result.stars} stars, details {result.details}"
    rush_station(scene)
    print(f"  sloppy visit: {result.details['lines']}, {result.details['misses']} misses")
    print("PASS phase 08: each fish is cut from whole to block to slices, clean strokes are all "
          "Perfect with Knife Master, wobbly strokes grade lower, short swipes miss and cost a "
          "star, F5 off keeps judging without a trail, "
          "slicing uses up the fish")


def rush_station(scene):
    """Finish whatever is left of the open station with F8."""
    for _ in range(200):
        if scene.panel is None:
            return
        tap(scene, arcade.key.F8)
        run(scene, 0.05)
    raise AssertionError("the station never closed")


def press_ring(scene, step, off=0.0, save_as=None):
    """Wait for the next ring and press SPACE `off` seconds from its beat;
    with off=None, let it run out."""
    run_until(scene, lambda: step.stage == step.RING, 3.0, "a ring")
    ring = step.ring
    if save_as:
        run_until(scene, lambda: ring.closed(step.clock) >= 0.6, 2.0, "the ring to close in")
        save(scene, save_as)
    if off is None:
        run_until(scene, lambda: step.stage != step.RING, 3.0, "the ring to run out")
        return
    run_until(scene, lambda: step.clock >= ring.beat + off - STEP / 2, 3.0, "the beat")
    tap(scene, arcade.key.SPACE)


def top_with_slices(scene, step):
    """Drag the slices of the fish in hand onto the rice ball."""
    run_until(scene, lambda: step.stage == step.TOP, 3.0, "the topping")
    drag(scene, step.context.at(*SLOTS[step.piece]), step.context.at(*BOARD), steps=20)
    run_until(scene, lambda: step.stage in (step.POP, step.DONE), 3.0,
              "the nigiri to reach the geta")


def check_phase_09(window):
    # A perfect visit: clean cuts, every press on the beat.
    scene, panel = open_counter(window, "female")
    perfects = []
    scene.events.subscribe(kitchen_events.PERFECT,
                           lambda **data: perfects.append(data) if data.get("kind") == "press" else None)
    step = panel.current
    for _ in range(3):
        cut_block(scene, step)
    mould = wait_for_step(scene, panel, MouldStep)
    for piece in range(3):
        press_ring(scene, mould, 0.0, save_as="09_mould_ring.png" if piece == 0 else None)
        press_ring(scene, mould, 0.0)
        top_with_slices(scene, mould)
    assert mould.stage == mould.DONE and mould.on_geta == ["salmon", "red_tuna", "white_tuna"]
    run(scene, 0.2)
    save(scene, "09_nigiri_done.png")
    run_until(scene, lambda: mould.finished, 2.0, "the moulding to end")
    assert mould.result.details["presses"] == [3] * 6 and mould.result.stars == 3
    assert len(perfects) == 6
    run_until(scene, lambda: scene.panel is None, 6.0, "the counter to close")
    results = scene.progress.results
    rice = scoring.rice_quality(results)
    slice_stars, mould_stars = (r.stars for r in results["counter"])
    expected = scoring.round_half_up((rice + slice_stars + mould_stars) / 3)
    assert scene.progress.dish_stars("nigiri") == expected == 3
    inventory = scene.state.inventory
    assert (inventory.sashimi_slices, inventory.dish_nigiri_sushi) == (0, 1)
    run(scene, 3.0)
    save(scene, "09_map_pass.png")
    print(f"  perfect visit: rice {rice}, slice {slice_stars}, mould {mould_stars} -> nigiri {expected}")

    # A sloppy moulding: two rings left to run out, two pressed far off, two a bit off.
    scene, panel = open_counter(window, "male")
    tap(scene, arcade.key.F8)                       # clean slicing, to keep the sum simple
    mould = wait_for_step(scene, panel, MouldStep)
    for first, second in ((None, None), (0.2, -0.25), (0.1, -0.1)):
        press_ring(scene, mould, first)
        press_ring(scene, mould, second)
        top_with_slices(scene, mould)
    run_until(scene, lambda: mould.finished, 3.0, "the moulding to end")
    assert mould.result.details["presses"] == [1, 1, 1, 1, 2, 2], mould.result.details
    assert mould.result.stars == 1
    run_until(scene, lambda: scene.panel is None, 6.0, "the counter to close")
    stars = scene.progress.dish_stars("nigiri")
    assert stars == scoring.round_half_up((3 + 3 + 1) / 3) == 2, stars
    print(f"  sloppy moulding: presses {mould.result.details['presses']} -> nigiri {stars}")
    print("PASS phase 09: rings judge presses by their own time, close faster each piece and run "
          "out into Good, the slices top each ball into nigiri on the geta, the counter "
          "finishes with the nigiri's stars from rice, slice and mould, the platter waits at "
          "the pass")


def open_gyudon(window, character):
    """A new kitchen at the dishes, with the gyudon stove open."""
    scene = KitchenScene(seeded_state(character))
    window.show_view(scene)
    scene.skip_to_stage("dishes")
    place(scene, layout.STAND_SPOTS["stove_gyudon"])
    scene.open_station("stove_gyudon")
    panel = scene.panel
    run_until(scene, lambda: panel.accepts_input, 2.0, "the sear step")
    return scene, panel


def click(scene, x, y):
    scene.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    scene.on_mouse_release(x, y, arcade.MOUSE_BUTTON_LEFT, 0)


def sear_beef(scene, step, flip_at, save_as=None):
    """Drag the three slices into the pan and flip each one when its doneness
    reaches its number in `flip_at` (None: leave it to char), then pour the
    sauce. With `save_as`, a preview is kept while the slices are at
    different stages."""
    pan = step.pan
    plate = step.context.at(*BEEF_PLATE)
    for spot in SPOTS:
        drag(scene, plate, (pan.home[0] + spot[0], pan.home[1] + spot[1]), steps=10)
        run(scene, 0.4)
    assert [piece.spot for piece in pan.slices] == list(SPOTS), "the slices missed their spots"
    pending = [0, 1, 2]
    for _ in range(round(8 / STEP)):
        for index in list(pending):
            piece = pan.slices[index]
            if piece.beef.flipped:
                pending.remove(index)       # charred: it flipped itself
            elif flip_at[index] is not None and piece.beef.doneness >= flip_at[index]:
                click(scene, pan.x + piece.spot[0], pan.y + piece.spot[1])
                pending.remove(index)
        if save_as and pan.slices[0].beef.flipped and not pan.slices[2].beef.flipped:
            save(scene, save_as)
            save_as = None
        if not pending:
            break
        scene.on_update(STEP)
    assert not pending, f"slices {pending} were never flipped"
    run_until(scene, lambda: step.jug is not None and step.jug >= step.JUG_IN_SECONDS, 6.0,
              "the sauce jug")
    click(scene, *step.jug_place()[:2])
    assert step.pouring is not None, "the jug did not take the click"
    run_until(scene, lambda: step.finished, 4.0, "the sear to end")


def crack_egg(scene, step, off, save_as=None):
    """Press SPACE as the needle passes `off` from the middle on its way right."""
    needle = step.needle
    phase = (off + 1) / 4                       # on the way right, offset = 4 * phase - 1
    turns = math.floor((step.clock - needle.start) / needle.period - phase) + 1
    target = needle.start + (turns + phase) * needle.period
    run_until(scene, lambda: step.clock >= target - STEP / 2, 3.0, "the needle")
    tap(scene, arcade.key.SPACE)
    if save_as:
        run(scene, 0.9)                         # in the pan, the white half set
        save(scene, save_as)
    run_until(scene, lambda: step.finished, 5.0, "the egg to set")


def tip_into_bowl(scene, step, tilt, save_as=None):
    """Drag the pan by its handle over the bowl, hold until it is tipped to
    `tilt`, and let go."""
    run_until(scene, lambda: step.stage == step.READY, 3.0, "the bowl of rice")
    pan = step.pan
    start = pan.handle()
    target_x, target_y = step.target
    x, y = start
    scene.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    for index in range(1, 13):
        nx = start[0] + (target_x - pan.home[0]) * index / 12
        ny = start[1] + (target_y - pan.home[1]) * index / 12
        scene.on_mouse_drag(nx, ny, nx - x, ny - y, arcade.MOUSE_BUTTON_LEFT, 0)
        x, y = nx, ny
        scene.on_update(STEP)
    run_until(scene, lambda: step.tilt.amount >= tilt, 3.0, "the pan to tip")
    scene.on_mouse_release(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    if save_as:
        run(scene, 0.95)                        # landed, and the gyudon popped in
        save(scene, save_as)
    run_until(scene, lambda: step.finished, 3.0, "the gyudon")


def check_phase_10(window):
    # A perfect visit: every flip in the gold, the egg dead centre, tipped just right.
    scene, panel = open_gyudon(window, "female")
    inventory = scene.state.inventory
    beef, eggs = inventory.beef, inventory.eggs
    charred = []
    scene.events.subscribe(kitchen_events.BEEF_CHARRED, lambda **data: charred.append(data))
    sear = panel.current
    sear_beef(scene, sear, (0.79, 0.79, 0.79), save_as="10_sear.png")
    assert sear.result.details["flips"] == [3, 3, 3] and sear.result.stars == 3, sear.result.details
    egg = wait_for_step(scene, panel, EggStep)
    crack_egg(scene, egg, 0.0, save_as="10_egg.png")
    assert egg.result.stars == 3 and egg.result.details["sunny_side_up"], egg.result.details
    assert not egg.pan.egg.broken
    slide = wait_for_step(scene, panel, SlideStep)
    tip_into_bowl(scene, slide, 0.65, save_as="10_gyudon_done.png")
    assert slide.result.stars == 3 and not slide.result.details["splashed"], slide.result.details
    assert not charred
    run_until(scene, lambda: scene.panel is None, 6.0, "the stove to close")
    assert scene.progress.dish_stars("gyudon") == 3
    assert "sunny_side_up" in scoring.badges(scene.progress.results)
    assert (inventory.beef, inventory.eggs, inventory.dish_gyudon) == (beef - 1, eggs - 1, 1)
    run(scene, 3.0)
    save(scene, "10_map_pass.png")
    print("  perfect visit: sear, egg and slide 3 stars, Sunny Side Up, gyudon 3 stars")

    # A sloppy visit: one flip late, one early and one left to char; the egg far
    # off the middle; the pan tipped too far.
    scene, panel = open_gyudon(window, "male")
    charred = []
    scene.events.subscribe(kitchen_events.BEEF_CHARRED, lambda **data: charred.append(data))
    sear = panel.current
    sear_beef(scene, sear, (0.92, 0.40, None))
    details = sear.result.details
    assert details["flips"] == [2, 1, 1] and details["charred"] == 1, details
    assert sear.result.stars == 1 and len(charred) == 1
    egg = wait_for_step(scene, panel, EggStep)
    crack_egg(scene, egg, 0.5)
    assert egg.result.stars == 1 and egg.pan.egg.broken, egg.result.details
    slide = wait_for_step(scene, panel, SlideStep)
    tip_into_bowl(scene, slide, 0.95)
    assert slide.result.stars == 1 and slide.result.details["splashed"], slide.result.details
    run_until(scene, lambda: scene.panel is None, 6.0, "the stove to close")
    stars = scene.progress.dish_stars("gyudon")
    assert stars == scoring.round_half_up((3 + 1 + 1 + 1) / 4) == 2, stars
    print(f"  sloppy visit: flips {details['flips']} with one charred, a broken yolk, "
          f"a splash -> gyudon {stars}")
    print("PASS phase 10: slices brown at their own pace and char if left, the sauce bursts "
          "into steam, the needle judges the crack, the tilt judges the slide, the gyudon "
          "waits steaming at the pass")


def open_fried_rice(window, character):
    """A new kitchen at the dishes, with the fried-rice stove open."""
    scene = KitchenScene(seeded_state(character))
    window.show_view(scene)
    scene.skip_to_stage("dishes")
    place(scene, layout.STAND_SPOTS["stove_fried"])
    scene.open_station("stove_fried")
    panel = scene.panel
    run_until(scene, lambda: panel.accepts_input, 2.0, "the add step")
    return scene, panel


def add_ingredients(scene, step, items, save_as=None):
    """Drag each ingredient in turn from the tray into the pan. With
    `save_as`, a preview is kept before the last one."""
    for index, item in enumerate(items):
        if save_as and index == len(items) - 1:
            save(scene, save_as)
        drag(scene, step._slot(item), step.wok.home, steps=8)
        run_until(scene, lambda: step.pour is None, 4.0, f"the {item} to finish pouring")
    run_until(scene, lambda: step.finished, 3.0, "the adding to end")


def tip_onto_plate(scene, step, tilt, save_as=None):
    """Drag the pan over the plate, hold until it is tipped to `tilt`, and
    let go."""
    run_until(scene, lambda: step.stage == step.READY, 3.0, "the plate")
    wok = step.wok
    start = (wok.x, wok.y)
    target_x, target_y = step.target
    x, y = start
    scene.on_mouse_press(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    for index in range(1, 13):
        nx = start[0] + (target_x - start[0]) * index / 12
        ny = start[1] + (target_y - start[1]) * index / 12
        scene.on_mouse_drag(nx, ny, nx - x, ny - y, arcade.MOUSE_BUTTON_LEFT, 0)
        x, y = nx, ny
        scene.on_update(STEP)
    run_until(scene, lambda: step.tilt.amount >= tilt, 3.0, "the pan to tip")
    scene.on_mouse_release(x, y, arcade.MOUSE_BUTTON_LEFT, 0)
    if save_as:
        run(scene, 0.95)                        # landed, and the dish popped in
        save(scene, save_as)
    run_until(scene, lambda: step.finished, 3.0, "the fried rice")


def toss_on_beats(scene, step, offsets, save_as=None):
    """Press SPACE `offsets[i]` seconds off each toss beat (None: let it go
    by), then check every drum played on its beat. With `save_as`, a preview
    is kept just after the first Perfect."""
    clock = step.clock
    for index, off in enumerate(offsets):
        if off is None:
            continue
        target = clock.toss_time(index) + off
        run_until(scene, lambda: clock.time >= target - STEP / 2, 5.0, f"toss beat {index}")
        tap(scene, arcade.key.SPACE)
        if save_as and clock.results[index] == 3:
            run(scene, 0.08)                    # the flare in the air
            save(scene, save_as)
            save_as = None
    run_until(scene, lambda: step.finished, 3.0, "the last beat")
    lags = [played - beat for beat, played in step.drum_log]
    assert len(lags) == 16 and all(-1e-9 <= lag <= STEP + 1e-9 for lag in lags), step.drum_log
    print(f"  drums: 16 played, the latest {max(lags) * 1000:.1f} ms after its beat")


def check_phase_11(window):
    # A good visit: one wrong ingredient, then every toss on the beat.
    scene, panel = open_fried_rice(window, "female")
    inventory = scene.state.inventory
    eggs = inventory.eggs
    add = panel.current
    add_ingredients(scene, add, ["rice", "oil", "egg", "rice", "carrot", "onion", "corn"],
                    save_as="11_add.png")
    assert add.result.details["mistakes"] == 1 and add.result.stars == 2, add.result.details
    toss = wait_for_step(scene, panel, TossStep)
    assert not scene.fx.hitstop.enabled, "hit-stop is still on during the toss"
    toss_on_beats(scene, toss, [0.0] * 12, save_as="11_toss_flare.png")
    run_until(scene, lambda: toss.finished, 3.0, "the toss to end")
    details = toss.result.details
    assert details["hits"] == [3] * 12 and details["full_combo"], details
    assert toss.result.stars == 3 and scene.fx.hitstop.enabled
    plate = wait_for_step(scene, panel, PlateStep)
    tip_onto_plate(scene, plate, 0.65, save_as="11_fried_done.png")
    assert plate.result.stars == 3 and not plate.result.details["splashed"], plate.result.details
    run_until(scene, lambda: scene.panel is None, 6.0, "the stove to close")
    stars = scene.progress.dish_stars("fried_rice")
    assert stars == scoring.round_half_up((3 + 2 + 3 + 3) / 4) == 3, stars
    assert "golden_touch" in scoring.badges(scene.progress.results)
    assert (inventory.eggs, inventory.carrot, inventory.onion, inventory.corn,
            inventory.dish_fried_rice) == (eggs - 1, 0, 0, 0, 1)
    for name in ("counter", "stove_gyudon"):        # the other two dishes, rushed
        play_station(scene, name)
    run(scene, 3.0)
    assert scene.progress.stage == "serve", scene.progress.stage
    save(scene, "11_map_pass.png")
    print("  good visit: one wrong ingredient (2 stars), a full combo (3 stars, Golden "
          "Touch), fried rice 3 stars, all three dishes done: serving")

    # A mixed toss: Perfects, Greats, Goods, then two beats missed.
    scene, panel = open_fried_rice(window, "male")
    tap(scene, arcade.key.F8)                       # a clean add, to keep the sum simple
    toss = wait_for_step(scene, panel, TossStep)
    toss_on_beats(scene, toss, [0.0] * 4 + [0.09] * 4 + [-0.16] * 2 + [None, 0.3])
    run_until(scene, lambda: toss.finished, 4.0, "the toss to end")
    details = toss.result.details
    assert details["hits"] == [3] * 4 + [2] * 4 + [1] * 2 + [0, 0], details
    assert toss.result.stars == 2 and not details["full_combo"], details
    print(f"  mixed toss: hits {details['hits']} -> 2 stars, combo best {details['max_combo']}")
    print("PASS phase 11: ingredients go in by the card with wrong ones bounced back, the "
          "drums play on the beat clock, presses are judged against it, Perfects flare, "
          "the rice turns golden and is plated, and the evening moves on to serving")


def talk_at_table(scene):
    """Walk to the table, hold E for a hint, read it, and close it."""
    place(scene, layout.SERVE_STAND)
    scene.on_key_press(arcade.key.E, 0)
    run_until(scene, lambda: scene.dialogue is not None, 2.0, "a hint from the table")
    scene.on_key_release(arcade.key.E, 0)
    dialogue = scene.dialogue
    run(scene, 1.0)
    return dialogue


def close_dialogue(scene):
    for _ in range(3):
        if scene.dialogue is None:
            return
        tap(scene, arcade.key.E)        # the rest of the line first, then it closes
    raise AssertionError("the hint did not close")


def check_phase_12(window):
    for character in ("female", "male"):
        scene = KitchenScene(seeded_state(character))
        window.show_view(scene)
        family = scene.family
        run(scene, 1.7)                                 # arriving: a heart from each
        assert all(p.emote is not None and p.emote.kind == "heart" for p in family.parents)
        if character == "female":
            save(scene, "12_parents.png")
        run(scene, 1.6)
        assert all(p.emote is None for p in family.parents), "the hearts did not fade"

        # Reactions with no panel open: over their heads.
        scene.events.emit(kitchen_events.BEEF_CHARRED, station="stove_gyudon")
        assert family.dad.emote.kind == "sweat" and family.dad.bubble is not None
        scene.events.emit(kitchen_events.DISH_COMPLETED, dish="gyudon", stars=3)
        assert all(p.action == "happy" for p in family.parents)
        run(scene, 4.5)
        assert family.dad.bubble is None and all(p.action == "idle" for p in family.parents)

        mum_x, mum_y = family.mum.feet
        assert not scene.can_stand(mum_x, mum_y + 2), "the player can walk through Mum"

        # A hint at the table: the kama's for Shotei, the dishes' for Iketei.
        if character == "male":
            scene.skip_to_stage("dishes")
        dialogue = talk_at_table(scene)
        expected = "Rice first!" if character == "female" else "Nigiri at the counter"
        assert dialogue.speaker == "Mum" and dialogue.text.startswith(expected), dialogue.text
        if character == "female":
            save(scene, "12_hint_dialogue.png")
        close_dialogue(scene)
        if character == "male":
            # Cooking has started (the rice is done): the door stays shut, and a
            # hungry parent calls the player back instead.
            place(scene, layout.ENTRANCE_OUTSIDE)
            hold_e(scene, lambda: any(p.bubble is not None for p in family.parents),
                   "a parent calling the player back")
            assert not scene._leaving and window.current_view is scene, "the player got out"
            run(scene, 1.2)
            save(scene, "12_called_back.png")
        print(f"  {character}: greeting, cough, cheering, blocking and the hint "
              f"\"{dialogue.text[:30]}...\" all work")

    # The kama's temptations now come from the table, in a bubble at the
    # panel's corner.
    scene = KitchenScene(seeded_state("female"))
    window.show_view(scene)
    place(scene, layout.STAND_SPOTS["kama"])
    scene.open_station("kama")
    panel = scene.panel
    run_until(scene, lambda: panel.accepts_input, 2.0, "the kama panel")
    for _ in range(12):                                 # rush the pour and the heat
        if isinstance(panel.current, RestStep) and panel.accepts_input:
            break
        tap(scene, arcade.key.F8)
        run(scene, 0.1)
    assert isinstance(panel.current, RestStep), "never reached the rest"
    speakers = []
    for _ in range(round(9.0 / STEP)):
        bubble = scene.family.table_bubble
        if bubble is not None and (not speakers or speakers[-1] != bubble.speaker):
            speakers.append(bubble.speaker)
            if len(speakers) == 1:
                run(scene, 0.8)
                save(scene, "12_table_bubble.png")
        if panel.current.finished:
            break
        scene.on_update(STEP)
    assert speakers == ["Mum", "Dad"], speakers
    print("PASS phase 12: the parents sit and breathe, react to the kitchen's events, "
          "tempt the player during the rest from the table, cough at charred beef, "
          "call the player back from the door once cooking has started, "
          "block the way and give the stage's hint, for both fishers")


def hold_e(scene, condition, what):
    """Hold E until `condition` holds, then let go."""
    scene.on_key_press(arcade.key.E, 0)
    run_until(scene, condition, 2.0, what)
    scene.on_key_release(arcade.key.E, 0)


def check_phase_15(window):
    # A mixed evening: rice 3; nigiri 2, gyudon 2 and fried rice 2, so 6/9.
    scene = KitchenScene(seeded_state("female"))
    window.show_view(scene)
    for station, stars in (("kama", (3, 3, 3)), ("hangiri", (3, 3)), ("counter", (3, 1)),
                           ("stove_gyudon", (1, 1, 1)), ("stove_fried", (1, 1))):
        steps = kitchen_progress.STATION_STEPS[station]
        scene.finish_station(station, [scoring.StepResult(station, step, value)
                                       for step, value in zip(steps, stars)], quiet=True)
    assert scene.progress.stage == "serve"
    assert scene.progress.objective() == "Pick up the feast at the pass"
    run(scene, 0.5)

    place(scene, layout.PASS_STAND)
    hold_e(scene, lambda: scene.carrying is not None, "the tray")
    assert scene.progress.objective() == "Serve the feast at the table"
    run(scene, 0.6)
    save(scene, "15_tray.png")

    place(scene, layout.SERVE_STAND)
    hold_e(scene, lambda: scene.feast is not None, "the feast to start")
    feast = scene.feast
    run_until(scene, lambda: feast.title is not None, 5.0, "Itadakimasu!")
    run(scene, 0.4)
    save(scene, "15_itadakimasu.png")
    run_until(scene, lambda: len(feast.stars.get("gyudon", [])) == 2, 30.0, "the gyudon's stars")
    run(scene, 0.7)
    save(scene, "15_tasting.png")
    run_until(scene, lambda: scene.scorecard is not None, 30.0, "the scorecard")
    card = scene.scorecard
    run(scene, 4.5)
    save(scene, "15_scorecard.png")
    assert feast.meter.shown == card.happiness == 6, (feast.meter.shown, card.happiness)
    assert card.rank_name == "Hearty Dinner" and card.earned == {"choro_choro_pappa"}
    tap(scene, arcade.key.ENTER)                    # Finish
    assert type(window.current_view).__name__ == "TitleScene", window.current_view
    print("  mixed evening: tray carried, served, every dish tasted, Happiness 6/9, "
          "Hearty Dinner, one badge; Finish goes to the title")

    # The presenter's run: everything at three stars, every beat skipped.
    scene = KitchenScene(seeded_state("male"))
    window.show_view(scene)
    scene.skip_to_stage("feast")
    assert scene.carrying is not None
    hold_e(scene, lambda: scene.feast is not None, "the feast to start")
    for _ in range(40):
        if scene.scorecard is not None:
            break
        tap(scene, arcade.key.F8)
        run(scene, 0.05)
    card = scene.scorecard
    assert card is not None, "F8 did not reach the scorecard"
    tap(scene, arcade.key.F8)
    run(scene, 0.2)
    assert card.rank_key == "legendary" and card.earned == set(scoring.BADGES), card.earned
    tap(scene, arcade.key.ENTER)                    # Finish
    assert type(window.current_view).__name__ == "TitleScene", window.current_view
    print("  presenter run: Legendary Feast with all four badges, then Finish to the title")
    print("PASS phase 15: the tray is picked up and served, the feast plays by itself with "
          "every dish's stars and reaction, the meter adds up, the rank and badges match, "
          "and Finish ends the game at the title")


CHECKS = {"01": check_phase_01, "02": check_phase_02, "03": check_phase_03,
          "04": check_phase_04, "05": check_phase_05, "06": check_phase_06,
          "07": check_phase_07, "08": check_phase_08, "09": check_phase_09,
          "10": check_phase_10, "11": check_phase_11, "12": check_phase_12,
          "15": check_phase_15}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Graphical checks for the kitchen.")
    parser.add_argument("--phase", choices=sorted(CHECKS), help="run one phase's checks")
    args = parser.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    window = GameWindow()
    try:
        for phase, check in sorted(CHECKS.items()):
            if args.phase in (None, phase):
                check(window)
    finally:
        window.close()


if __name__ == "__main__":
    main()
