"""Shared project paths, display settings, palette and asset references.

Paths resolve from this module to the repository root, independent of the
launching working directory. Existing palette and asset names are retained."""

from pathlib import Path
import os

# =============================================
# 1. FILE & DIRECTORY PATHS
# =============================================
ROOT_DIR = Path(__file__).resolve().parents[2]

ASSETS_DIR = ROOT_DIR / "assets"

AUDIO_DIR = ASSETS_DIR / "audio"
FONTS_DIR = ASSETS_DIR / "fonts"
CHARACTERS_DIR = ASSETS_DIR / "characters"
TEAM_CHARACTERS_DIR = CHARACTERS_DIR / "team"
BACKGROUNDS_DIR = ASSETS_DIR / "backgrounds"
ABOUT_RESTAURANT_BG = BACKGROUNDS_DIR / "scene1.png"
ITEMS_DIR = ASSETS_DIR / "items"
# Foreground overlay art: transparent copies of things already painted into a
# map, laid back over it so the player can be drawn between the two. All in one
# folder, so the data file stores a bare file name - see game/shared/world/overlays.py.
OVERLAYS_DIR = ITEMS_DIR / "overlays"
# Hand-authored level data that is edited rather than drawn: collision
# rectangles, and anything else a scene would otherwise hardcode by the
# dozen. Kept under assets/ because it is content, not code.
DATA_DIR = ASSETS_DIR / "data"
SOUND_EFFECT_DIR = ASSETS_DIR / "sound_effect"

# PROJECT_DIR kept as a plain str (not a Path) to match the prototype's
# os.path-based helpers moved verbatim into game/shared/art.py and game/shared/audio.py.
PROJECT_DIR = str(ROOT_DIR)

# Folder where procedurally-generated sprites are written at runtime.
# These are code-generated, not hand-drawn or downloaded assets - the
# folder is created fresh each run.
GENERATED_DIR = os.path.join(PROJECT_DIR, "generated_assets")
os.makedirs(GENERATED_DIR, exist_ok=True)

# Where the upscaled pose cut-outs taken out of a character sheet are
# written (game/shared/player/art.py's _cache_texture). Kept apart from the rest of
# generated_assets/ because there is one file per pose per character -
# roughly 130 of them - and they are all the same kind of thing.
SCALED_DIR = os.path.join(GENERATED_DIR, "scaled")
os.makedirs(SCALED_DIR, exist_ok=True)

# Where the per-letter animalese blips are written (game/shared/dialogue/voice.py). One file
# per letter per pitch - 26 of them for every character voice that actually
# speaks during a run - so like the scaled poses above they are kept in
# their own folder rather than loose among the one-off sprites. Unlike the
# rest of generated_assets/ these survive between runs and are only written
# once: see game/shared/dialogue/voice.py's skip-if-present check.
VOICE_DIR = os.path.join(GENERATED_DIR, "voice")
os.makedirs(VOICE_DIR, exist_ok=True)


# =============================================
# 2. WINDOW & DISPLAY SETTINGS
# =============================================
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080  # Standard 16:9 Full HD
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
SCREEN_TITLE = "Shōtei Sushiya"
TEX_SCALE = 6

# =============================================
# 3. COLOR PALETTE TOKENS - doc's named tokens (RGB Tuples)
# =============================================
WOOD_DARK = (58, 38, 24)
PARCHMENT_BG = (250, 246, 232)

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
                                    # this name (see game/shared/widgets/menu.py, etc.)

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
# Shared protagonist artwork and the fishing scene's fish sheet.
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
# A fish drawn on its own rather than on the sheet, and swimming with it:
# the white tuna the kitchen slices - see game/locations/fishing/fish.py.
WHITE_TUNA_ART = os.path.join(str(ITEMS_DIR), "fish", "white_tuna.png")

# Captain Hook, who stands on the fishing island's jetty: a sheet of him from
# the front, from behind, in profile and sailing his boat, on a plain grey -
# see game/locations/fishing/captain.py.
CAPTAIN_SHEET = os.path.join(str(CHARACTERS_DIR), "captain_hook", "captain_hook.jpeg")

# The catching net: four drawings of one swing, on a checkerboard - see
# game/locations/fishing/net.py.
NET_SHEET = os.path.join(str(ITEMS_DIR), "net", "catching_net.png")

