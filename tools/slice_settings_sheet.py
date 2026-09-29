"""
tools/slice_settings_sheet.py - Slicing pipeline for Settings UI into generated_assets/ui.

Extracts components from assets/items/settings_component.jpg:
  - settings_board.png: Outer hanging ropes, SETTINGS plaque, wood frame, washi paper bed
  - slider_bamboo.png: Bamboo slider track
  - knob_coin.png: Round gold coin slider knob (Music)
  - knob_shell.png: Scallop seashell slider knob (Sound)
  - icon_lantern.png: Red paper lantern active row indicator

Per user direction:
  - Output is saved to generated_assets/ui/ so no slice image files are committed to Git.
  - The Back button on the sheet is ignored.
"""

import os
import numpy as np
from PIL import Image

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JPG_SHEET = os.path.join(ROOT_DIR, "assets", "items", "settings_component.jpg")
PNG_SHEET = os.path.join(ROOT_DIR, "assets", "items", "settings_component.png")
OUTPUT_DIR = os.path.join(ROOT_DIR, "generated_assets", "ui")


def flood_from(mask, seed):
    """Grows seed through True cells of mask using whole-array NumPy shifts."""
    reach = mask & seed
    while True:
        grown = reach.copy()
        grown[1:, :] |= reach[:-1, :]
        grown[:-1, :] |= reach[1:, :]
        grown[:, 1:] |= reach[:, :-1]
        grown[:, :-1] |= reach[:, 1:]
        grown &= mask
        if grown.sum() == reach.sum():
            return reach
        reach = grown


def recover_transparency(img_rgb):
    """Removes uniform slate background or checkerboard to produce crisp RGBA transparency."""
    arr = np.array(img_rgb)

    # Check for uniform dark slate background in JPG: ~[76, 82, 98]
    bg_color = np.array([76, 82, 98], dtype=float)
    dist = np.linalg.norm(arr.astype(float) - bg_color, axis=2)
    is_slate_bg = dist < 24

    # Also handle neutral grey/white checkerboard if PNG fallback
    diff = arr.max(axis=2).astype(int) - arr.min(axis=2).astype(int)
    mean = arr.mean(axis=2)
    is_checker_bg = (diff <= 14) & (mean >= 170)

    is_bg = is_slate_bg | is_checker_bg

    # Seed flood-fill from the 4 outer image borders
    seed = np.zeros(is_bg.shape, dtype=bool)
    seed[0, :] = seed[-1, :] = seed[:, 0] = seed[:, -1] = True
    bg_mask = flood_from(is_bg, seed)

    # Convert to RGBA
    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)
    rgba = np.dstack([arr, alpha])
    return Image.fromarray(rgba)


def crop_tight(img, box):
    """Crops bounding box and trims any remaining fully transparent border pixels."""
    crop = img.crop(box)
    bbox = crop.getbbox()
    if bbox:
        crop = crop.crop(bbox)
    return crop


def slice_all():
    """Extracts all required components into generated_assets/ui/."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    sheet_path = JPG_SHEET if os.path.isfile(JPG_SHEET) else PNG_SHEET
    if not os.path.isfile(sheet_path):
        raise FileNotFoundError(f"Neither {JPG_SHEET} nor {PNG_SHEET} found.")

    print(f"Loading {sheet_path}...")
    sheet_rgb = Image.open(sheet_path).convert("RGB")
    print("Recovering alpha transparency...")
    sheet_rgba = recover_transparency(sheet_rgb)

    # Clean out text label 'settings_panel.png' floating above board top-left
    arr_rgba = np.array(sheet_rgba)
    arr_rgba[0:190, 0:545, 3] = 0
    clean_rgba = Image.fromarray(arr_rgba)

    # 1. settings_board.png (Top board, hanging ropes, timber frame, washi paper)
    print("Extracting settings_board.png...")
    board = crop_tight(clean_rgba, (180, 0, 1345, 765))
    board.save(os.path.join(OUTPUT_DIR, "settings_board.png"))
    print(f"Saved settings_board.png: {board.size}")

    # 2. slider_bamboo.png (Bamboo slider track)
    print("Extracting slider_bamboo.png...")
    bamboo = crop_tight(clean_rgba, (100, 940, 795, 1000))
    bamboo.save(os.path.join(OUTPUT_DIR, "slider_bamboo.png"))
    print(f"Saved slider_bamboo.png: {bamboo.size}")

    # 3. knob_coin.png (Round gold coin slider knob)
    print("Extracting knob_coin.png...")
    coin = crop_tight(clean_rgba, (870, 1280, 1045, 1460))
    coin.save(os.path.join(OUTPUT_DIR, "knob_coin.png"))
    print(f"Saved knob_coin.png: {coin.size}")

    # 4. knob_shell.png (Scallop seashell slider knob)
    print("Extracting knob_shell.png...")
    shell = crop_tight(clean_rgba, (1170, 1285, 1350, 1455))
    shell.save(os.path.join(OUTPUT_DIR, "knob_shell.png"))
    print(f"Saved knob_shell.png: {shell.size}")

    # 5. icon_lantern.png (Red paper lantern row indicator)
    print("Extracting icon_lantern.png...")
    lantern = crop_tight(clean_rgba, (1570, 915, 1695, 1120))
    lantern.save(os.path.join(OUTPUT_DIR, "icon_lantern.png"))
    print(f"Saved icon_lantern.png: {lantern.size}")

    print("All components cleanly sliced and saved to generated_assets/ui/ successfully!")


def ensure_settings_slices():
    """Auto-heals the generated_assets/ui/ cache if missing on first launch."""
    required = ["settings_board.png", "slider_bamboo.png", "knob_coin.png", "knob_shell.png", "icon_lantern.png"]
    if not all(os.path.isfile(os.path.join(OUTPUT_DIR, f)) for f in required):
        slice_all()


if __name__ == "__main__":
    slice_all()
