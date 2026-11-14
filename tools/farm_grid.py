"""
Dev aid: write the farm island out with a labelled coordinate grid over it, so
collision rectangles can be read off the art instead of estimated.

    python tools/farm_grid.py                       whole map, 100px grid
    python tools/farm_grid.py 320 120 720 360       just that region, zoomed
    python tools/farm_grid.py 320 120 720 360 20 4  ...with a 20px grid at x4

Arguments are left top right bottom [step] [zoom], in canvas pixels
(1920x1080) with y measured DOWNWARDS - the convention every collision source
in this project uses (game/shared/world/collision.py, FarmBackdrop.OBSTACLES, and the
scenes' Footprints). Step and zoom default to something sensible for the size
of region asked for.

Writes generated_assets/_grid.png. Open it, read the corners of whatever needs
blocking, and either draw it in game with the F4 collider editor or paste it
into code. Check the result in game with F1 (painted mask) or F3 (rectangles).

TEMPORARY, like run_farm.py: a tuning convenience, deliberately absent from
docs/project_structure.md. Delete it once Scene 3's collision is settled.
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.locations.farm.backdrop import FarmBackdrop
from game.app.constants import GENERATED_DIR, SCREEN_HEIGHT, SCREEN_WIDTH


def parse_args(argv):
    """left, top, right, bottom, step, zoom - with defaults scaled to the
    region, so a small crop automatically gets a finer grid and a bigger
    magnification than the whole map does."""
    if len(argv) >= 4:
        left, top, right, bottom = (int(v) for v in argv[:4])
    else:
        left, top, right, bottom = 0, 0, SCREEN_WIDTH, SCREEN_HEIGHT
    left = max(0, min(left, SCREEN_WIDTH))
    right = max(left + 1, min(right, SCREEN_WIDTH))
    top = max(0, min(top, SCREEN_HEIGHT))
    bottom = max(top + 1, min(bottom, SCREEN_HEIGHT))

    span = max(right - left, bottom - top)
    step = int(argv[4]) if len(argv) >= 5 else (100 if span > 900 else
                                               50 if span > 400 else 20)
    zoom = int(argv[5]) if len(argv) >= 6 else max(1, min(4, 1400 // span))
    return left, top, right, bottom, step, max(1, zoom)


def main(argv):
    left, top, right, bottom, step, zoom = parse_args(argv)

    view = FarmBackdrop._cover_crop(FarmBackdrop.PATH).convert("RGB")
    crop = view.crop((left, top, right, bottom))
    if zoom > 1:
        crop = crop.resize((crop.width * zoom, crop.height * zoom),
                           Image.NEAREST)
    draw = ImageDraw.Draw(crop, "RGBA")

    # Heavier, brighter lines every fifth step, so the eye has something to
    # count from without labelling every single line.
    heavy_every = step * 5
    for x in range(left - left % step, right + 1, step):
        px = (x - left) * zoom
        heavy = x % heavy_every == 0
        draw.line([(px, 0), (px, crop.height)],
                  fill=(255, 0, 255, 255) if heavy else (255, 255, 255, 110),
                  width=2 if heavy else 1)
    for y in range(top - top % step, bottom + 1, step):
        py = (y - top) * zoom
        heavy = y % heavy_every == 0
        draw.line([(0, py), (crop.width, py)],
                  fill=(255, 0, 255, 255) if heavy else (255, 255, 255, 110),
                  width=2 if heavy else 1)

    # Label the heavy intersections only - labelling every cell of a fine grid
    # buries the artwork underneath the text.
    for x in range(left - left % heavy_every, right + 1, heavy_every):
        for y in range(top - top % heavy_every, bottom + 1, heavy_every):
            px, py = (x - left) * zoom, (y - top) * zoom
            label = f"{x},{y}"
            draw.rectangle([px + 2, py + 2, px + 6 + len(label) * 6, py + 17],
                           fill=(0, 0, 0, 200))
            draw.text((px + 4, py + 4), label, fill=(255, 255, 0, 255))

    path = os.path.join(GENERATED_DIR, "_grid.png")
    crop.save(path)
    print(f"wrote {path}")
    print(f"  region  {left},{top} to {right},{bottom}  (y down)")
    print(f"  grid    {step}px, heavy every {heavy_every}px, zoom x{zoom}")
    print(f"  image   {crop.width}x{crop.height}")


if __name__ == "__main__":
    main(sys.argv[1:])