# The Barn Keeper, who stands inside the barn's interior and offers to feed
# and brush the cattle for a reward of beef - one painting of him standing,
# with a genuinely transparent background rather than a flattened
# checkerboard like Captain Hook's sheet - see
# game/locations/farm/barn_keeper.py.
BARN_KEEPER_SHEET = os.path.join(str(CHARACTERS_DIR), "barn_keeper", "barn_keeper.png")

# The two places: the island he fishes from, and where a fish is met face
# to face once it is on the line.
FISHING_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR), "island.jpeg")
CATCHING_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR), "catching_scene.png")

# Scene 3's farming island: the rice mill, the tilled plot, the barn, the
# coop and the dock the boat ties up at, all in one painted top-down map.
# Drawn at 1672x941 - exactly 16:9, so it covers the 1920x1080 canvas with
# nothing trimmed off the sides.
FARM_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR), "farm_island.png")

# Scene 1's home island: the restaurant, its lantern-lit lawn, the bridge over
# the stream and the dock the postman's boat ties up at. Drawn at 2752x1536,
# exactly 16:9, so it covers the 1920x1080 canvas with nothing trimmed. The
# same painting is shown on the About page (ABOUT_RESTAURANT_BG).
RESTAURANT_BACKGROUND = os.path.join(str(BACKGROUNDS_DIR), "scene1.png")

# The archipelago map shown by the map document: the three island paintings
# placed on one sea.
ARCHIPELAGO_MAP = os.path.join(str(BACKGROUNDS_DIR), "archipelago_map.png")

# The barn on its own, on a transparent background, drawn to the same
# 1672x941 layout as the map above so it lines up pixel for pixel. Used to
# measure the barn's ground footprint for collision, and later to redraw the
# barn over the player when he walks behind it.
BARN_OVERLAY = os.path.join(str(OVERLAYS_DIR), "barn_overlay.png")

# The rice mill, likewise on its own and drawn to the same 1672x941 layout,
# so the player can pass behind its wheel and roof too.
RICE_MILL_OVERLAY = os.path.join(str(OVERLAYS_DIR), "rice_mill_overlay.png")

# The poultry animation frames, cut from a source sheet offline and kept as
# art. One folder per action underneath, each holding <action>_<facing>_<n>.png.
# Every frame of an animal shares one canvas with its feet centred, which is
# what lets a mirrored pose line up - see game/shared/animation.py.
HEN_FRAMES = os.path.join(str(ITEMS_DIR), "chicken", "white")
ROOSTER_FRAMES = os.path.join(str(ITEMS_DIR), "chicken", "rooster")

# The barn's own cattle, cut from two source sheets the same way - see
# game/locations/farm/barn.py's two wandering cows in the fenced stalls.
COW_HOLSTEIN_FRAMES = os.path.join(str(ITEMS_DIR), "animal", "cow_holstein")
COW_BROWN_FRAMES = os.path.join(str(ITEMS_DIR), "animal", "cow_brown")

# Scene 3's static obstacles - tree trunks, fence sections, loose props -
# as editable data rather than a hardcoded list. Written by the in-game
# collider editor (F4) and read at scene load. See game/shared/world/collision.py.
FARM_OBSTACLES_JSON = os.path.join(str(DATA_DIR), "farm_obstacles.json")

# Scene 1's hand-drawn collision edits, on top of the painted mask in
# game/shared/art.py's RestaurantBackdrop: boxes that block, and "walkable" boxes
# that open the ground back up. Written by the F4 editor (CTRL+S).
SCENE1_OBSTACLES_JSON = os.path.join(str(DATA_DIR), "scene1_obstacles.json")

# Scene 2's hand-drawn collision edits, on top of the fishing island's painted
# mask and its OBSTACLES (game/locations/fishing/backdrop.py). Written by the
# F4 editor (CTRL+S); there is no file until the first save.
FISHING_OBSTACLES_JSON = os.path.join(str(DATA_DIR), "fishing_obstacles.json")

# What plays under each of them, on a loop, for as long as the player is
# there. A mythical fish brings its own track, which is most of what makes
# meeting one feel different from meeting the tenth mackerel.
#
# Every track plays equally loud: about -40 dBFS (RMS) at the Music slider's
# default, which leaves the footsteps, the sea and the other effects heard
# over the music rather than buried under it - with the speakers turned well
# up, the tracks at their old levels drowned the footsteps by 10-15 dB.
# The files are mastered differently, so their base volumes differ. Measured
# over each whole track, RMS in dBFS, and the base volume that brings it to
# -40 (base = 100 * 10 ** ((-40 - dBFS) / 20)):
#
#   main_menu          -13.9 ->  5     main_island       -19.6 -> 10
#   island_scene       -15.5 ->  6     farming_island    -21.2 -> 11
#   catching_fish      -18.9 ->  9     mythical_fish     -14.1 ->  5
#   kitchen_afternoon  -14.2 ->  5 (game/locations/kitchen/sounds.py)
#
# Music.level is volume/100, so every one of them is an attenuation - no
# clipping risk.
MUSIC_SLIDER_DEFAULT = 10    # where the Music slider starts, and the level
                             # every base volume below is given at
