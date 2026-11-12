"""Render and exercise the About screen; run from the project root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arcade
from game.app.window import GameWindow
from game.app.session import GameState
from game.screens.title import TitleScene
from game.screens.about import AboutScene


def main():
    window = GameWindow()
    try:
        state = GameState()
        title = TitleScene(state)
        window.show_view(title)
        title.taken(title.ABOUT)
        scene = window.current_view
        assert isinstance(scene, AboutScene) and scene.state is state
        out = Path('generated_assets/about-preview')
        out.mkdir(parents=True, exist_ok=True)
        scene.on_draw()
        arcade.get_image().save(out / 'team-idle.png')
        for index in range(4):
            left, bottom, right, top = scene.card_rect(index)
            scene.on_mouse_motion((left + right) / 2, (bottom + top) / 2, 0, 0)
            assert scene.selected == index
            # A fixed point stays selected despite visual scaling.
            assert scene.card_at((left + right) / 2, top + 10) == index
            for _ in range(30):
                scene.on_update(1 / 60)
            scene.on_draw()
            arcade.get_image().save(out / f'team-{index}.png')
            assert scene.amounts[index] > 0.99
            for sprite in scene.portraits[index]:
                assert sprite.texture.image.getchannel('A').getextrema()[0] == 0
        arcade.get_image().save(out / 'team.png')
        scene.on_mouse_motion(50, 500, 0, 0)
        assert scene.selected is None
        scene.on_key_press(arcade.key.RIGHT, 0)
        assert scene.selected == 3
        scene.on_key_press(arcade.key.RIGHT, 0)
        assert scene.selected == 0
        scene.on_mouse_leave(0, 0)
        assert scene.selected is None
        scene.on_key_press(arcade.key.TAB, 0)
        assert scene.page == 0
        scene.on_draw()
        arcade.get_image().save(out / 'game.png')
        scene.on_mouse_press(1100, 890, arcade.MOUSE_BUTTON_LEFT, 0)
        assert scene.page == 1
        window.toggle_fullscreen()
        scene.on_draw()
        window.toggle_fullscreen()
        scene.on_draw()
        scene.on_key_press(arcade.key.ESCAPE, 0)
        assert isinstance(window.current_view, TitleScene)
        assert window.current_view.state is state
        print('PASS: title entry, four cards, hover exit, keyboard wrap, tabs, rendering, Back, shared state')
    finally:
        window.close()


if __name__ == '__main__':
    main()
