"""Repaint Momoshima on the archipelago map from the fishing island's painting.

The map (assets/backgrounds/archipelago_map.png) shows each island as a small
copy of its own painting, cut round its shoreline, edged in a thin white rim
and a band of pale shallows, on the map's dark sea. When the fishing island
is repainted (assets/backgrounds/island.jpeg), its copy on the map is stale:
this cuts a new one from the painting and puts it where the old one was, the
same size, so everything placed against the map - its labels and pin
(documents.MAP_ISLANDS), the sailing route's dock (sailing.DOCKS) - still
lines up.

Run from the project root after replacing the painting:

    python tools/map_fishing_island.py

It overwrites the map in place (git has the old one). Running it twice is
harmless: the second run cuts out the first run's island and puts the same
one back.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from PIL import Image, ImageFilter

from game.app.constants import ARCHIPELAGO_MAP, FISHING_BACKGROUND
from game.locations.fishing.backdrop import IslandBackdrop
from game.shared.art import flood_from, grow_by

# Where the fishing island's copy sits on the map, in map pixels: a box that
# holds all of it, its rim and its shallows, and nothing of the other two.
REGION = (0, 0, 470, 330)          # left, top, right, bottom
# Its painting alone, without the rim and shallows round it: where the first
# copy was drawn, and the box every new one is fitted to - so a second run
# draws the same island the first did, rather than one sized off the last.
PAINTING_BOX = (40, 53, 386, 256)
ART = 2                            # the sea and the islands' outlines are drawn
                                   # in two-pixel blocks; the islands themselves
                                   # a map pixel to a pixel
SHARPEN = (1, 130, 3)              # unsharp mask after the shrink: radius,
                                   # percent, threshold - as crisp as the farm
                                   # and the restaurant once the journal draws
                                   # the map at two thirds in the window
RIM = (236, 246, 240)              # the thin white edge round each island
SHALLOWS = (110, 196, 200)         # the pale band outside it
RIM_WIDTH, SHALLOWS_WIDTH = 2, 5   # in the map's own (half-size) pixels, as on
                                   # the farm's and the restaurant's islands
DARK_SEA = 20                      # colour distance that still counts as the sea


def _sea_colours(region):
    """The dark sea's colours round the old island, and how common each is.
    Its pale wave dashes are left out: they are the same colour as an
    island's shallows."""
    edge = np.concatenate([region[0], region[-1], region[:, 0], region[:, -1]])
    colours, counts = np.unique(edge, axis=0, return_counts=True)
    keep = (counts >= 8) & (colours.max(axis=1) < 180)
    return colours[keep], counts[keep] / counts[keep].sum()