ISLAND_BGM = os.path.join(str(AUDIO_DIR), "main_menu.mp3")
CATCHING_BGM = os.path.join(str(AUDIO_DIR), "catching_fish_scene.mp3")
MYTHICAL_BGM = os.path.join(str(AUDIO_DIR), "mythical_fish_scene.mp3")
ISLAND_BGM_VOLUME = 5        # 0-100, read the way a device volume slider does
CATCHING_BGM_VOLUME = 9
MYTHICAL_BGM_VOLUME = 5

# Scene 1, the restaurant island. Its own track, distinct from the menu
# music; mastered quieter than it (see the table above).
RESTAURANT_BGM = os.path.join(str(AUDIO_DIR), "main_island.mp3")
RESTAURANT_BGM_VOLUME = 10

# Scene 3's farming island. Its own track rather than the fishing island's,
# since the two islands are meant to feel like different places. The
# quietest-mastered file of them all, so the highest base volume.
FARM_BGM = os.path.join(str(AUDIO_DIR), "farming_island.mp3")
FARM_BGM_VOLUME = 11

# Scene 2's fishing island (Momoshima). Its own track, like the farm's: the
# menus keep ISLAND_BGM above, and the island the fishing is done from has
# the prototype's island_scene.mp3 under it.
FISHING_BGM = os.path.join(str(AUDIO_DIR), "island_scene.mp3")
FISHING_BGM_VOLUME = 6
# The sea under the fishing island's music: waves washing in, looped. The
# recording is very quiet (-46.5 dBFS), so it plays at full volume, which
# puts it about 6.5 dB under the music: plainly there, never over it. It
# follows the Music slider with the music, so turning one down turns both.
SEA_WAVES_AMBIENCE = os.path.join(str(AUDIO_DIR), "Sea Waves - Sound Effect.mp3")
SEA_WAVES_VOLUME = 100

# The tick under every answer the player gives a message box. Louder than
# the music on the same scale, because it is a fraction of a second long
# and has to be heard over a track that is playing continuously.
CLICK_SFX = os.path.join(str(SOUND_EFFECT_DIR), "clicked.mp3")
CLICK_SFX_VOLUME = 15

# Each of these has its own volume on the same 0-100 scale. The Settings
# "Sound" slider scales all sound effects together (game/shared/audio.py's
# set_sound_volume), keeping the differences between them.
FOOTSTEP_VOLUME = 63         # grass footsteps under the player, level with the
                             # music (-40 dBFS over each footfall's first beat)
VOICE_VOLUME = 40            # animalese speech blips in dialogue
BOAT_SAIL_VOLUME = 15        # the postman's boat arriving and leaving (Scene 1)

# The chime under every "XXX Collected!" banner (game/shared/widgets/collection.py).
# Louder than the click - it plays over open-air farm ambience rather than a
# menu's silence, and it is the whole point of the moment rather than a tick
# under something else.
COLLECTED_SFX = os.path.join(str(SOUND_EFFECT_DIR), "received_an_item.mp3")
COLLECTED_SFX_VOLUME = 35

# The splash under watering a tile (game/locations/farm/scene.py's _tile_menu_chosen).
# Between the other two on this scale - it plays over open-air farm ambience
# like the collected chime, but it is a quieter, everyday action rather than
# the moment a reward is handed over. The source clip runs longer than the
# splash itself sounds like it should - see game/shared/audio.py's SoundEffect for
# how playback is cut short at 0.5s rather than trimming the file.
WATER_SFX = os.path.join(str(SOUND_EFFECT_DIR), "water_pouring.mp3")
WATER_SFX_VOLUME = 45

# The grinding sound under Hold E at the rice mill, played once when one
# paddy_rice becomes one processed_rice (game/locations/farm/scene.py's
# _use_rice_mill), at 1.5x speed (game/shared/audio.py's get_rice_mill_sound) to
# match the one-second vibrate/dust animation's energy. Louder than the
# collected chime on this scale - a grinding machine is a bigger, coarser
# sound than a soft chime and needs to read clearly over open-air farm
# ambience even sped up and cut short.
RICE_MILL_SFX = os.path.join(str(SOUND_EFFECT_DIR), "grain_sieve_machine_sound.mp3")
RICE_MILL_SFX_VOLUME = 70

