"""Частицы."""
import random
import math
import arcade
from game import config

class Particles:
    def __init__(self):
        self.list = []

    def _add(self, x, y, vx, vy, life, size, color):
        self.list.append({
            "x": x, "y": y, "vx": vx, "vy": vy,
            "life": life, "max": life,
            "size": size, "color": color
        })

    def dust(self, x, y, n=3):
        """Обычная пыль (для прыжков)."""
        for _ in range(n):
            self._add(
                x + random.uniform(-5, 5),
                y + random.uniform(-2, 2),
                random.uniform(-50, 50),
                random.uniform(20, 80),
                0.4,
                random.uniform(3, 6),
                (200, 190, 180, 180)
            )

    def run_dust(self, x, y, facing):
        """Пыль из-под ног при беге (летит назад)."""
        if random.random() < 0.4: # Не спавним каждый кадр, чтобы не перегружать
            vx = -facing * random.uniform(20, 60)
            vy = random.uniform(10, 30)
            self._add(
                x, y,
                vx, vy,
                0.3,
                random.uniform(2, 5),
                (150, 160, 170, 150) # Серо-голубоватая пыль
            )

    def dash_trail(self, x, y, facing):
        """Светящийся шлейф при рывке."""
        # Спавним несколько частиц за кадр для плотного шлейфа
        for _ in range(2):
            vx = -facing * random.uniform(100, 300)
            vy = random.uniform(-30, 30)
            self._add(
                x, y + random.uniform(-10, 10),
                vx, vy,
                0.25,
                random.uniform(4, 8),
                (100, 200, 255, 200) # Неоново-голубой
            )

    def burst(self, x, y, n=12):
        """Взрыв (смерть, отскок)."""
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(80, 250)
            self._add(
                x, y,
                math.cos(a) * sp, math.sin(a) * sp,
                0.5,
                random.uniform(3, 6),
                (255, 100, 80, 200)
            )

    def update(self, dt):
        alive = []
        for p in self.list:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] -= 300 * dt # Гравитация для частиц
            p["life"] -= dt
            if p["life"] > 0:
                alive.append(p)
        self.list = alive

    def draw(self):
        for p in self.list:
            t = p["life"] / p["max"]
            c = p["color"]
            alpha = int(c[3] * t)
            # Плавно уменьшаем размер частицы к концу жизни
            size = p["size"] * (0.5 + t * 0.5)
            arcade.draw_circle_filled(
                p["x"], p["y"], size,
                (c[0], c[1], c[2], alpha)
            )