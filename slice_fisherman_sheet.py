"""
Slice the fisherman's pose sheet into one PNG per pose.

The sheet is 8x8 drawn poses on a single flattened JPEG, which is awkward to
work with by hand: there is no transparency in it (the checkerboard behind
each pose is baked into the pixels) and the poses are not tidily boxed, so
cutting it into 64 equal squares in an image editor gives you grey-backed
sprites with the neighbour's fishing rod poking into the corner.

This writes the sheet out as separate transparent PNGs instead:

    poses/r0c0.png ... r7c7.png    every cell that has art
    poses/idle_south.png ...       stood about, 8 ways round
    poses/rod_south.png ...        stood fishing, 8 ways round
    poses/walk_south.png ...       on the move, 8 ways round
    poses/jump_south.png ...       mid-hop, 8 ways round
    poses/catch.png                his fish, held up
    poses/index.png                all of them, labelled
    poses/README.txt

It is a one-off tool, not part of the game - the game keys the sheet itself
at startup and never reads this folder. Run it whenever the sheet changes:

    python slice_fisherman_sheet.py

Every step of the work is imported from the game rather than reimplemented,
so the sprites in the folder are pixel for pixel the ones the game plays
with, and there is only one copy of the keying to keep right.
"""

import os

from PIL import Image, ImageDraw

import run as game

INDEX_COLUMNS = 8
INDEX_ZOOM = 2
INDEX_LABEL = 16
INDEX_PAD = 8
INDEX_BACKGROUND = (26, 66, 88)

README = """\
Poses cut out of the sheet next to this folder.

  r<row>c<col>.png   one cell of the sheet's 8x8 grid, counting from the top
                     left, cropped to what the drawing actually covers.
  idle_*.png         the eight he stands about in with nothing in his hands,
                     which is what the game draws him in by default.
  rod_*.png          the eight the game turns him to while stood fishing.
  walk_*.png         the eight it turns him to on the move, rod shouldered.
                     Where the sheet gives a pair of strides there are two,
                     _a and _b, alternated on the step.
  jump_*.png         mid-hop, the same leap turned round both ways.
  catch.png          the pose he strikes for a beat after landing a fish.
  index.png          all of the above with their file names on, for picking.

The named ones are not all just aliases of an r/c file - half of each set is
a mirrored copy, which no single cell of the sheet holds.

They are at the art's own resolution, roughly 43 pixels tall, NOT the size
they are drawn on screen. Blow one up by a whole number with nearest
neighbour - never by a fraction, and never smoothed, or the pixels smear.
In the game that is what _cache_texture() does, and SHEET_UPSCALE = 2 is
the size the fishing scene draws him at:

    from PIL import Image
    texture = _cache_texture(Image.open("poses/rod_east.png"), "rod_east")

Regenerate this folder with:  python slice_fisherman_sheet.py
"""


def slice_cells(sheet):
    """Every cell of the 8x8 grid that has something drawn in it.

    Cells sharing one drawing - the two halves of the ladder - come back from
    whichever cell was asked first, and the other is reported as a duplicate
    rather than written twice."""
    poses, duplicates, empty = [], [], []
    already = {}
    for row in range(game.SHEET_GRID):
        for col in range(game.SHEET_GRID):
            cell = f"r{row}c{col}"
            frame = game._sheet_frame(sheet, row, col)
            if frame is None:
                empty.append(cell)
                continue
            fingerprint = frame.tobytes()
            if fingerprint in already:
                duplicates.append((cell, already[fingerprint]))
                continue
            already[fingerprint] = cell
            poses.append((cell, frame))
    return poses, duplicates, empty


def slice_named(sheet):
    """The ones the game itself uses, under the names it knows them by: a
    stance per thing he does, eight ways round each, plus the one-offs.
    Where a direction has a pair of strides they come out as _a and _b."""
    poses = []
    for stance, table in game.FISHERMAN_STANCES.items():
        for direction, cells in table.items():
            stem = f"{stance}_{direction.replace('-', '_')}"
            for index, cell in enumerate(cells):
                suffix = f"_{'ab'[index]}" if len(cells) > 1 else ""
                poses.append((stem + suffix, game._sheet_frame(sheet, *cell)))
    for name, cell in game.FISHERMAN_EXTRA_POSES.items():
        poses.append((name, game._sheet_frame(sheet, *cell)))
    return poses