# The creak under Hold E at the barn doors (scenes/farm_island.py's
# _enter_barn), played instead of the usual click the instant the player
# steps through to BarnInteriorScene. On the same scale as the click it
# replaces here rather than the louder station sounds - a door is a small,
# everyday action, not a reward or a machine starting up.
BARN_DOOR_SFX = os.path.join(str(SOUND_EFFECT_DIR), "wooden_door.mp3")
BARN_DOOR_SFX_VOLUME = 45

# The swish of the catching net, once per swing at a fish
# (game/locations/fishing/catching.py). On the same scale as the splash above.
NET_SFX = os.path.join(str(SOUND_EFFECT_DIR), "net_catching.mp3")
NET_SFX_VOLUME = 45

# A punch landing on a hooked fish, once per hit (catching.py's _punch). The
# file opens on two seconds of silence, so each hit starts PUNCH_SFX_START
# seconds in, just ahead of the blow. Over its first beat it is about a
# quarter louder than the net, and it is heard several times in a row, so it
# is set a few decibels under the net.
PUNCH_SFX = os.path.join(str(SOUND_EFFECT_DIR), "Punch Sound Effect.mp3")
PUNCH_SFX_VOLUME = 25
PUNCH_SFX_START = 2.03

# The moment a punched fish is stunned, once (catching.py's _stun). Until
# stun.mp3 is added to assets/sound_effect/, the stun is silent: a missing
# file plays nothing rather than stopping the game.
STUN_SFX = os.path.join(str(SOUND_EFFECT_DIR), "stun.mp3")
STUN_SFX_VOLUME = 40

# The swish of the fishing rod coming out - Q, or a cast off the shore
# (game/locations/fishing/scene.py's _rod_out). A short, sharp clip, a touch
# under the net on this scale.
ROD_SFX = os.path.join(str(SOUND_EFFECT_DIR), "fishing_rod_taking_out.mp3")
ROD_SFX_VOLUME = 40

# A hop (Space), in every scene that has one (the shared character's jump()).
# The clip is loud for its size - about three and a half times the rod's
# average level - so it is set well down to land about level with the rod.
HOP_SFX = os.path.join(str(SOUND_EFFECT_DIR), "hopping.mp3")
HOP_SFX_VOLUME = 12

# Footsteps on the fishing island's boards - the pier and the jetty - in place
# of the grass ones (game/locations/fishing/scene.py's _footstep_sound). Cut
# to its first footfall like those, which is far louder in its file than the
# grass one is in its own: at 10 it plays at -40 dBFS, level with the grass
# footsteps and the music.
WOOD_STEP_SFX = os.path.join(str(SOUND_EFFECT_DIR), "walking_on_wood.mp3")
WOOD_STEP_VOLUME = 10

# And on the rest of the island, sand. Its clip opens on a third of a second
# of silence, so each footfall starts SAND_STEP_START seconds into it, just
# ahead of the first step. At 50 it plays level with the boards, the grass
# and the music (-40 dBFS).
SAND_STEP_SFX = os.path.join(str(SOUND_EFFECT_DIR), "walking_on_sand.mp3")
SAND_STEP_VOLUME = 50
SAND_STEP_START = 0.34

# The animalese voice library: one recording of every letter A-Z, each a
# flat 0.15 seconds long, in one file. game/shared/dialogue/voice.py cuts letters out of it
# and resamples them to give each character their own pitch. Lives in
# assets/audio/ because project_structure.md ss(assets) names that folder as
# holding the animalese voice library alongside the BGM tracks.
ANIMALESE_WAV = os.path.join(str(AUDIO_DIR), "animalese.wav")

# The game's font for player-facing text: Fredoka, a rounded display face
# from Google Fonts under the SIL Open Font License
# (assets/fonts/Fredoka-OFL.txt), free to bundle and ship. Shipped as
# Google's variable file; Arcade's Windows text engine (DirectWrite) draws
# both its regular and bold weights from it. Loaded lazily through
# game.shared.text.game_font(). Developer overlays keep the default font.
GAME_FONT = os.path.join(str(FONTS_DIR), "Fredoka-Variable.ttf")
GAME_FONT_NAME = "Fredoka"
