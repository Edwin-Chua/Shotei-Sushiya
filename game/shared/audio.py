"""
Background music & sound effect managers.

Moved verbatim from the scene2 prototype (run.py). Two small wrappers
around arcade.Sound with graceful-fallback behaviour: a missing file, a
machine with no sound card, or no codec for the format all end the same
way here, with the game running silently rather than not running at all.
Music and sound are not worth a crash.

Music is a looping background track (streamed, since only one copy of a
multi-minute track ever plays). SoundEffect is a short, fire-and-forget
clip (loaded fully into memory so two clicks in quick succession can both
play without cutting each other off).
"""

import os
import weakref

import arcade
from game.app.constants import AUDIO_DIR

from game.app.constants import (
    PROJECT_DIR,
    ISLAND_BGM,
    ISLAND_BGM_VOLUME,
    MUSIC_SLIDER_DEFAULT,
    CATCHING_BGM,
    CATCHING_BGM_VOLUME,
    MYTHICAL_BGM,
    MYTHICAL_BGM_VOLUME,
    FARM_BGM,
    FARM_BGM_VOLUME,
    RESTAURANT_BGM,
    RESTAURANT_BGM_VOLUME,
    FISHING_BGM,
    FISHING_BGM_VOLUME,
    SEA_WAVES_AMBIENCE,
    SEA_WAVES_VOLUME,
    CLICK_SFX,
    CLICK_SFX_VOLUME,
    COLLECTED_SFX,
    COLLECTED_SFX_VOLUME,
    WATER_SFX,
    WATER_SFX_VOLUME,
    RICE_MILL_SFX,
    RICE_MILL_SFX_VOLUME,
    BARN_DOOR_SFX,
    BARN_DOOR_SFX_VOLUME,
    NET_SFX,
    NET_SFX_VOLUME,
    PUNCH_SFX,
    PUNCH_SFX_VOLUME,
    PUNCH_SFX_START,
    STUN_SFX,
    STUN_SFX_VOLUME,
    ROD_SFX,
    ROD_SFX_VOLUME,
    HOP_SFX,
    HOP_SFX_VOLUME,
    WOOD_STEP_SFX,
    WOOD_STEP_VOLUME,
    SAND_STEP_SFX,
    SAND_STEP_VOLUME,
    SAND_STEP_START,
    FOOTSTEP_VOLUME,
    VOICE_VOLUME,
    BOAT_SAIL_VOLUME,
)


# ---------------------------------------------------------------------------
# Music
#
# One looping track under the island. It is deliberately not tied to
# anything the player does: it starts when the scene opens, runs while he
# stands about doing nothing, and rolls straight back to the top when it
# ends, so a long spell of fishing never falls silent.
# ---------------------------------------------------------------------------
class Music:
    """A background track that plays until it is told to stop.

    A missing file, a machine with no sound card, no codec for the format:
    all of them end the same way here, with the game running silently
    rather than not running at all. Music is not worth a crash."""

    RESTART_AFTER = 0.5   # seconds of unexplained silence before restarting

    def __init__(self, path, volume):
        self.path = path
        self._volume = 0
        self.sound = None
        self.player = None
        self.quiet_for = 0.0
        self.silent = False    # tried and cannot: do not keep trying
        self.volume = volume   # 0-100, the scale a volume slider is read in

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, level):
        """Set on the 0-100 scale, and taken by whatever is playing right
        now - a volume control you cannot hear working is not one."""
        self._volume = min(max(int(level), 0), 100)
        if self.player is not None:
            try:
                self.player.volume = self.level
            except Exception:
                pass

    @property
    def level(self):
        """The volume as the fraction of full scale the audio library wants.

        Kept as 0-100 out where it is set, because that is the scale every
        volume control a player has ever touched is marked in, and 45 says
        'a bit under half' at a glance in a way 0.45 does not."""
        return self._volume / 100.0

    def _load(self):
        """The track itself, read the first time it is wanted and then kept.

        Streamed rather than decoded into memory - it is two minutes of
        audio and only one copy of it ever plays - and held across scenes,
        because FishingScene is rebuilt every in-game day and re-reading a
        five-megabyte file each morning would stall the frame it lands on."""
        if self.sound is not None or self.silent:
            return self.sound
        if not os.path.isfile(self.path):
            print(f"{os.path.relpath(self.path, PROJECT_DIR)} not found - "
                  "playing silently.")
            self.silent = True
            return None
        try:
            self.sound = arcade.Sound(self.path, streaming=True)
        except Exception as no_sound:      # no device, no codec, bad file
            print(f"cannot play {os.path.basename(self.path)} "
                  f"({no_sound}) - playing silently.")
            self.silent = True
        return self.sound

    @property
    def playing(self):
        return self.player is not None and self.player.playing

    def restart(self):
        """Play from the top, whether or not it is already going.

        For a track that belongs to a moment rather than to a place: every
        encounter should open on the same bar of music, however the last one
        ended.

        The file is reopened rather than the stream replayed, because a
        streaming source carries its own read position through being
        stopped and started again - play it a second time and it picks up
        where it was, not at the beginning. That is easy to miss, because a
        new player's clock reads from zero either way and makes a resume
        look like a rewind. A file freshly opened has nowhere to resume
        from, which is the only way to be sure of the first bar."""
        self.stop()
        self.sound = None
        self.start()

    def start(self):
        """Play from the top, or carry on if it is already going."""
        if self.playing:
            return
        sound = self._load()
        if sound is None:
            return
        try:
            self.player = sound.play(volume=self.level, loop=True)
        except Exception as no_sound:
            print(f"cannot play {os.path.basename(self.path)} "
                  f"({no_sound}) - playing silently.")
            self.silent = True
        self.quiet_for = 0.0

    def keep_going(self, dt):
        """Called every frame while the track is meant to be running.

        Looping is the audio library's own job and it does it seamlessly,
        so this is only here for the case it cannot handle: a stream that
        stops for good part-way through, when a device is switched or taken
        away. Silence is given half a second to explain itself first, so
        the gap at the loop point is never mistaken for a dead player and
        answered by jumping back to the top."""
        if self.player is None or self.player.playing:
            self.quiet_for = 0.0
            return
        self.quiet_for += dt
        if self.quiet_for >= self.RESTART_AFTER:
            self.player = None
            self.start()

    def stop(self):
        """Wind it up and let go of the player. Pausing alone would leave it
        holding the source, and the next start() could not rewind it."""
        if self.player is not None:
            try:
                self.sound.stop(self.player)
            except Exception:
                pass
            self.player = None
        self.quiet_for = 0.0


