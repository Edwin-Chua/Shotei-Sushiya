"""
Shared constants: file paths, window/display settings, colour palette.

This merges two sources:
  - The tokens prescribed by docs/project_structure.md ss4.1 (path
    resolution, SCREEN_WIDTH/HEIGHT at 1920x1080, FPS, TEX_SCALE, and the
    named palette tokens WOOD_DARK/INK_COLOR/PARCHMENT_BG/WHITE/BLACK).
  - The prototype's own constants (from scene2/run.py) needed to run the
    Title/Settings/Guide menu chain unchanged: its own palette names
    (WOOD, SKY_TOP, SKY_BOTTOM, GRASS_LIGHT, GRASS_DARK), the asset path
    constants (rewired to this project's assets/ layout), and the
    generated-assets folders.

Both palettes are kept side by side under their original names rather
than merged into one set - nothing here renames a prototype constant,
so code moved verbatim from run.py keeps working without edits.
"""

from pathlib import Path
import os

# =============================================
# 1. FILE & DIRECTORY PATHS
# =============================================
ROOT_DIR = Path(__file__).resolve().parent.parent

# Auto-detect 'assets' or legacy 'asset' directory (per project_structure.md)
_possible_assets = ROOT_DIR / "assets"
ASSETS_DIR = _possible_assets if _possible_assets.exists() else (ROOT_DIR / "asset")

AUDIO_DIR = ASSETS_DIR / "audio"
CHARACTERS_DIR = ASSETS_DIR / "characters"
TEAM_CHARACTERS_DIR = CHARACTERS_DIR / "team"
BACKGROUNDS_DIR = ASSETS_DIR / "backgrounds"
ABOUT_RESTAURANT_BG = BACKGROUNDS_DIR / "about-restaurant.png"
ITEMS_DIR = ASSETS_DIR / "items"
SOUND_EFFECT_DIR = ASSETS_DIR / "sound_effect"

# PROJECT_DIR kept as a plain str (not a Path) to match the prototype's
# os.path-based helpers moved verbatim into core/art.py and core/audio.py.
PROJECT_DIR = str(ROOT_DIR)

# Folder where procedurally-generated sprites are written at runtime.
# These are code-generated, not hand-drawn or downloaded assets - the
# folder is created fresh each run.
GENERATED_DIR = os.path.join(PROJECT_DIR, "generated_assets")
os.makedirs(GENERATED_DIR, exist_ok=True)

# Where the upscaled pose cut-outs taken out of a character sheet are
# written (core/player.py's _cache_texture). Kept apart from the rest of
# generated_assets/ because there is one file per pose per character -
# roughly 130 of them - and they are all the same kind of thing.
SCALED_DIR = os.path.join(GENERATED_DIR, "scaled")
os.makedirs(SCALED_DIR, exist_ok=True)

# Where the per-letter animalese blips are written (core/voice.py). One file
# per letter per pitch - 26 of them for every character voice that actually
# speaks during a run - so like the scaled poses above they are kept in
# their own folder rather than loose among the one-off sprites. Unlike the
# rest of generated_assets/ these survive between runs and are only written
# once: see core/voice.py's skip-if-present check.
VOICE_DIR = os.path.join(GENERATED_DIR, "voice")
os.makedirs(VOICE_DIR, exist_ok=True)


# =============================================
# 2. WINDOW & DISPLAY SETTINGS (doc's values - project_structure.md ss4.1)
# =============================================
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080  # Standard 16:9 Full HD
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
SCREEN_TITLE = "Shōtei Sushiya"
FPS = 60
TEX_SCALE = 6

# =============================================
# 3. COLOR PALETTE TOKENS - doc's named tokens (RGB Tuples)
# =============================================
WOOD_DARK = (58, 38, 24)
INK_COLOR = (24, 20, 16)
PARCHMENT_BG = (250, 246, 232)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# =============================================
# 4. COLOR PALETTE TOKENS - prototype's own palette (scene2/run.py)
#    Kept under their original names, coexisting with the doc's tokens
#    above. Stardew-inspired, warm/cosy/saturated - original colours.
# =============================================
SKY_TOP = (46, 62, 110)        # dusky blue
SKY_BOTTOM = (255, 200, 130)   # warm horizon glow
GRASS_LIGHT = (139, 191, 79)
GRASS_DARK = (109, 163, 60)
WOOD = (120, 79, 48)
WOOD_DARK_PROTOTYPE = (85, 55, 33)  # prototype's own WOOD_DARK, kept apart
                                    # from the doc's WOOD_DARK above since
                                    # the two disagree on the exact shade -
                                    # code moved verbatim from run.py uses
                                    # this name (see ui/menu.py, etc.)

# =============================================
# 5. COLOR PALETTE TOKENS - UI Showcase & About screen (RGB Tuples)
# =============================================
INK_WARM = (64, 39, 27)
CREAM = (255, 237, 192)
BRASS = (214, 164, 83)

# ---------------------------------------------------------------------------
# The drawn art, rewired to this project's assets/ layout. One constant per
# file: point these somewhere else and the game picks the new art up, since
# the loaders measure what they are given rather than assuming anything
# about it.
# ---------------------------------------------------------------------------

# The two fishermen the player picks between, and the shoal that swims past
# whichever they chose. Both sheets are drawn to the same 8x8 layout, so one
# set of pose tables reads either of them.
# NOTE: character/fish art is not part of this migration (menu-only scope);
# these constants are kept for when the fishing scene is migrated later.
FISHERMEN = {
    "male": ("Iketei",
             os.path.join(str(CHARACTERS_DIR), "male_fisher_man",
                          "male_fisher_man.jpeg")),
    "female": ("Shōtei",
               os.path.join(str(CHARACTERS_DIR), "female_fisher_man",
                            "female_fisher_man.png")),
}
DEFAULT_FISHERMAN = "male"
FISH_SHEET = os.path.join(str(ITEMS_DIR), "fish", "fish.jpeg")

# The two places: the island he fishes from, and where a fish is met face
# to face once it is on the line.
FISHING_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR), "island.jpeg")
CATCHING_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR), "catching_scene.png")

# What plays under each of them, on a loop, for as long as the player is
# there. A mythical fish brings its own track, which is most of what makes
# meeting one feel different from meeting the tenth mackerel.
ISLAND_BGM = os.path.join(str(AUDIO_DIR), "main_menu.mp3")
CATCHING_BGM = os.path.join(str(AUDIO_DIR), "catching_fish_scene.mp3")
MYTHICAL_BGM = os.path.join(str(AUDIO_DIR), "mythical_fish_scene.mp3")
ISLAND_BGM_VOLUME = 20       # 0-100, read the way a device volume slider does
CATCHING_BGM_VOLUME = 10
MYTHICAL_BGM_VOLUME = 10

# The tick under every answer the player gives a message box. Louder than
# the music on the same scale, because it is a fraction of a second long
# and has to be heard over a track that is playing continuously.
CLICK_SFX = os.path.join(str(SOUND_EFFECT_DIR), "clicked.mp3")
CLICK_SFX_VOLUME = 35

# The animalese voice library: one recording of every letter A-Z, each a
# flat 0.15 seconds long, in one file. core/voice.py cuts letters out of it
# and resamples them to give each character their own pitch. Lives in
# assets/audio/ because project_structure.md ss(assets) names that folder as
# holding the animalese voice library alongside the BGM tracks.
ANIMALESE_WAV = os.path.join(str(AUDIO_DIR), "animalese.wav")
