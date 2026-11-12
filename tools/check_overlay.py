"""
Dev aid: does an overlay PNG actually line up with the island artwork?

    python tools/check_overlay.py                     check every overlay found
    python tools/check_overlay.py trees_overlay.png   check just one

An overlay is a SECOND COPY of pixels already painted into the map, laid back
on top so the player can be drawn between the two. That only works if it
matches the map exactly. If the art is a different size, shifted, or from a
different version of the island, walking behind the object shows a doubled,
misaligned silhouette instead of the object hiding the player.

The numbers to look for:

    mean difference          0.00   identical - good
    within tolerance         100%   every opaque pixel matches the map

Anything much off that means the file was exported from a different version of
the artwork, or resized on the way out. The fix is to re-export it from the
same source as assets/backgrounds/farm_island.png, same canvas size, with no
scaling - hide every layer except the object and save.

The measurement itself is OverlayLibrary.verify() in game/shared/world/overlays.py, shared
with tools/match_overlays.py so the two cannot disagree about what "usable"
means.

TEMPORARY, like run_farm.py and farm_grid.py: a tuning convenience, absent
from docs/project_structure.md.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.app.constants import FARM_BACKGROUND
from game.shared.world.overlays import OverlayLibrary


def report(library, name):
    result = library.verify(name, FARM_BACKGROUND)
    print(f"\n{name}")
    if result["size"]:
        print(f"  size {result['size']}")
    if result["mean_diff"] is None:
        print(f"  UNUSABLE: {result['reason']}")
        return None if result["reason"] == "not found" else False
    print(f"  opaque            {result['opaque']:.2%} of the image")
    print(f"  mean difference   {result['mean_diff']:.2f}   "
          "(0.00 is a perfect copy)")
    print(f"  within tolerance  {result['matching']:.1%}   (want ~100%)")
    if result["ok"]:
        print("  OK - lines up with the map, usable as an overlay")
    else:
        print(f"  NOT USABLE - {result['reason']}")
    return result["ok"]


def main(argv):
    library = OverlayLibrary()
    names = argv or library.available()
    if not names:
        print("no overlay files found under assets/items")
        return
    results = {name: report(library, name) for name in names}
    good = [n for n, ok in results.items() if ok]
    bad = [n for n, ok in results.items() if ok is not None and not ok]
    print(f"\nusable: {len(good)}   unusable: {len(bad)}")
    if bad:
        print("  needs re-export: " + ", ".join(bad))


if __name__ == "__main__":
    main(sys.argv[1:])
