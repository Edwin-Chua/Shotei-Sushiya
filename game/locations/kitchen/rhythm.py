"""The beat clock behind the fried rice's toss.

One clock drives both the drums and the judging. It only moves on when the
game tells it to (advance), so pausing the game pauses the beat, and the
drums and the windows can never drift apart.

Pure Python, no arcade import.
"""

# How far off the beat a press may be: (seconds, stars), best first. Further
# off than the last window, a press is ignored.
WINDOWS = ((0.06, 3), (0.12, 2), (0.20, 1))


class BeatClock:
    """A count-in, then the beats to press on.

    Beats are numbered from 0 over the count-in and the toss beats together;
    toss beat i is beat count_in + i. The first beat falls `lead` seconds in,
    so its marker has time to slide across the screen first."""

    def __init__(self, bpm=100, count_in=4, beats=12, lead=1.2):
        self.interval = 60.0 / bpm
        self.count_in = count_in
        self.beats = beats
        self.lead = lead
        self.times = [lead + index * self.interval for index in range(count_in + beats)]
        self.time = 0.0
        self.sounded = 0                    # beats whose drum has been played
        self.results = [None] * beats       # each toss beat's value once judged: 3, 2, 1 or 0
        self.combo = 0
        self.max_combo = 0
        self._new_misses = []

    # -- the clock ----------------------------------------------------------------
    def advance(self, dt):
        self.time += dt

    def toss_time(self, index):
        return self.times[self.count_in + index]

    def beats_due(self):
        """The beats whose time has come since the last call, for playing
        their drums: [(beat number, True if it is a toss beat)]."""
        due = []
        while self.sounded < len(self.times) and self.times[self.sounded] <= self.time + 1e-9:
            due.append((self.sounded, self.sounded >= self.count_in))
            self.sounded += 1
        return due

    # -- judging ------------------------------------------------------------------
    def judge(self, at):
        """A press at clock time `at`: (toss beat, stars) for the nearest beat
        not judged yet, or None when no beat is near enough."""
        self._miss_before(at)
        reach = WINDOWS[-1][0] + 1e-9
        best = None
        for index, result in enumerate(self.results):
            off = abs(at - self.toss_time(index))
            if result is None and off <= reach and (best is None or off < best[1]):
                best = (index, off)
        if best is None:
            return None
        index, off = best
        stars = next(stars for limit, stars in WINDOWS if off <= limit + 1e-9)
        self._record(index, stars)
        return index, stars

    def missed(self):
        """The toss beats that went by unpressed since the last call. Each
        scores 0 and breaks the combo."""
        self._miss_before(self.time)
        gone, self._new_misses = self._new_misses, []
        return gone

    def _miss_before(self, now):
        for index, result in enumerate(self.results):
            if result is None and now > self.toss_time(index) + WINDOWS[-1][0] + 1e-9:
                self._record(index, 0)
                self._new_misses.append(index)

    def _record(self, index, value):
        self.results[index] = value
        self.combo = self.combo + 1 if value > 0 else 0
        self.max_combo = max(self.max_combo, self.combo)

    # -- how it went --------------------------------------------------------------
    @property
    def finished(self):
        return all(result is not None for result in self.results)

    @property
    def full_combo(self):
        return self.finished and all(result > 0 for result in self.results)
