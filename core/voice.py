"""
Animalese speech synthesis - the voice blips under the typewriter text.

Per docs/project_structure.md ss4.5: every character who speaks has their own
vocal pitch, and the words appearing a letter at a time are accompanied by
gibberish speech in that pitch. This is the synthesiser behind it.

The maths is vendored from the character_speak prototype's animalese.py,
which is itself a port of Acedio's animalese.js: one recording of every
letter A-Z sits in assets/audio/animalese.wav, each letter a flat 0.15
seconds long, and a letter is spoken by reading 0.075 seconds out of its
slot at a stride set by the pitch - stride above 1.0 walks through the
recording faster than real time, which is a shorter, higher letter.

What is deliberately NOT vendored is the prototype's playback. Its play()
writes the whole clip to a PyAudio stream and its say() sleeps between
characters, and both of them block until the sound has finished. In a
terminal demo that is exactly right. Inside a 60fps game loop it would
freeze the frame - and PyAudio would be a second audio backend running
alongside the one Arcade already has open. So nothing here imports pyaudio,
and nothing here waits for a sound to end.

Instead the blips go through the route every other asset in this project
takes: a real file on disk, loaded as an arcade.Sound, fired and forgotten
(see core/audio.py's SoundEffect, which the click under every menu answer
uses). Each pitch gets its 26 letters written once into
generated_assets/voice/<pitch>/ and then reused, so only the first run of a
fresh checkout pays for the synthesis and every run after it just opens
files. One sound per letter rather than one per line also means a line of
dialogue is not synthesised before it can be spoken: the text starts
appearing the moment the box opens.

Graceful fallback, as everywhere else in this project: a missing library, a
machine with no sound card, a numpy or wave error - all of them end with
`silent` set, one line of output, and blip() doing nothing. A conversation
with no voice still reads perfectly well; a conversation that crashes the
game does not.

Public surface:
    VOICES              - character name -> pitch, per project_structure ss4.5
    get_voice(which)    - a Voice by character name or by raw pitch, once
    Voice.blip(char)    - play one letter, non-blocking
"""

import os
import wave

import arcade
import numpy as np

from core.audio import get_click_sound
from core.constants import ANIMALESE_WAV, PROJECT_DIR, VOICE_DIR


# ---------------------------------------------------------------------------
# The library, and how a letter is cut out of it
#
# animalese.wav is 8-bit unsigned mono PCM: silence sits at 127 rather than
# at 0, which is why the padding value below is 127 and not something that
# looks more like nothing.
# ---------------------------------------------------------------------------
LIBRARY_LETTER_SECS = 0.15    # how long each letter is in the recording
OUTPUT_LETTER_SECS = 0.075    # how long each letter is when spoken
SILENCE_8BIT = 127            # midpoint of 8-bit unsigned PCM

# The letters are written back out as 16-bit signed rather than kept at the
# library's own 8 bits. Both load in Arcade - 8-bit was tried first and
# works on this machine - but 16-bit is the one format every audio backend
# pyglet can pick from handles identically, so a blip cannot go quietly
# missing on somebody else's sound card, and it leaves room for the short
# fade below to do its job. A letter is 3307 samples either way: 6.6KB
# instead of 3.3KB, twenty-six times over.
FADE_SAMPLES = 220            # ~5ms taper at each end of a letter

# Each speaking character's pitch. The five named ones are the values
# project_structure.md ss4.5 prescribes; parents are given as a range there
# (0.95-1.15) so the middle of it is taken. player_male is neutral, for the
# player who did not pick Shōtei - her own voice is `shotei`.
VOICES = {
    "shotei": 1.25,        # bright, high - the protagonist
    "postman": 1.05,       # friendly, medium
    "captain": 0.70,       # deep, grizzled - Captain Hook
    "barn_keeper": 0.90,   # warm, earthy
    "parent": 1.05,        # gentle, mature (doc: 0.95-1.15)
    "player_male": 1.00,   # neutral, for the male fisherman
    "hen": 1.55,           # quick, high - a startled cluck of a voice
    "rooster": 0.55,       # low and gruff; distinct from Captain Hook's 0.70
}

LETTERS = [chr(code) for code in range(ord("A"), ord("Z") + 1)]

_LIBRARY = None       # (samples, sample_rate), or False once known missing


def _library():
    """The recording, read once. False if it cannot be had, which is the
    caller's cue to run silently."""
    global _LIBRARY
    if _LIBRARY is not None:
        return _LIBRARY
    if not os.path.isfile(ANIMALESE_WAV):
        print(f"{os.path.relpath(ANIMALESE_WAV, PROJECT_DIR)} not found - "
              "dialogue will be silent.")
        _LIBRARY = False
        return False
    try:
        with wave.open(ANIMALESE_WAV, "rb") as source:
            if source.getsampwidth() != 1 or source.getnchannels() != 1:
                raise ValueError("expected 8-bit unsigned mono PCM, got "
                                 f"{source.getsampwidth() * 8}-bit "
                                 f"{source.getnchannels()}-channel")
            rate = source.getframerate()
            frames = source.readframes(source.getnframes())
        _LIBRARY = (np.frombuffer(frames, dtype=np.uint8), rate)
    except Exception as unreadable:
        print(f"cannot read {os.path.basename(ANIMALESE_WAV)} "
              f"({unreadable}) - dialogue will be silent.")
        _LIBRARY = False
    return _LIBRARY


