import math
import arcade
from game import config
from game import effects
from game import storage
from game import audio


class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.clouds = effects.CloudManager()
        self.cam_x = 0.0
        self.time_total = 0.0

        self.menu_state = "main"
        self.coins = storage.load_coins()
        self.shields = storage.load_shields()

        self.shield_cost = config.SHIELD_COST

        self.message = ""
        self.message_timer = 0.0

        self.main_options = ["ИГРАТЬ (A*)", "ИГРАТЬ (НЕЙРОСЕТЬ MLP)", "КУПИТЬ ЩИТ", "УПРАВЛЕНИЕ", "ВЫХОД"]
        self.selected_index = 0

    def start_game(self, ai_mode):
        from game.game import GameView
        game_view = GameView(ai_mode, shields_count=self.shields)
        self.window.show_view(game_view)

    def on_show_view(self):
        audio.play_music("menu")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.F11:
            self.window.set_fullscreen(not self.window.fullscreen)
            return
        if key == arcade.key.M:
            audio.toggle_mute()
            return

        if self.menu_state != "main":
            if key in (arcade.key.ESCAPE, arcade.key.ENTER, arcade.key.SPACE):
                self.menu_state = "main"
                audio.play("select")
            return

        if key == arcade.key.ESCAPE:
            arcade.close_window()
        elif key in (arcade.key.UP, arcade.key.W):
            self.selected_index = (self.selected_index - 1) % len(self.main_options)
            audio.play("move")
        elif key in (arcade.key.DOWN, arcade.key.S):
            self.selected_index = (self.selected_index + 1) % len(self.main_options)
            audio.play("move")
        elif key in (arcade.key.ENTER, arcade.key.SPACE):
            if self.selected_index == 0:
                audio.play("select")
                self.start_game("A*")
            elif self.selected_index == 1:
                audio.play("select")
                self.start_game("MLP")
            elif self.selected_index == 2:
                if self.coins >= self.shield_cost:
                    self.coins -= self.shield_cost
                    self.shields += 1
                    storage.save_coins(self.coins)
                    storage.save_shields(self.shields)
                    self.message, self.message_timer = "ЩИТ КУПЛЕН!", 2.0
                    audio.play("buy")
                else:
                    self.message, self.message_timer = "НЕДОСТАТОЧНО МОНЕТ!", 2.0
                    audio.play("error")
            elif self.selected_index == 3:
                audio.play("select")
                self.menu_state = "controls"
            elif self.selected_index == 4:
                arcade.close_window()

    def on_update(self, dt):
        self.time_total += dt
        self.cam_x += 20 * dt
        self.clouds.update(dt, self.cam_x)
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0: self.message = ""

    def on_draw(self):
        self.clear()
        w, h = self.window.width, self.window.height

        if not effects.draw_background(self.cam_x, w, h):
            steps = 30
            top, bot = config.SKY_TOP, config.SKY_BOT
            for i in range(steps):
                t = i / (steps - 1)
                c = (int(top[0] * (1 - t) + bot[0] * t),
                     int(top[1] * (1 - t) + bot[1] * t),
                     int(top[2] * (1 - t) + bot[2] * t))
                y1 = i * (h / steps)
                y2 = (i + 1) * (h / steps)
                arcade.draw_lrbt_rectangle_filled(0, w, y1, y2, c)

        self.clouds.draw(self.cam_x)
        arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (10, 15, 20, 190))

        panel_left = 50
        panel_right = 650
        panel_bottom = h - 650
        panel_top = h - 50

        arcade.draw_lrbt_rectangle_filled(panel_left, panel_right, panel_bottom, panel_top, (15, 20, 30, 220))
        arcade.draw_lrbt_rectangle_outline(panel_left, panel_right, panel_bottom, panel_top, (100, 150, 200, 150), 2)
        arcade.draw_lrbt_rectangle_filled(panel_left, panel_right, panel_top - 5, panel_top, (100, 150, 200))

        if self.menu_state == "main":
            self._draw_main_menu(panel_left, panel_top)
        elif self.menu_state == "controls":
            self._draw_controls(panel_left, panel_top)

        self._draw_footer(w, h)

    def _draw_main_menu(self, x_start, y_start):
        arcade.draw_text(
            "SKY RUNNER", x=x_start + 30, y=y_start - 80,
            color=arcade.color.WHITE, font_size=48, bold=True,
            font_name=("calibri", "arial", "sans-serif")
        )

        best = storage.load_highscore()
        arcade.draw_text(f"РЕКОРД: {best} М", x=x_start + 30, y=y_start - 120, color=(255, 215, 0), font_size=18,
                         bold=True)
        arcade.draw_text(f"МОНЕТЫ: {self.coins}", x=x_start + 30, y=y_start - 145, color=(255, 255, 150), font_size=18,
                         bold=True)

        arcade.draw_line(x_start + 30, y_start - 170, x_start + 550, y_start - 170, (100, 150, 200, 100), 2)

        start_y = y_start - 230
        for i, option in enumerate(self.main_options):
            is_selected = (i == self.selected_index)

            if i == 2:
                text = f"КУПИТЬ ЩИТ ({self.shield_cost} МОНЕТ) [У ВАС: {self.shields}]"
                color = arcade.color.WHITE if is_selected else (130, 130, 140)
            else:
                text = option
                color = arcade.color.WHITE if is_selected else (130, 130, 140)

            size = 24 if is_selected else 18

            if is_selected:
                pulse = abs(math.sin(self.time_total * 5)) * 5
                arcade.draw_text(">", x=x_start + 20 - pulse, y=start_y - (i * 45),
                                 color=arcade.color.CYAN, font_size=24, bold=True)

            arcade.draw_text(
                text, x=x_start + 45, y=start_y - (i * 45),
                color=color, font_size=size,
                font_name=("calibri", "arial", "sans-serif"), bold=is_selected
            )

        if self.message:
            msg_color = (255, 80, 80) if "НЕДОСТАТОЧНО" in self.message else (100, 255, 100)
            arcade.draw_text(
                self.message,
                x=x_start + 30, y=start_y - 260,
                color=msg_color, font_size=20, bold=True
            )

    def _draw_controls(self, x_start, y_start):
        arcade.draw_text(
            "УПРАВЛЕНИЕ", x=x_start + 30, y=y_start - 80,
            color=arcade.color.CYAN, font_size=36, bold=True,
            font_name=("calibri", "arial", "sans-serif")
        )

        controls = [
            ("A / D", "Движение влево / вправо"),
            ("ПРОБЕЛ", "Прыжок"),
            ("SHIFT", "Рывок (Dash)"),
            ("W", "Схватиться за трос крана"),
            ("A / D (на тросе)", "Раскачиваться"),
            ("R", "Перезапустить уровень"),
            ("M", "Включить / выключить звук и музыку"),
            ("ESC", "Выйти в меню / Закрыть игру")
        ]

        start_y = y_start - 160
        for i, (key, desc) in enumerate(controls):
            arcade.draw_lrbt_rectangle_filled(x_start + 30, x_start + 180, start_y - (i * 45) - 5,
                                              start_y - (i * 45) + 20, (40, 50, 70))
            arcade.draw_text(key, x=x_start + 35, y=start_y - (i * 45), color=arcade.color.WHITE, font_size=16,
                             bold=True)
            arcade.draw_text(desc, x=x_start + 200, y=start_y - (i * 45), color=(200, 200, 200), font_size=16)

        arcade.draw_text("Нажмите ESC или ENTER, чтобы вернуться", x=x_start + 30, y=y_start - 520,
                         color=(150, 150, 150), font_size=14)

    def _draw_footer(self, w, h):
        arcade.draw_text("W/S — Навигация   |   ENTER — Выбрать   |   F11 — Полный экран", x=50, y=30,
                         color=(120, 130, 150), font_size=14)
        arcade.draw_text("v1.0 | Arcade & PyTorch", x=w - 50, y=30, color=(80, 90, 110), font_size=14, anchor_x="right")