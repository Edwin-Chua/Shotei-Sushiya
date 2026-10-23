"""Application navigation that preserves the active game session."""


def open_settings(scene):
    from game.screens.settings import SettingsScene

    scene.window.show_view(SettingsScene(scene.state, return_view=scene))


def open_guide(scene):
    from game.screens.guide import GuideScene

    scene.window.show_view(GuideScene(scene.state, return_view=scene))


def open_title(scene):
    from game.screens.title import TitleScene

    scene.window.show_view(TitleScene(scene.state))