_MUSIC = {}

# The Settings "Music" slider. It starts at MUSIC_SLIDER_DEFAULT (so the
# default shows 10), and every track is scaled by it relative to its own
# base volume, given at that level - which keeps the loudness balancing
# between the files (game/app/constants.py).
MUSIC_REFERENCE = MUSIC_SLIDER_DEFAULT
_music_level = MUSIC_SLIDER_DEFAULT


def _apply_level(track):
    track.volume = round(track.base_volume * _music_level / MUSIC_REFERENCE)


def music_volume():
    """The Music slider's current value, 0-100."""
    return _music_level


def set_music_volume(level):
    """Set the Music slider: every track, including ones loaded later."""
    global _music_level
    _music_level = min(max(int(level), 0), 100)
    for track in _MUSIC.values():
        _apply_level(track)


def get_music(path, volume):
    """One player per track, kept for the run, so a track survives the scene
    it belongs to being rebuilt - which happens every in-game day, and on
    every trip out to meet a fish and back. `volume` is the track's base
    volume; the Music slider scales it."""
    if path not in _MUSIC:
        track = Music(path, volume)
        track.base_volume = volume
        _apply_level(track)
        _MUSIC[path] = track
    return _MUSIC[path]


def stop_music():
    """Silence every music track (for example during a travel cutscene)."""
    for track in _MUSIC.values():
        track.stop()


def play_music(track):
    """Make `track` the music that is playing: stop every other track, then
    start this one (a no-op if it is already going)."""
    for other in _MUSIC.values():
        if other is not track:
            other.stop()
    track.start()


def get_island_music():
    return get_music(ISLAND_BGM, ISLAND_BGM_VOLUME)


def get_catching_music():
    return get_music(CATCHING_BGM, CATCHING_BGM_VOLUME)


def get_mythical_music():
    return get_music(MYTHICAL_BGM, MYTHICAL_BGM_VOLUME)


def get_farm_music():
    return get_music(FARM_BGM, FARM_BGM_VOLUME)


def get_restaurant_music():
    """Scene 1, the restaurant island."""
    return get_music(RESTAURANT_BGM, RESTAURANT_BGM_VOLUME)


def get_fishing_music():
    """Scene 2, the fishing island."""
    return get_music(FISHING_BGM, FISHING_BGM_VOLUME)


def get_sea_ambience():
    """The sea washing in under the fishing island's music: a looped track
    of its own, played alongside it (start() it, rather than play_music(),
    which would stop the music) and scaled by the Music slider with it."""
    return get_music(SEA_WAVES_AMBIENCE, SEA_WAVES_VOLUME)


def encounter_music(mythical):
    """Which track belongs to the fish about to be met."""
    return get_mythical_music() if mythical else get_catching_music()


