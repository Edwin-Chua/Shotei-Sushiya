"""Keys for showing the kitchen off in a demo.

F5 switches every effect off and on, for a before/after comparison.
F6 switches just the shaders (heat shimmer, glow, colour grade, blur).
F7 walks the player to the next station that is open and opens it.
F8 finishes the step being played with three stars, or skips the beat on
screen.
"""

import arcade

from game.locations.kitchen import layout


class Presenter:
    EFFECTS_KEY = arcade.key.F5
    SHADERS_KEY = arcade.key.F6
    JUMP_KEY = arcade.key.F7
    FINISH_KEY = arcade.key.F8

    def __init__(self, scene):
        self.scene = scene

    def on_key_press(self, key):
        """True if the key was one of the presenter's."""
        if key == self.EFFECTS_KEY:
            on = self.scene.fx.toggle()
            self.scene.show_toast("Effects: ON" if on else "Effects: OFF", 1.0)
            return True
        if key == self.SHADERS_KEY:
            post = self.scene.post
            post.enabled = not post.enabled
            if post.enabled and not post.active:
                self.scene.show_toast("Shaders unavailable on this computer", 1.6)
            else:
                self.scene.show_toast("Shaders: ON" if post.enabled else "Shaders: OFF", 1.0)
            return True
        if key == self.JUMP_KEY:
            self.jump_to_next_station()
            return True
        if key == self.FINISH_KEY:
            scene = self.scene
            if scene.panel is not None:
                scene.panel.force_perfect()
            elif scene.feast is not None and not scene.feast.done:
                scene.feast.skip()
            elif scene.scorecard is not None:
                scene.scorecard.skip()
            return True
        return False

    def jump_to_next_station(self):
        scene = self.scene
        if scene.panel is not None:
            return
        name = scene.next_station()
        if name is None:
            scene.show_toast("No station left to open")
            return
        scene.character.place_feet(*layout.STAND_SPOTS[name])
        scene.character.update_animation(0.0)
        scene.open_station(name)
