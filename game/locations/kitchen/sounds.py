"""Kitchen sound effects and music, by name.

Each sound looks for its own file in assets/sound_effect/kitchen/ (.wav or
.mp3). Until that file exists, a stand-in made from a sound the game already
has plays instead - a click pitched down for a wooden thunk, the rice mill
for pouring rice - or nothing at all. Volumes follow the game's Sound
setting, the same way the click does; the kitchen's music follows the Music
setting.
"""

import os

from game.app.constants import (AUDIO_DIR, CLICK_SFX, COLLECTED_SFX, RICE_MILL_SFX,
                                SOUND_EFFECT_DIR, WATER_SFX)
from game.shared.audio import (MUSIC_REFERENCE, LoopingSoundEffect, SoundEffect,
                               get_catching_music, get_farm_music, get_island_music,
                               get_music, get_mythical_music, music_volume,
                               sound_scaled)

KITCHEN_SFX_DIR = os.path.join(str(SOUND_EFFECT_DIR), "kitchen")
KITCHEN_BGM = os.path.join(str(AUDIO_DIR), "kitchen_afternoon.mp3")

# Tune these by ear. Like every other sound in the game, each has a base
# volume on the 0-100 scale that the Settings sliders then scale.
# The kitchen track's base volume. While a station panel is open it dips to
# PANEL_DUCK of that, so the quiet effects there are not buried; the dip
# eases in over DUCK_SECONDS.
KITCHEN_BGM_VOLUME = 5       # -40 dBFS like every other track (game/app/constants.py)
PANEL_DUCK = 0.5
DUCK_SECONDS = 0.3
# The base volume of an effect whose loudness below is 1.0. A loudness of 1.4
# plays at 1.4 times this. Volumes stop at 100.
SFX_BASE = 70

# name: (loudness against the click, stand-in file, stand-in speed, cut after s)
ONE_SHOTS = {
    "rice_pour": (1.4, RICE_MILL_SFX, 1.5, 0.7),
    "gas_ignite": (1.2, CLICK_SFX, 0.7, None),
    "lid_rattle": (1.2, CLICK_SFX, 1.6, None),
    "steam_hiss": (1.2, WATER_SFX, 1.8, 0.6),
    "wood_thunk": (1.4, CLICK_SFX, 0.5, None),
    "rice_scoop": (1.8, CLICK_SFX, 0.8, None),     # a quiet file, so pushed up
    "fan_whoosh": (1.0, None, 1.0, None),
    "knife_slice": (1.2, CLICK_SFX, 1.3, None),
    "rice_press": (1.4, CLICK_SFX, 0.8, None),
    "plate_place": (1.4, CLICK_SFX, 0.9, None),
    "sizzle_burst": (1.4, WATER_SFX, 1.6, 0.6),     # a quiet file, so pushed up
    "oil_pop": (1.0, CLICK_SFX, 1.5, None),
    "egg_crack": (1.2, CLICK_SFX, 1.2, None),
    "cough": (1.0, None, 1.0, None),
    "taiko_ka": (1.4, CLICK_SFX, 1.2, None),        # a very quiet file, so pushed up
    "taiko_don": (0.9, CLICK_SFX, 0.6, None),
    "pan_toss": (1.4, CLICK_SFX, 0.9, None),        # a quiet file, so pushed up
    "flame_burst": (0.9, None, 1.0, None),
    "star_ding": (1.4, CLICK_SFX, 1.0, None),        # a quiet file, so pushed up
    "jingle_dish_complete": (0.8, COLLECTED_SFX, 1.0, None),
    "stamp_thump": (1.2, CLICK_SFX, 0.6, None),
    "badge_reveal": (0.8, None, 1.0, None),
    "fanfare_feast_rank": (0.8, None, 1.0, None),
}
# The kitchen's own files that run longer than their moment, cut after s.
OWN_CUTS = {
    "gas_ignite": 2.5,      # the file goes on burning for 16 s
    "lid_rattle": 0.9,      # three seconds of rattling; one hard rattle is wanted
}
# name: (loudness against the click, stand-in file)
LOOPS = {
    "water_pour": (1.3, WATER_SFX),
    "boil_loop": (1.0, None),       # silent until boil_loop.wav exists
    "lid_rattle": (1.2, CLICK_SFX),
    "sizzle_loop": (1.4, None),     # a quiet file, so pushed up
}
# The other scenes' tracks. Nothing stops them when a scene changes, so the
# kitchen stops them itself on the way in.
OTHER_MUSIC = (get_island_music, get_catching_music, get_mythical_music, get_farm_music)

_one_shots = {}


def find(name):
    """The kitchen's own file for this sound, or None."""
    for extension in (".wav", ".mp3"):
        path = os.path.join(KITCHEN_SFX_DIR, name + extension)
        if os.path.isfile(path):
            return path
    return None


def sfx_volume(loudness=1.0, amount=1.0):
    """The volume of a kitchen effect: its loudness times SFX_BASE, scaled by
    the Sound setting. `amount` (0-1) is how much of full volume to play."""
    return sound_scaled(SFX_BASE * loudness * amount)


def play(name, speed=1.0):
    """Play a one-shot sound once. `speed` above 1 plays it faster and
    higher, as a quicker fan stroke does."""
    loudness, stand_in, stand_in_speed, cut = ONE_SHOTS[name]
    if name not in _one_shots:
        own = find(name)
        if own is not None:
            _one_shots[name] = (SoundEffect(own, 0), OWN_CUTS.get(name), 1.0)
        elif stand_in is not None:
            _one_shots[name] = (SoundEffect(stand_in, 0), cut, stand_in_speed)
        else:
            _one_shots[name] = (None, None, 1.0)
    effect, stop_after, base_speed = _one_shots[name]
    if effect is None:
        return
    effect.volume = sfx_volume(loudness)
    effect.speed = base_speed * speed
    effect.play(stop_after=stop_after)


class Loop:
    """A looping sound whose volume can follow something, like the boil."""

    def __init__(self, name):
        self.loudness, stand_in = LOOPS[name]
        path = find(name) or stand_in
        self.effect = LoopingSoundEffect(path, 0) if path else None

    def set(self, amount):
        """Play at `amount` (0-1) of full volume; 0 stops it."""
        if self.effect is None:
            return
        self.effect.volume = sfx_volume(self.loudness, amount)
        self.effect.set_active(amount > 0.02)

    def stop(self):
        if self.effect is not None:
            self.effect.stop()


def set_music_level(track, duck=1.0):
    """Put the kitchen track at its base volume scaled by the Music setting,
    times `duck` (1 = not ducked)."""
    track.volume = round(track.base_volume * music_volume() / MUSIC_REFERENCE * duck)


def music():
    """The kitchen's own track, at the level the Music setting is at."""
    track = get_music(KITCHEN_BGM, KITCHEN_BGM_VOLUME)
    set_music_level(track)
    return track


def quiet_other_music():
    for track in OTHER_MUSIC:
        track().stop()