class SoundEffect:
    """A short sound, played on the spot and forgotten.

    Held in memory rather than streamed the way the music is: it is a
    fraction of a second long, it is wanted the instant the player acts
    rather than a moment later, and it has to be able to start again before
    the last one has finished - two answers in quick succession should tick
    twice, not cut each other off.

    Missing file, no sound card, no codec: as with the music, the game runs
    quietly rather than not at all."""

    def __init__(self, path, volume, speed=1.0, start=0.0):
        self.path = path
        self._volume = 0
        self.sound = None
        self.silent = False
        self.volume = volume    # 0-100, the same scale the music is set in
        # Playback rate arcade.Sound.play() takes directly - 1.0 is the
        # clip's own recorded speed. Not a pitch control on its own terms,
        # but pyglet's resampling moves pitch with it, the same trade a
        # tape or record sped up makes; that is an acceptable price for a
        # short, fire-and-forget clip that needs to feel snappier than the
        # source file was recorded.
        self.speed = speed
        # Seconds into the file each play begins, for a clip with silence
        # ahead of the moment it is meant to mark (the sand footsteps' opens
        # on a third of a second of it). Skipped to as it starts playing
        # rather than trimmed off the file, the way stop_after cuts the end.
        self.start = start

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, level):
        """Nothing to apply to a player here - a short sound reads the
        level when it starts, and it starts and finishes in a moment."""
        self._volume = min(max(int(level), 0), 100)

    @property
    def level(self):
        return self._volume / 100.0

    def load(self):
        """Read it now rather than on the first click, so the click that
        wants it is not the one that waits for the disk."""
        if self.sound is not None or self.silent:
            return self.sound
        if not os.path.isfile(self.path):
            print(f"{os.path.relpath(self.path, PROJECT_DIR)} not found - "
                  "no click.")
            self.silent = True
            return None
        try:
            self.sound = arcade.Sound(self.path, streaming=False)
        except Exception as no_sound:
            print(f"cannot play {os.path.relpath(self.path, PROJECT_DIR)} "
                  f"({no_sound}) - no click.")
            self.silent = True
        return self.sound

    def play(self, stop_after=None):
        """Fire and forget - nothing is kept, because there is nothing to
        stop, pause or come back to.

        stop_after is the exception: a clip whose source file runs longer
        than the moment it is meant to mark (the water splash's source is
        one such clip) needs cutting off rather than left to finish on its
        own. Given a number of seconds, the player arcade.Sound.play()
        hands back is kept just long enough to be told to stop, on the same
        arcade.schedule_once the game's other timers use, rather than
        trimming the file itself."""
        sound = self.load()
        if sound is None:
            return
        try:
            player = sound.play(volume=self.level, speed=self.speed)
            if self.start and player is not None:
                player.seek(self.start)
        except Exception:
            # A click that will not play is not worth interrupting the
            # game for, and it is one of many - so it is not worth a line
            # of output every time either.
            self.silent = True
            return
        if stop_after is not None and player is not None:
            arcade.schedule_once(
                lambda dt: sound.stop(player), stop_after)


class LoopingSoundEffect(SoundEffect):
    """A cached effect with explicit playback ownership for scene activities."""

    def __init__(self, path, volume):
        super().__init__(path, volume)
        self.player = None

    def set_active(self, active):
        if not active or self.level == 0:
            self.stop()
            return
        sound = self.load()
        if sound is None:
            return
        try:
            if self.player is None or not self.player.playing:
                self.player = sound.play(volume=self.level, loop=True)
            else:
                self.player.volume = self.level
        except Exception:
            self.silent = True
            self.stop()

    def stop(self):
        if self.player is not None:
            try:
                self.sound.stop(self.player)
            except Exception:
                pass
            self.player = None


# The Settings "Sound" slider. Every sound effect has its own base volume
# (game/app/constants.py); the slider reads in the click's own scale (so its
# default shows CLICK_SFX_VOLUME) and scales every effect relative to its base.
SOUND_REFERENCE = CLICK_SFX_VOLUME
_sound_level = CLICK_SFX_VOLUME
_EFFECTS = weakref.WeakSet()


def sound_scaled(base):
    """A base volume after the Sound slider, 0-100."""
    return min(100, max(0, round(base * _sound_level / SOUND_REFERENCE)))


def sound_volume():
    """The Sound slider's current value, 0-100."""
    return _sound_level


def set_sound_volume(level):
    """Set the Sound slider: every sound effect, including ones made later."""
    global _sound_level
    _sound_level = min(max(int(level), 0), 100)
    for effect in list(_EFFECTS):
        effect.volume = sound_scaled(effect.base_volume)