def _old_island(region, sea):
    """The copy on the map now: everything round the middle of the corner
    that is not the dark sea - island, rim and shallows together."""
    distance = np.min([np.abs(region - colour).max(axis=2) for colour in sea], axis=0)
    not_sea = distance > DARK_SEA
    seed = np.zeros(not_sea.shape, dtype=bool)
    seed[not_sea.shape[0] // 2, not_sea.shape[1] // 2] = True
    footprint = flood_from(not_sea, seed)
    if not footprint.any():
        raise SystemExit("no island in the map's fishing corner - REGION is wrong")
    return footprint


def _new_island():
    """The painting as the game shows it, and the island in it: the beach,
    the pier, the jetty and the boat moored there, but not the rocks out to
    sea on their own."""
    view = IslandBackdrop._cover_crop(FISHING_BACKGROUND)
    land = ~IslandBackdrop._water_mask(view)
    # Halved twice for the search, which is all a mask this size needs.
    small = land[::4, ::4]
    rows, cols = np.nonzero(small)
    middle = np.argmin((rows - small.shape[0] / 2) ** 2 + (cols - small.shape[1] / 2) ** 2)
    seed = np.zeros(small.shape, dtype=bool)
    seed[rows[middle], cols[middle]] = True
    island = flood_from(grow_by(small, 2), seed) & small     # bridges 2-cell gaps
    island = np.kron(island, np.ones((4, 4), dtype=bool))[:land.shape[0], :land.shape[1]]
    island &= land
    rows, cols = np.nonzero(island)
    box = (cols.min(), rows.min(), cols.max() + 1, rows.max() + 1)
    return view, island, box


def main():
    picture = Image.open(ARCHIPELAGO_MAP).convert("RGBA")
    pixels = np.asarray(picture).copy()
    left, top, right, bottom = REGION
    region = pixels[top:bottom, left:right, :3].astype(np.int16)
    sea, weights = _sea_colours(region)
    footprint = _old_island(region, sea)
    ol, ot, orr, ob = (edge - offset for edge, offset in zip(PAINTING_BOX, (left, top, left, top)))

    # Sea over the old copy, in the map's two-pixel blocks, shaded like the
    # water round it.
    rng = np.random.default_rng(7)
    blocks = rng.choice(len(sea), size=(region.shape[0] // ART + 1, region.shape[1] // ART + 1),
                        p=weights)
    shade = sea[np.kron(blocks, np.ones((ART, ART), dtype=int))[:region.shape[0], :region.shape[1]]]
    footprint = grow_by(footprint, 1)
    region[footprint] = shade[footprint]

    # The new copy, as wide as the old one's painting and centred where it
    # was, with room round it for its rim and shallows.
    view, island, (nl, nt, nr, nb) = _new_island()
    width = (orr - ol) // ART
    height = max(1, round((nb - nt) * width / (nr - nl)))
    # Its outline - where the island stops, its rim and its shallows - in the
    # map's two-pixel blocks, like the other islands' outlines.
    cut = Image.fromarray(island[nt:nb, nl:nr].astype(np.uint8) * 255)
    cut = cut.resize((width, height), Image.BOX)
    room = RIM_WIDTH + SHALLOWS_WIDTH + 2
    land = grow_by(np.pad(np.asarray(cut) >= 128, room), 1)   # and a little of its own shallows
    rim = grow_by(land, RIM_WIDTH) & ~land
    shallows = grow_by(land | rim, SHALLOWS_WIDTH) & ~(land | rim)
    block = np.ones((ART, ART), dtype=bool)
    land, rim, shallows = (np.kron(mask, block) for mask in (land, rim, shallows))
    # The painting inside it at the map's full resolution, as the farm and
    # the restaurant are drawn: in two-pixel blocks it had half their detail
    # and looked blurred beside them. Shrunk smooth, then crisped up again.
    art = view.crop((nl, nt, nr, nb)).resize((width * ART, height * ART), Image.LANCZOS)
    radius, percent, threshold = SHARPEN
    art = art.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold))
    pad = room * ART
    colours = np.pad(np.asarray(art).astype(np.int16), ((pad, pad), (pad, pad), (0, 0)),
                     mode="edge")
    copy = np.zeros(colours.shape, dtype=np.int16)
    copy[land] = colours[land]
    copy[rim] = RIM
    copy[shallows] = SHALLOWS
    painted = land | rim | shallows

    # Centred on the old painting, on the map's two-pixel grid, and clipped
    # where the shallows run off the edge of the map, as the old ones did.
    cx, cy = (ol + orr) // 2, (ot + ob) // 2
    x0 = (cx - copy.shape[1] // 2) // ART * ART
    y0 = (cy - copy.shape[0] // 2) // ART * ART
    sx, sy = max(0, -x0), max(0, -y0)
    ex = min(copy.shape[1], region.shape[1] - x0)
    ey = min(copy.shape[0], region.shape[0] - y0)
    target = region[y0 + sy:y0 + ey, x0 + sx:x0 + ex]
    keep = painted[sy:ey, sx:ex]
    target[keep] = copy[sy:ey, sx:ex][keep]

    pixels[top:bottom, left:right, :3] = region.astype(np.uint8)
    Image.fromarray(pixels).save(ARCHIPELAGO_MAP)
    print(f"Momoshima repainted on {Path(ARCHIPELAGO_MAP).name}: "
          f"{copy.shape[1]}x{copy.shape[0]} at ({left + x0}, {top + y0}), "
          f"its painting fitted to {PAINTING_BOX}.")


if __name__ == "__main__":
    main()
