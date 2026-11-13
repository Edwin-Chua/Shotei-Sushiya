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
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arcade

from dev.run_kitchen import seeded_state
from game.app.constants import GENERATED_DIR
from game.app.window import GameWindow
from game.locations.kitchen import geometry, layout
from game.locations.kitchen.scene import KitchenScene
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


CHECKS = {"01": check_phase_01}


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
