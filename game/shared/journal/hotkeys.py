"""The journal shortcuts for any location: M opens the map, Tab/I the ingredient
checklist. The same popups as Scene 1 (documents.py); a scene holds one Journal
and offers it input first, so an open document is modal.

    self.journal = Journal(self, travel=True)
    on_key_press:    if self.journal.on_key_press(key): return
    on_mouse_motion: if self.journal.on_mouse_motion(x, y): return
    on_mouse_press:  if self.journal.on_mouse_press(x, y, button): return
    on_update:       if self.journal.active: self.journal.update(dt); ...; return
    on_draw:         self.journal.draw()      (above the scene, under pause)

With `travel=True` the map is a travel map: click an island (or A/D + Enter),
confirm "Sail to ...?", and the sailing cutscene takes the player there.
"""

import arcade

from game.shared.audio import get_click_sound
from game.shared.dialogue.box import DialogueBox
from game.shared.journal.documents import MAP, MENU, DocumentPopup

CLOSE_KEYS = (arcade.key.E, arcade.key.ENTER, arcade.key.RETURN)
MAP_KEYS = (arcade.key.M,)
CHECKLIST_KEYS = (arcade.key.TAB, arcade.key.I)
SAIL, STAY = "Set sail", "Not yet"


class Journal:
    def __init__(self, scene, travel=False):
        self.scene = scene
        self.travel = travel
        self.document = None
        self.confirm = None          # the "Sail to ...?" question
        self._destination = None

    @property
    def active(self):
        return self.document is not None or self.confirm is not None

    def open(self, kind):
        controls = getattr(self.scene, "controls", None)
        if controls is not None:
            controls.clear()
        get_click_sound().play()
        on_travel = None
        if kind == MAP and self.travel:
            on_travel = self._picked
            from game.app.travel import ISLANDS, warm_up
            here = getattr(self.scene.state, "island", "home")
            for key in ISLANDS:          # start loading while the player decides
                if key != here:
                    warm_up(key)
        self.document = DocumentPopup(kind, self.scene.state, on_travel=on_travel)

    def close(self):
        self.document = None
        self.confirm = None
        controls = getattr(self.scene, "controls", None)
        if controls is not None:
            controls.clear()

    # -- travel -----------------------------------------------------------------
    def _picked(self, key):
        from game.app.travel import ISLANDS
        self.document = None
        self._destination = key
        self.confirm = DialogueBox(f"Sail to {ISLANDS[key].name}?", [SAIL, STAY],
                                   self._confirmed)

    def _confirmed(self, label):
        self.close()
        if label == SAIL:
            from game.app.travel import travel_to
            travel_to(self.scene, self._destination)

    # -- input ----------------------------------------------------------------
    def on_key_press(self, key):
        """True if the key was used (an open document takes every key)."""
        if self.confirm is not None:
            if key == arcade.key.E:          # E picks too, as elsewhere on the islands
                self.confirm.choose(self.confirm.picked)
            else:
                self.confirm.on_key_press(key)
            return True
        document = self.document
        if document is None:
            state = self.scene.state
            if key in MAP_KEYS and state.has_map:
                self.open(MAP)
                return True
            if key in CHECKLIST_KEYS and state.has_menu:
                self.open(MENU)
                return True
            return False
        if document.on_key_press(key):           # travel map: pick an island
            return True
        reopen = MAP_KEYS if document.kind == MAP else CHECKLIST_KEYS
        if key == arcade.key.ESCAPE or (document.can_dismiss and
                                        (key in CLOSE_KEYS or key in reopen)):
            self.close()
        return True

    def on_mouse_motion(self, x, y):
        if self.confirm is not None:
            self.confirm.on_mouse_motion(x, y)
            return True
        if self.document is None:
            return False
        self.document.on_mouse_motion(x, y)
        return True

    def on_mouse_press(self, x, y, button):
        if self.confirm is not None:
            self.confirm.on_mouse_press(x, y, button)
            return True
        document = self.document
        if document is None:
            return False
        if document.on_mouse_press(x, y, button):
            return True
        if button == arcade.MOUSE_BUTTON_RIGHT:
            self.close()
        elif not document.travel and document.can_dismiss:
            self.close()          # a click on the sea does not close the travel map
        return True

    # -- frame ----------------------------------------------------------------
    def update(self, dt):
        if self.document is not None:
            self.document.update(dt)
        if self.confirm is not None:
            self.confirm.update(dt)

    def draw(self):
        if self.document is not None:
            self.document.draw()
        if self.confirm is not None:
            self.confirm.draw()
