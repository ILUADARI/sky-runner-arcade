"""Отрисовка интерфейса (HUD и экраны)."""
import math
import arcade
from game import config
from game import storage


def draw_hud(w, h, player, chaser, shields_count, dist_tiles):
    arcade.draw_lrbt_rectangle_filled(0, w, h - 30, h, (0, 0, 0, 110))
    arcade.draw_text(
        "A/D — бег   ПРОБЕЛ — прыжок   W у троса — схватиться   SHIFT — рывок   R — карта   F1 — отладка   ESC — меню",
        15, h - 22, (240, 240, 240), 12)

    if player.on_rope:
        arcade.draw_text("A/D — раскачаться   ПРОБЕЛ — отпустить", w / 2, 100, (255, 240, 130), 18, anchor_x="center",
                         bold=True)

    wall = player.on_wall
    if wall and not player.body.on_ground and not player.on_rope:
        hint = ("держи D — лезть вверх" if wall == "right" else "держи A — лезть вверх")
        arcade.draw_text(hint, w / 2, 100, (255, 240, 130), 18, anchor_x="center", bold=True)

    if player.dash_cooldown > 0:
        arcade.draw_lrbt_rectangle_filled(15, 75, 50, 60, (50, 50, 60))
        k = 1 - player.dash_cooldown / config.DASH_COOLDOWN
        arcade.draw_lrbt_rectangle_filled(15, 15 + 60 * k, 50, 60, (100, 200, 255))
    else:
        arcade.draw_lrbt_rectangle_filled(15, 75, 50, 60, (100, 200, 255))

    if shields_count > 0:
        arcade.draw_text(f"ЩИТЫ: {shields_count}", 15, 120, (100, 255, 100), 14, bold=True)
    else:
        arcade.draw_text("ЩИТОВ НЕТ", 15, 120, (255, 80, 80), 14)

    if chaser is None:
        arcade.draw_text("ПРЕСЛЕДОВАТЕЛЬ ЖДЁТ...", 15, 90, (255, 180, 100), 14, bold=True)
    elif not chaser.alive:
        arcade.draw_text("ПРЕСЛЕДОВАТЕЛЬ УНИЧТОЖЕН", 15, 90, (180, 180, 180), 14)
    else:
        mode_str = "[НЕЙРОСЕТЬ]" if chaser.brain.use_nn else "[A*]"
        color = (100, 255, 100) if chaser.brain.use_nn else (255, 80, 80)
        arcade.draw_text(f"ПРЕСЛЕДОВАТЕЛЬ АКТИВЕН {mode_str}", 15, 90, color, 14, bold=True)

    arcade.draw_text(f"{dist_tiles} м", w - 90, h - 22, (240, 240, 240), 16, bold=True)


def draw_overlay(w, h, dist_tiles, chaser):
    arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (0, 0, 0, 200))
    arcade.draw_text("ТЕБЯ ПОЙМАЛИ", w / 2, h / 2 + 120, (255, 240, 240), 48, anchor_x="center", bold=True)
    arcade.draw_text(f"Дистанция: {dist_tiles} м", w / 2, h / 2 + 70, (255, 220, 220), 22, anchor_x="center")

    best = storage.load_highscore()
    arcade.draw_text(f"Рекорд: {best} м", w / 2, h / 2 + 40, (255, 255, 150), 20, anchor_x="center")
    arcade.draw_text(f"Заработано монет: {dist_tiles}", w / 2, h / 2 + 10, (255, 215, 0), 20, anchor_x="center")

    if chaser is not None and chaser.brain.stats_calls > 0:
        avg_time = (chaser.brain.stats_time / chaser.brain.stats_calls) * 1000
        avg_len = chaser.brain.stats_path_len / chaser.brain.stats_calls
        ai_name = "Нейросеть MLP" if chaser.brain.use_nn else "Классический A*"

        box_w = 400
        box_x = w / 2 - box_w / 2
        box_y = h / 2 - 120
        arcade.draw_lrbt_rectangle_filled(box_x, box_x + box_w, box_y, box_y + 100, (20, 30, 45, 200))
        arcade.draw_lrbt_rectangle_outline(box_x, box_x + box_w, box_y, box_y + 100, (100, 150, 200), 2)

        arcade.draw_text("СТАТИСТИКА ИИ", w / 2, box_y + 80, (150, 200, 255), 16, anchor_x="center", bold=True)
        arcade.draw_text(f"Алгоритм: {ai_name}", w / 2, box_y + 50, (255, 255, 255), 18, anchor_x="center")
        arcade.draw_text(f"Ср. время: {avg_time:.2f} мс", w / 2, box_y + 25, (255, 255, 255), 16, anchor_x="center")
        arcade.draw_text(f"Ср. длина пути: {avg_len:.1f} клеток", w / 2, box_y, (255, 255, 255), 16, anchor_x="center")

    arcade.draw_text("ПРОБЕЛ — заново, ESC — меню", w / 2, h / 2 - 180, (230, 220, 230), 20, anchor_x="center")


def draw_shield_prompt(w, h, shields_count, time_total):
    arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (0, 0, 0, 150))
    box_w, box_h = 500, 250
    left, right = w / 2 - box_w / 2, w / 2 + box_w / 2
    bottom, top = h / 2 - box_h / 2, h / 2 + box_h / 2

    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (20, 30, 45, 240))
    arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (255, 215, 0), 3)

    arcade.draw_text("ВЫ УПАЛИ!", w / 2, top - 50, (255, 80, 80), 28, anchor_x="center", bold=True)
    arcade.draw_text(f"У вас есть щиты: {shields_count}", w / 2, top - 90, (255, 255, 255), 20, anchor_x="center")

    pulse = abs(math.sin(time_total * 5))
    color_y = (100, 255, 100) if pulse > 0.5 else (150, 255, 150)

    arcade.draw_text("Использовать щит и продолжить?", w / 2, h / 2, (200, 200, 200), 22, anchor_x="center")
    arcade.draw_text("[Y] - ДА", w / 2 - 100, bottom + 50, color_y, 24, anchor_x="center", bold=True)
    arcade.draw_text("[N] - НЕТ", w / 2 + 100, bottom + 50, (255, 150, 150), 24, anchor_x="center", bold=True)