"""Преследователь — физическое тело и отрисовка."""
import math
import os
import arcade
from game import config
from game.bullet import Bullet
from game.brain import ChaserBrain
from game import audio

_TEX_IDLE = None
_TEX_IDLE_F = None
_TEX_WALK = []
_TEX_WALK_F = []
_TEX_SHOOT = []
_TEX_SHOOT_F = []
_TEX_LOADED = False

def _load_chaser_tex():
    global _TEX_IDLE, _TEX_IDLE_F, _TEX_WALK, _TEX_WALK_F, _TEX_SHOOT, _TEX_SHOOT_F, _TEX_LOADED
    if _TEX_LOADED: return
    _TEX_LOADED = True

    base_game = os.path.dirname(os.path.abspath(__file__))
    base_root = os.path.dirname(base_game)

    def get_path(fname):
        p1 = os.path.join(base_root, config.ASSETS_DIR, fname)
        p2 = os.path.join(base_game, config.ASSETS_DIR, fname)
        if os.path.exists(p1): return p1
        if os.path.exists(p2): return p2
        return p1

    try:
        path_idle = get_path(config.CHASER_IDLE_FILE)
        _TEX_IDLE = arcade.load_texture(path_idle)
        _TEX_IDLE_F = _TEX_IDLE.flip_left_right()

        for fname in config.CHASER_WALK_FILES:
            p = get_path(fname)
            tex = arcade.load_texture(p)
            _TEX_WALK.append(tex)
            _TEX_WALK_F.append(tex.flip_left_right())

        for fname in config.CHASER_SHOOT_FILES:
            p = get_path(fname)
            tex = arcade.load_texture(p)
            _TEX_SHOOT.append(tex)
            _TEX_SHOOT_F.append(tex.flip_left_right())
    except Exception as e:
        print(f"\n[ОШИБКА] Спрайты робота: {e}\n")

