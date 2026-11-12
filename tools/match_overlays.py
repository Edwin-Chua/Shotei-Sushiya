"""
Dev aid: match tree overlay art to the tree colliders it belongs to, and wire
it up in assets/data/farm_obstacles.json.

    python tools/match_overlays.py            report only, changes nothing
    python tools/match_overlays.py --write     attach the matches and save

Run this after exporting another tree overlay. For each PNG it:

  1. checks the art is a true copy of the map - same canvas, pixels matching
     what farm_island.png already shows (see tools/check_overlay.py for why
     that matters). Anything that fails is reported and skipped.
  2. finds which tree collider the art is painted over, by measuring the art's
     own alpha against each collider's rectangle. The art decides, not the
     file name or the order of exports.
  3. attaches it, if --write is given.

The barn and the rice mill are skipped: their overlays are wired to footprints
in code (game/locations/farm/colliders.py), so this must not hand a building's art to a
tree collider that happens to sit on that building. The skip list is taken from
the constants those two are declared in, so it cannot drift out of step.
Everything else in the overlay folder is fair game.

TEMPORARY, like run_farm.py and farm_grid.py: absent from
docs/project_structure.md.
"""
import os
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.shared.world.collision import FULL_MAP, TREE, ColliderLayer
from game.app.constants import BARN_OVERLAY, FARM_BACKGROUND, FARM_OBSTACLES_JSON, RICE_MILL_OVERLAY
from game.shared.world.overlays import OverlayLibrary

# Whether art is a true copy of the map is decided by
# OverlayLibrary.verify(), shared with tools/check_overlay.py.
# How much of a collider's rectangle the art must cover to be called its owner.
LEAST_COVERAGE = 0.30
# Art that a scene wires up in code, which this tool must not touch. Derived
# from the constants rather than spelled out, so renaming a file in one place
# cannot leave this list quietly wrong.
CODE_WIRED = {os.path.basename(BARN_OVERLAY).lower(),
              os.path.basename(RICE_MILL_OVERLAY).lower()}


def main(argv):
    write = "--write" in argv
    layer = ColliderLayer.load(FARM_OBSTACLES_JSON)
    art = OverlayLibrary()
    trees = layer.of_kind(TREE)

    files = art.available()
    print(f"{len(files)} overlay file(s), {len(trees)} tree collider(s)\n")

    claims = {}       # obj_id -> (relative path, coverage)
    for relative in files:
        checked = art.verify(relative, FARM_BACKGROUND)
        ok, mean_diff = checked["ok"], checked["mean_diff"]
        matching = checked["matching"]
        print(f"{relative}")
        if mean_diff is None:
            print(f"  UNUSABLE: {checked['reason']}\n")
            continue
        print(f"  mean diff {mean_diff:.2f}   matching {matching:.1%}")
        if not ok:
            print(f"  UNUSABLE: {checked['reason']}\n")
            continue
        if os.path.basename(relative).lower() in CODE_WIRED:
            print("  skipped: wired to a footprint in code\n")
            continue

        # Whose art is this? Highest coverage of a collider's own rectangle.
        scored = []
        for collider in trees:
            probe = replace(collider, overlay=relative, overlay_mode=FULL_MAP)
            scored.append((art.coverage(probe, relative), collider))
        scored.sort(key=lambda pair: -pair[0])
        coverage, owner = scored[0]
        runner_up = scored[1][0] if len(scored) > 1 else 0.0
        if coverage < LEAST_COVERAGE:
            print(f"  NO OWNER: best is {owner.obj_id} at {coverage:.1%} - "
                  "no collider is under this art. Draw one with F4.\n")
            continue
        print(f"  owner {owner.obj_id} ({owner.label}) coverage {coverage:.1%}"
              f"   runner-up {runner_up:.1%}")

        # The collider's bottom edge is the depth sorting line, so it has to sit
        # where the tree actually meets the ground. If the art's own lowest
        # opaque row disagrees, the canopy will flip early or late - the player
        # drawn behind a tree he is still standing in front of.
        # opaque_bounds() already reports canvas pixels, which is the space
        # colliders are stored in. Doing the native-to-canvas scaling here by
        # hand is what produced a phantom ~100px drift on every tree once
        # before, by scaling against the background's own size instead of the
        # canvas.
        art_ground = art.opaque_bounds(relative)[3]
        drift = art_ground - owner.bottom
        note = "" if abs(drift) <= 12 else "   <-- worth fixing in F4"
        print(f"  art ground y {art_ground}   collider bottom {owner.bottom}"
              f"   drift {drift:+d}px{note}")
        if owner.obj_id in claims:
            other = claims[owner.obj_id]
            print(f"  CONFLICT: {other[0]} already claims {owner.obj_id} "
                  f"at {other[1]:.1%} - leaving both alone\n")
            claims[owner.obj_id] = (None, 0.0)
            continue
        claims[owner.obj_id] = (relative, coverage)
        if owner.overlay == relative:
            print("  already attached\n")
        else:
            print(f"  {'attaching' if write else 'would attach'}"
                  f"{'' if write else ' (use --write)'}\n")

    changed = 0
    for obj_id, (relative, _coverage) in claims.items():
        if relative is None:
            continue
        target = layer.by_id(obj_id)
        if target is None or target.overlay == relative:
            continue
        if write:
            layer.replace(target, replace(target, overlay=relative,
                                          overlay_mode=FULL_MAP))
        changed += 1

    if write and changed:
        print(f"wrote {layer.save()}  ({changed} change(s))")
    elif changed:
        print(f"{changed} change(s) pending - re-run with --write")
    else:
        print("nothing to change")

    wired = [c for c in ColliderLayer.load(FARM_OBSTACLES_JSON)
             if c.has_overlay]
    print(f"\n{len(wired)} object(s) now carry art:")
    for c in sorted(wired, key=lambda c: c.obj_id):
        print(f"  {c.obj_id:<10} {c.label:<24} {c.overlay}")


if __name__ == "__main__":
    main(sys.argv[1:])
