"""Launch Shōtei Sushiya from the project root."""

import arcade

from game.app.window import GameWindow
from game.screens.title import TitleScene


def main():
    window = GameWindow()
    window.show_view(TitleScene())
    arcade.run()


if __name__ == "__main__":
    main()
