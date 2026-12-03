
import arcade
from game import config
from game.menu import MenuView

def main():
    window = arcade.Window(config.SCREEN_W, config.SCREEN_H, "Sky Runner")
    menu_view = MenuView()
    window.show_view(menu_view)
    arcade.run()

if __name__ == "__main__":
    main()