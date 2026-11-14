"""Write the kitchen's particle sprite sheet.

Run from the project root:
    python tools/make_kitchen_fx_textures.py

Saves assets/effects/kitchen/particles.png (16x16 cells) and particles.json
(where each cell is). The drawings live in game/locations/kitchen/
particle_art.py. Needs only the standard library, and gives the same file
every run.
"""

import json
from pathlib import Path
import struct
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from game.app.constants import ASSETS_DIR
from game.locations.kitchen import particle_art

OUT_DIR = Path(ASSETS_DIR) / "effects" / "kitchen"


def write_png(path, rows):
    height, width = len(rows), len(rows[0])
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for pixel in row:
            raw.extend(pixel)

    def chunk(tag, body):
        return (struct.pack(">I", len(body)) + tag + body
                + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)   # 8-bit RGBA
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_png(OUT_DIR / "particles.png", particle_art.sheet_rows())
    cells = {name: [*particle_art.cell_origin(name), particle_art.CELL, particle_art.CELL]
             for name in particle_art.NAMES}
    (OUT_DIR / "particles.json").write_text(
        json.dumps({"cell": particle_art.CELL, "cells": cells}, indent=2) + "\n",
        encoding="utf-8")
    width, height = particle_art.sheet_size()
    print(f"wrote {OUT_DIR / 'particles.png'} ({width}x{height}, {len(cells)} cells)")


if __name__ == "__main__":
    main()
