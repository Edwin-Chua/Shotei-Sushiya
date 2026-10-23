"""
Frame animation: a clip, a set of clips per action, and frame-rate independent
playback.

Small and deliberately unopinionated, so it can drive the farm's poultry now
and anything else with frames later. It knows nothing about walking, pens or
collision - a caller says which action is playing and hands it a delta time.

TIMING
------
Advanced by elapsed seconds, never by frame count, so a clip runs at the same
speed whether the game is managing 60fps or 20. A long stall advances several
frames at once rather than slowing the animation down.

MIRRORING
---------
Art often exists facing one way only. A clip can be asked for its mirrored
form, which is generated once with Pillow into generated_assets/ and cached -
the whole canvas is flipped, not the drawing's bounding box, which is why the
slicer centres each frame's feet: flipping a canvas whose anchor sits off
centre would shift the sprite sideways every time it turned round.
"""

import os

import arcade
from PIL import Image

from game.app.constants import GENERATED_DIR

# path -> texture, and (path, mirrored) -> texture. Frames are shared by every
# animal of a kind, so a flock of four hens loads one set of images.
_TEXTURES = {}


def load_texture(path, mirror=False):
    """One frame, cached. None if the file is missing."""
    key = (path, mirror)
    if key in _TEXTURES:
        return _TEXTURES[key]
    if not os.path.isfile(path):
        return None
    if not mirror:
        _TEXTURES[key] = arcade.load_texture(path)
        return _TEXTURES[key]
    # Flip the whole canvas, preserving the frame's size and its anchor.
    image = Image.open(path).convert("RGBA").transpose(Image.FLIP_LEFT_RIGHT)
    label = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(GENERATED_DIR, f"{label}_mirror.png")
    image.save(out)
    _TEXTURES[key] = arcade.load_texture(out)
    return _TEXTURES[key]


def load_frames(folder, prefix=None, mirror=False):
    """Every frame in a folder, in name order, as textures.

    `prefix` filters by file name, which is how the walk folder holds both
    directions: walk_left_0.png and walk_right_0.png side by side."""
    if not os.path.isdir(folder):
        return []
    names = sorted(name for name in os.listdir(folder)
                   if name.lower().endswith(".png")
                   and (prefix is None or name.startswith(prefix)))
    frames = [load_texture(os.path.join(folder, name), mirror)
              for name in names]
    return [frame for frame in frames if frame is not None]


class Clip:
    """One looping or one-shot run of frames at a fixed rate."""

    def __init__(self, frames, seconds_per_frame, loop=True):
        self.frames = list(frames)
        self.seconds_per_frame = float(seconds_per_frame)
        self.loop = loop
        self.index = 0
        self.elapsed = 0.0
        self.finished = not self.frames

    def __bool__(self):
        return bool(self.frames)

    def __len__(self):
        return len(self.frames)

    @property
    def duration(self):
        return len(self.frames) * self.seconds_per_frame

    @property
    def texture(self):
        if not self.frames:
            return None
        return self.frames[min(self.index, len(self.frames) - 1)]

    def reset(self):
        self.index = 0
        self.elapsed = 0.0
        self.finished = not self.frames

    def advance(self, dt):
        """Move the clip on by `dt` seconds. Returns True once a one-shot clip
        has played its last frame.

        Frames are stepped in a loop rather than by one, so a dropped frame or
        a debugger pause does not leave the animation trailing behind."""
        if not self.frames or self.finished:
            return self.finished
        self.elapsed += dt
        while self.elapsed >= self.seconds_per_frame:
            self.elapsed -= self.seconds_per_frame
            self.index += 1
            if self.index >= len(self.frames):
                if self.loop:
                    self.index = 0
                else:
                    self.index = len(self.frames) - 1
                    self.finished = True
                    break
        return self.finished


class ActionSet:
    """The clips one kind of animal has, by action and facing.

    Built from a folder laid out as <root>/<action>/<action>_<facing>_<n>.png.
    An action with frames for one facing only is mirrored for the other, so a
    caller can always ask for either direction and get something sensible."""

    FACINGS = ("right", "left")

    def __init__(self, root, timings, missing=None):
        self.root = root
        self.timings = dict(timings)
        self.report = [] if missing is None else missing
        self._clips = {}           # (action, facing) -> list of frames
        self._loaded = {}
        for action in self.timings:
            self._load_action(action)

    def _load_action(self, action):
        folder = os.path.join(self.root, action)
        if not os.path.isdir(folder):
            self.report.append(f"{self.root}: no '{action}' folder")
            return
        found = {}
        for facing in self.FACINGS:
            frames = load_frames(folder, prefix=f"{action}_{facing}_")
            if frames:
                found[facing] = frames
        if not found:
            # Fall back to whatever PNGs are there, whatever they are called.
            loose = load_frames(folder)
            if loose:
                found["right"] = loose
            else:
                self.report.append(f"{folder}: no frames")
                return
        for facing in self.FACINGS:
            if facing in found:
                self._clips[(action, facing)] = found[facing]
                continue
            # Mirror the one we do have.
            other = "left" if facing == "right" else "right"
            source_folder = folder
            frames = load_frames(source_folder, prefix=f"{action}_{other}_",
                                 mirror=True)
            if not frames:
                frames = load_frames(source_folder, mirror=True)
            if frames:
                self._clips[(action, facing)] = frames
                self.report.append(
                    f"{folder}: no '{facing}' frames, mirrored '{other}'")
            else:
                self.report.append(f"{folder}: cannot provide '{facing}'")

    def has(self, action):
        return any((action, facing) in self._clips for facing in self.FACINGS)

    @property
    def actions(self):
        return sorted({action for action, _ in self._clips})

    def clip(self, action, facing, loop=True):
        """A fresh Clip for an action and facing, or None if there is none."""
        frames = self._clips.get((action, facing))
        if not frames:
            return None
        return Clip(frames, self.timings.get(action, 0.15), loop=loop)

    def frame_size(self):
        """(width, height) of the first frame found, for scaling."""
        for frames in self._clips.values():
            if frames:
                return (frames[0].width, frames[0].height)
        return (0, 0)