def write_index(poses, path):
    """One picture of the lot with their file names on it, so choosing a pose
    is a glance rather than opening sixty files.

    Each row is only as tall as its own tallest pose, and each name is
    written directly under the pose it belongs to. Sized to the tallest pose
    on the sheet instead, the ladder would leave every other row floating in
    a half-screen of empty water with its caption stranded at the top."""
    ruler = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    tile_w = max(max(frame.width for _, frame in poses) * INDEX_ZOOM,
                 max(ruler.textlength(name) for name, _ in poses)) + INDEX_PAD * 2
    rows = [poses[at:at + INDEX_COLUMNS]
            for at in range(0, len(poses), INDEX_COLUMNS)]
    heights = [max(frame.height for _, frame in row) * INDEX_ZOOM
               + INDEX_LABEL + INDEX_PAD * 2 for row in rows]

    sheet = Image.new("RGBA", (int(tile_w) * INDEX_COLUMNS, sum(heights)),
                      INDEX_BACKGROUND + (255,))
    pen = ImageDraw.Draw(sheet)
    top = 0
    for row, height in zip(rows, heights):
        for column, (name, frame) in enumerate(row):
            left = int(column * tile_w)
            blown_up = frame.resize((frame.width * INDEX_ZOOM, frame.height * INDEX_ZOOM),
                                    Image.NEAREST)
            # Stood on the row's ground line, with its name just underneath.
            base = top + height - INDEX_LABEL - INDEX_PAD
            sheet.alpha_composite(blown_up,
                                  (left + (int(tile_w) - blown_up.width) // 2,
                                   base - blown_up.height))
            pen.text((left + INDEX_PAD, base + 3), name, fill=(232, 244, 250))
            pen.line([(left, top), (left, top + height)], fill=(58, 104, 128))
        pen.line([(0, top + height - 1), (sheet.width, top + height - 1)],
                 fill=(58, 104, 128))
        top += height
    sheet.convert("RGB").save(path)


def slice_one(which, path):
    """Cut one character's sheet into a poses/ folder beside it."""
    pose_dir = os.path.join(os.path.dirname(path), "poses")
    if not os.path.isfile(path):
        print(f"{which}: no sheet at {path} - skipped")
        return
    os.makedirs(pose_dir, exist_ok=True)
    POSE_DIR = pose_dir

    sheet = game.key_checkerboard(path)
    cells, duplicates, empty = slice_cells(sheet)
    poses = cells + slice_named(sheet)

    for name, frame in poses:
        frame.save(os.path.join(POSE_DIR, f"{name}.png"))
    write_index(poses, os.path.join(POSE_DIR, "index.png"))

    # Clear out PNGs from a previous run that this one no longer produces -
    # renamed poses, or cells that have since been redrawn empty. Left
    # behind they are worse than missing, because there is nothing on a
    # stale file to say it is out of date.
    keeping = {f"{name}.png" for name, _ in poses} | {"index.png"}
    stale = [f for f in os.listdir(POSE_DIR)
             if f.endswith(".png") and f not in keeping]
    for name in stale:
        os.remove(os.path.join(POSE_DIR, name))
    with open(os.path.join(POSE_DIR, "README.txt"), "w", encoding="utf-8") as handle:
        handle.write(README)

    print(f"{which}: {len(poses)} poses written to {POSE_DIR}")
    print(f"  {len(cells)} cells + {len(poses) - len(cells)} named for the game")
    if stale:
        print(f"  {len(stale)} stale from a previous run, removed: "
              f"{', '.join(sorted(stale))}")
    if duplicates:
        pairs = ", ".join(f"{cell} is part of {owner}" for cell, owner in duplicates)
        print(f"  shared drawings, written once: {pairs}")
    if empty:
        print(f"  empty cells, nothing written: {', '.join(empty)}")


def main():
    """Both characters. They are drawn to the same layout, so the same cuts
    read either sheet and each one lands in its own folder."""
    for which, (name, path) in game.FISHERMEN.items():
        slice_one(which, path)


if __name__ == "__main__":
    main()