def _effect(path, base, cls=None, **kwargs):
    """A sound effect at its base volume, scaled by the Sound slider."""
    effect = (cls or SoundEffect)(path, sound_scaled(base), **kwargs)
    effect.base_volume = base
    _EFFECTS.add(effect)
    return effect


def voice_level():
    """Animalese speech volume as a 0-1 fraction, read fresh every blip."""
    return sound_scaled(VOICE_VOLUME) / 100.0


def create_boat_sail_sound():
    """Scene-owned playback, using Arcade's cached audio source."""
    return _effect(str(AUDIO_DIR / 'boat_sail.mp3'), BOAT_SAIL_VOLUME,
                   cls=LoopingSoundEffect)


_CLICK = None
_COLLECTED = None
_WATER = None
_RICE_MILL = None
_BARN_DOOR = None
_FOOTSTEP = None
_WOOD_STEP = None
_SAND_STEP = None
_NET = None
_PUNCH = None
_STUN = None
_ROD = None
_HOP = None


def get_footstep_sound():
    """Shared grass footsteps."""
    global _FOOTSTEP
    if _FOOTSTEP is None:
        _FOOTSTEP = _effect(str(AUDIO_DIR / 'footstep_grass.mp3'), FOOTSTEP_VOLUME)
    return _FOOTSTEP


def get_wood_step_sound():
    """Footsteps on boards - the fishing island's pier and jetty - loaded once."""
    global _WOOD_STEP
    if _WOOD_STEP is None:
        _WOOD_STEP = _effect(WOOD_STEP_SFX, WOOD_STEP_VOLUME)
    return _WOOD_STEP


def get_sand_step_sound():
    """Footsteps on sand - the fishing island's beach - loaded once."""
    global _SAND_STEP
    if _SAND_STEP is None:
        _SAND_STEP = _effect(SAND_STEP_SFX, SAND_STEP_VOLUME, start=SAND_STEP_START)
    return _SAND_STEP


def get_click_sound():
    """The tick under every answer the player gives, loaded once."""
    global _CLICK
    if _CLICK is None:
        _CLICK = _effect(CLICK_SFX, CLICK_SFX_VOLUME)
    return _CLICK


def get_collected_sound():
    """The chime under every "XXX Collected!" banner, loaded once."""
    global _COLLECTED
    if _COLLECTED is None:
        _COLLECTED = _effect(COLLECTED_SFX, COLLECTED_SFX_VOLUME)
    return _COLLECTED


def get_water_sound():
    """The splash under watering a tile, loaded once."""
    global _WATER
    if _WATER is None:
        _WATER = _effect(WATER_SFX, WATER_SFX_VOLUME)
    return _WATER


def get_rice_mill_sound():
    """The grind under Hold E at the rice mill, loaded once.

    Played at 1.5x speed - the source clip's own grinding pace read as
    sluggish next to MILL_RUN_DURATION's one-second shake, so it is sped up
    to match the animation's energy rather than left to run at its
    recorded tempo."""
    global _RICE_MILL
    if _RICE_MILL is None:
        _RICE_MILL = _effect(RICE_MILL_SFX, RICE_MILL_SFX_VOLUME, speed=1.5)
    return _RICE_MILL


def get_barn_door_sound():
    """The creak under Hold E at the barn doors, loaded once."""
    global _BARN_DOOR
    if _BARN_DOOR is None:
        _BARN_DOOR = _effect(BARN_DOOR_SFX, BARN_DOOR_SFX_VOLUME)
    return _BARN_DOOR


def get_net_sound():
    """The swish of the catching net, one per swing at a fish, loaded once."""
    global _NET
    if _NET is None:
        _NET = _effect(NET_SFX, NET_SFX_VOLUME)
    return _NET


def get_punch_sound():
    """A punch landing on a hooked fish, one per hit, loaded once - from
    just before the blow, past the silence its file opens with."""
    global _PUNCH
    if _PUNCH is None:
        _PUNCH = _effect(PUNCH_SFX, PUNCH_SFX_VOLUME, start=PUNCH_SFX_START)
    return _PUNCH


def get_stun_sound():
    """A punched fish going dizzy, once per stun, loaded once. Silent while
    its file is missing, like any other effect."""
    global _STUN
    if _STUN is None:
        _STUN = _effect(STUN_SFX, STUN_SFX_VOLUME)
    return _STUN


def get_rod_sound():
    """The fishing rod coming out, loaded once."""
    global _ROD
    if _ROD is None:
        _ROD = _effect(ROD_SFX, ROD_SFX_VOLUME)
    return _ROD


def get_hop_sound():
    """A hop, in any scene the player can hop in, loaded once."""
    global _HOP
    if _HOP is None:
        _HOP = _effect(HOP_SFX, HOP_SFX_VOLUME)
    return _HOP
