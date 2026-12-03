"""Пуля преследователя."""
import arcade
from game import config


class Bullet:
    def __init__(self, x, y, vx, vy):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = config.BULLET_LIFETIME
        self.alive = True

    def update(self, dt, world):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return
        T = config.TILE
        col = int(self.x // T)
        row = int(self.y // T)
        if world.is_solid(col, row):
            self.alive = False

    def hits_player(self, player_body):
        b = player_body
        dx = self.x - b.x
        dy = self.y - b.y
        r = config.BULLET_R + max(b.w, b.h) * 0.4
        return dx * dx + dy * dy < r * r

    def draw(self):
        arcade.draw_circle_filled(
            self.x, self.y, config.BULLET_R + 4,
            (config.BULLET_TRAIL[0], config.BULLET_TRAIL[1],
             config.BULLET_TRAIL[2], 90))
        arcade.draw_circle_filled(
            self.x, self.y, config.BULLET_R, config.BULLET_COLOR)
        arcade.draw_circle_filled(
            self.x, self.y, config.BULLET_R * 0.5, (255, 240, 200))