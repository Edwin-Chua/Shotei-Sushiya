"""Regenerate the settings artwork cache from the project root."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from game.screens.settings_art import slice_all

if __name__ == "__main__":
    slice_all()
