"""Common setup for interactive game locations.

Locations retain their input precedence, update timing, collisions and story.
The base owns session, controls, pause navigation and key-release bookkeeping;
it does not assume that every minigame allows walking or advances world time.
"""

from functools import partial

import arcade

from game.app import navigation
from game.app.session import GameState
from game.shared.pause.menu import PauseOverlay
from game.shared.player.controls import PlayerControls


class GameplayScene(arcade.View):
    """Shared infrastructure with scene-specific event routing."""

    def __init__(self, state: GameState = None):
        super().__init__()
        self.state = state if state is not None else GameState()
        self.controls = PlayerControls()
        self.elapsed = 0.0
        self.pause = PauseOverlay(
            self,
            on_settings=partial(navigation.open_settings, self),
            on_guide=partial(navigation.open_guide, self),
            on_quit=partial(navigation.open_title, self),
        )

    def on_key_release(self, key, modifiers):
        # Releases must reach controls even while a modal owns key presses.
        self.controls.on_key_release(key)