def _letter_pcm(samples, rate, letter, pitch):
    """One letter, resampled at `pitch`, as 16-bit signed mono.

    This is animalese.js's inner loop, and animalese.py's after it:

        src_idx = library_letter_start + int(i * pitch)

    written as one numpy expression instead of a Python loop over 3307
    samples. Truncating a positive float to int is what astype(int) does, so
    the sample picked for every i is the same sample the loop would pick -
    26 letters times 3307 samples times however many voices speak in a run
    is enough work to be worth not doing one sample at a time.

    Reading past the end of the recording pads with silence, exactly as the
    original does; the last letter in the library is the only one that can
    run off the end, and only at a pitch above 1.0."""
    library_per_letter = int(LIBRARY_LETTER_SECS * rate)
    output_per_letter = int(OUTPUT_LETTER_SECS * rate)
    start = library_per_letter * (ord(letter) - ord("A"))

    source_index = start + (np.arange(output_per_letter) * pitch).astype(int)
    in_range = source_index < len(samples)
    eight_bit = np.where(in_range, samples[np.clip(source_index, 0,
                                                  len(samples) - 1)],
                         SILENCE_8BIT)

    # 8-bit unsigned (silence at 127) to 16-bit signed (silence at 0).
    pcm = (eight_bit.astype(np.int32) - SILENCE_8BIT) * 256

    # A letter is cut out of a continuous recording, so it starts and ends
    # part-way up a waveform - played as-is, each one opens and closes on a
    # step, and a step is a click. Tapering 5ms at each end costs nothing
    # audible on a 75ms blip and takes the clicks out.
    taper = min(FADE_SAMPLES, len(pcm) // 2)
    if taper:
        ramp = np.linspace(0.0, 1.0, taper, endpoint=False)
        pcm[:taper] = (pcm[:taper] * ramp).astype(np.int32)
        pcm[-taper:] = (pcm[-taper:] * ramp[::-1]).astype(np.int32)

    return np.clip(pcm, -32768, 32767).astype("<i2")


def _write_letter(path, pcm, rate):
    """One letter as a real .wav on disk - the only kind of audio source
    anything in this project hands to Arcade."""
    with wave.open(path, "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(2)       # 16-bit signed, see FADE_SAMPLES above
        target.setframerate(rate)
        target.writeframes(pcm.tobytes())


def pitch_folder(pitch):
    """generated_assets/voice/<pitch>/ - one folder per pitch rather than per
    character, so two characters given the same pitch share the files."""
    return os.path.join(VOICE_DIR, f"{pitch:.2f}")


def build_letters(pitch):
    """Write the 26 letters for one pitch, and say how many were actually
    written. Already-present files are left alone, so a second run of the
    game opens 26 files instead of synthesising them again - which is the
    whole reason these live under generated_assets/ and not in memory.

    Returns (folder, number_written), or (None, 0) if there is no library."""
    library = _library()
    if not library:
        return None, 0
    samples, rate = library
    folder = pitch_folder(pitch)
    os.makedirs(folder, exist_ok=True)

    written = 0
    for letter in LETTERS:
        path = os.path.join(folder, f"{letter}.wav")
        if os.path.isfile(path):
            continue
        _write_letter(path, _letter_pcm(samples, rate, letter, pitch), rate)
        written += 1
    return folder, written


class Voice:
    """One character's voice: the 26 letters at their pitch, each held as an
    arcade.Sound ready to fire.

    Loaded in memory rather than streamed, for the reason core/audio.py's
    SoundEffect gives: these are fractions of a second long, they are wanted
    the instant a letter appears rather than a moment later, and one has to
    be able to start before the last has finished - a word is several blips
    overlapping slightly, not a queue of them.

    Nothing is kept of a blip once it is playing. There is nothing to stop,
    pause or come back to, and a Voice that tried to keep track would be
    holding a few hundred finished players by the end of a conversation."""

    def __init__(self, pitch):
        self.pitch = float(pitch)
        self.sounds = {}
        self.silent = False
        self._load()

    def _load(self):
        folder, _ = build_letters(self.pitch)
        if folder is None:
            self.silent = True
            return
        try:
            for letter in LETTERS:
                self.sounds[letter] = arcade.Sound(
                    os.path.join(folder, f"{letter}.wav"), streaming=False)
        except Exception as no_sound:   # no device, no codec, bad file
            print(f"cannot load the {self.pitch:.2f} voice "
                  f"({no_sound}) - dialogue will be silent.")
            self.sounds.clear()
            self.silent = True

    @property
    def level(self):
        """As loud as the click under a menu answer, read fresh every blip so
        the Settings sliders still mean something. Mirroring the click rather
        than carrying a volume of its own is deliberate: both are short
        interface sounds heard over the same background track, and a voice
        with its own scale would be one more thing to keep in step."""
        return get_click_sound().level

    def blip(self, char):
        """Speak one character. Anything that is not a letter - a space, a
        comma, the full stop at the end - is silence in the library and is
        silence here too, so it is simply skipped rather than played as a
        75ms gap that would stall the line."""
        if self.silent or not char:
            return
        sound = self.sounds.get(char.upper())
        if sound is None:
            return
        try:
            sound.play(volume=self.level)
        except Exception:
            # One blip that will not play is not worth interrupting a
            # conversation for, and there are a great many of them - so it
            # is not worth a line of output each time either.
            self.silent = True


_VOICES = {}


def get_voice(which):
    """A Voice by character name ("shotei") or by raw pitch (1.25), built
    once per pitch per run.

    Memoised on the pitch rather than the name so the postman and a parent,
    both at 1.05, are one voice holding one set of sounds. Every scene that
    talks goes through here, which is what stops 26 files being reopened
    each time a conversation starts."""
    pitch = VOICES.get(which, which) if isinstance(which, str) else which
    try:
        pitch = round(float(pitch), 2)
    except (TypeError, ValueError):
        pitch = VOICES["postman"]
    if pitch not in _VOICES:
        _VOICES[pitch] = Voice(pitch)
    return _VOICES[pitch]