class Chaser:
    def __init__(self, x, y, use_nn=False):
        self.x, self.y = x, y
        self.w, self.h = config.CHASER_W, config.CHASER_H
        self.facing = 1
        self.alive = True

        self.brain = ChaserBrain(use_nn=use_nn)

        self.path = []
        self.path_index = 0
        self.repath_timer = 0.0
        self.shoot_cooldown = 0.0
        self.shoot_timer = 0.0
        self.bullets = []
        self.walk_phase = 0.0
        self.world_ref = None
        self.last_pos = (x, y)
        self.stuck_timer = 0.0

        _load_chaser_tex()

    @property
    def left(self): return self.x - self.w / 2
    @property
    def right(self): return self.x + self.w / 2
    @property
    def bottom(self): return self.y - self.h / 2
    @property
    def top(self): return self.y + self.h / 2

    def kill(self): self.alive = False

    def respawn(self, x, y):
        self.x, self.y = x, y
        self.alive = True
        self.path = []
        self.path_index = 0
        self.bullets = []
        self.last_pos = (x, y)
        self.stuck_timer = 0.0

    def _has_line_of_sight(self, world, tx, ty):
        T = config.TILE
        x0, y0 = int(self.x // T), int(self.y // T)
        x1, y1 = int(tx // T), int(ty // T)
        start = (x0, y0)
        adx, ady = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = adx - ady
        for _ in range(120):
            if (x0, y0) == (x1, y1): return True
            if (x0, y0) != start and world.is_solid(x0, y0): return False
            e2 = 2 * err
            if e2 > -ady:
                err -= ady; x0 += sx
            if e2 < adx:
                err += adx; y0 += sy
        return False

    def _try_shoot(self, player):
        if self.shoot_cooldown > 0 or self.world_ref is None: return
        px, py = player.body.x, player.body.y
        dx, dy = px - self.x, py - self.y
        dist = math.hypot(dx, dy)
        if dist > config.BULLET_SIGHT_RANGE or dist < config.BULLET_MIN_RANGE: return
        if not self._has_line_of_sight(self.world_ref, px, py): return

        angle = math.atan2(dy, dx)
        vx = math.cos(angle) * config.BULLET_SPEED
        vy = math.sin(angle) * config.BULLET_SPEED
        self.bullets.append(Bullet(self.x, self.y, vx, vy))
        audio.play("shoot", volume=0.8)
        self.shoot_cooldown = config.BULLET_COOLDOWN
        self.shoot_timer = 0.3

    def update(self, dt, world, player):
        if not self.alive: return
        self.world_ref = world
        self.repath_timer -= dt
        self.shoot_cooldown = max(0, self.shoot_cooldown - dt)
        self.shoot_timer = max(0, self.shoot_timer - dt)

        if abs(self.x - self.last_pos[0]) < 2 and abs(self.y - self.last_pos[1]) < 2:
            self.stuck_timer += dt
        else:
            self.stuck_timer = 0.0
            self.last_pos = (self.x, self.y)

        dx_far = abs(player.body.x - self.x)

        # Телепортация за спину
        if self.stuck_timer > config.CHASER_STUCK_TIME or dx_far > config.CHASER_TELEPORT_DIST:
            T = config.TILE
            player_col = int(player.body.x // T)
            player_row = int(player.body.y // T)
            facing = getattr(player, 'facing', 1)
            target_col = player_col - 4 if facing == 1 else player_col + 4

            found = False
            for offset in range(0, 15):
                for c in (target_col - offset, target_col + offset):
                    for r in range(player_row - 3, player_row + 10):
                        if not world.is_solid(c, r) and r >= config.LAVA_ROW:
                            self.x = c * T + T / 2
                            self.y = r * T + T / 2
                            found = True
                            break
                    if found: break
                if found: break

            if found:
                self.path = []
                self.path_index = 0
                self.stuck_timer = 0.0
                self.last_pos = (self.x, self.y)
                return

        if self.repath_timer <= 0:
            self.repath_timer = config.CHASER_REPATH_INTERVAL
            self.path = self.brain.think(self.x, self.y, player.body.x, player.body.y, world)
            self.path_index = 1 if len(self.path) > 1 else 0

        if self.shoot_timer <= 0: self._try_shoot(player)

        # Движение
        if self.path_index < len(self.path):
            wp = self.path[self.path_index]
            T = config.TILE
            wx, wy = wp[0] * T + T / 2, wp[1] * T + T / 2
            dx, dy = wx - self.x, wy - self.y
            dist = math.hypot(dx, dy)

            if dist < 12:
                self.path_index += 1
            else:
                move_x = (dx / dist) * config.CHASER_SPEED * dt
                move_y = (dy / dist) * config.CHASER_SPEED * dt

                nx = self.x + move_x
                if not world.is_solid(int(nx // T), int(self.y // T)): self.x = nx
                ny = self.y + move_y
                if not world.is_solid(int(self.x // T), int(ny // T)): self.y = ny

                if abs(dx) > 1: self.facing = 1 if dx > 0 else -1

        if len(self.path) > 0: self.walk_phase += dt * 8
        else: self.walk_phase = 0

        for bullet in self.bullets: bullet.update(dt, world)
        self.bullets = [bb for bb in self.bullets if bb.alive]

    def bullets_hit_player(self, player):
        for bullet in self.bullets:
            if bullet.hits_player(player.body):
                bullet.alive = False
                return True
        return False

    def draw(self):
        if not self.alive: return
        tex = None
        if self.shoot_timer > 0 and len(_TEX_SHOOT) > 0:
            frames = len(_TEX_SHOOT)
            frame_idx = int((0.3 - self.shoot_timer) / 0.3 * frames) % frames
            if self.facing < 0 and len(_TEX_SHOOT_F) > frame_idx: tex = _TEX_SHOOT_F[frame_idx]
            elif len(_TEX_SHOOT) > frame_idx: tex = _TEX_SHOOT[frame_idx]
        elif len(self.path) > 0 and len(_TEX_WALK) > 0:
            frames = len(_TEX_WALK)
            frame_idx = int(self.walk_phase) % frames
            if self.facing < 0 and len(_TEX_WALK_F) > frame_idx: tex = _TEX_WALK_F[frame_idx]
            elif len(_TEX_WALK) > frame_idx: tex = _TEX_WALK[frame_idx]
        else:
            if self.facing < 0: tex = _TEX_IDLE_F
            else: tex = _TEX_IDLE

        if tex:
            w = config.CHASER_W * 1.5
            h = config.CHASER_H * 1.5
            rect = arcade.XYWH(self.x, self.y, w, h)
            arcade.draw_texture_rect(tex, rect=rect)
        else:
            self._draw_silhouette(self.x, self.y)

        for bullet in self.bullets: bullet.draw()

    def draw_debug(self):
        if not self.alive: return
        T = config.TILE
        if not self.brain.use_nn and len(self.path) > 1:
            for i in range(len(self.path) - 1):
                p1, p2 = self.path[i], self.path[i + 1]
                arcade.draw_line(p1[0]*T+T/2, p1[1]*T+T/2, p2[0]*T+T/2, p2[1]*T+T/2, arcade.color.GREEN, 3)
            arcade.draw_text("A* Path", self.x, self.y + 35, arcade.color.GREEN, 12, anchor_x="center", bold=True)

        if self.brain.use_nn and self.brain.nn_debug_patch is not None:
            cx, cy = int(self.x // T), int(self.y // T)
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    if self.brain.nn_debug_patch[0, dy + 3, dx + 3] == 1.0:
                        arcade.draw_lrbt_rectangle_outline((cx+dx)*T, (cx+dx)*T+T, (cy+dy)*T, (cy+dy)*T+T, (255, 100, 100), 1)
            arcade.draw_lrbt_rectangle_outline((cx-3)*T, (cx+4)*T, (cy-3)*T, (cy+4)*T, arcade.color.CYAN, 2)
            arcade.draw_text("NN Vision", self.x, self.y + 35, arcade.color.CYAN, 12, anchor_x="center", bold=True)

            if self.brain.nn_predicted_action is not None:
                from game.brain import DIRS
                dx, dy = DIRS[self.brain.nn_predicted_action]
                end_x, end_y = self.x + dx * 45, self.y + dy * 45
                arcade.draw_line(self.x, self.y, end_x, end_y, arcade.color.YELLOW, 4)
                arcade.draw_circle_filled(end_x, end_y, 6, arcade.color.YELLOW)

    def _draw_silhouette(self, x, y):
        c = config.CHASER_BODY
        c_dark = config.CHASER_BODY_DARK
        pack = config.CHASER_PACK
        swing = math.sin(self.walk_phase) * 5 if self.walk_phase else 0
        arcade.draw_lrbt_rectangle_filled(x - 7 + swing, x - 2 + swing, y - 17, y - 5, c)
        arcade.draw_lrbt_rectangle_filled(x + 2 - swing, x + 7 - swing, y - 17, y - 5, c)
        arcade.draw_lrbt_rectangle_filled(x - 8, x + 8, y - 3, y + 5, c_dark)
        arcade.draw_lrbt_rectangle_filled(x - 6, x + 6, y - 3, y + 5, c)
        arcade.draw_lrbt_rectangle_filled(x - 12, x - 7, y - 7, y + 3, pack)
        arcade.draw_circle_filled(x, y + 11, 8, c_dark)
        arcade.draw_circle_filled(x, y + 11, 7, c)
        eye_x = x + self.facing * 3
        arcade.draw_circle_filled(eye_x - 3, y + 11, 2, config.CHASER_EYE)
        arcade.draw_circle_filled(eye_x + 3, y + 11, 2, config.CHASER_EYE)