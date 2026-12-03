"""Игрок."""
import math
import arcade
from game import config
from game.physics import Body, solids_in_rect, overlaps, wall_ahead
import os

_PLAYER_TEX = {}
_PLAYER_LOADED = False


def _load_player_tex():
    global _PLAYER_LOADED
    if _PLAYER_LOADED:
        return
    _PLAYER_LOADED = True
    base_game = os.path.dirname(os.path.abspath(__file__))
    base_root = os.path.dirname(base_game)

    def load_one(fname):
        for base in (base_root, base_game):
            p = os.path.join(base, config.ASSETS_DIR, fname)
            if os.path.exists(p):
                try:
                    t = arcade.load_texture(p)
                    return (t, t.flip_left_right())
                except Exception as e:
                    print(f"[ОШИБКА] Спрайт игрока {fname}: {e}")
                    return None
        return None

    for key, files in config.PLAYER_SPRITES.items():
        frames = [f for f in (load_one(n) for n in files) if f]
        if frames:
            _PLAYER_TEX[key] = frames

class Player:
    def __init__(self, x, y):
        self.body = Body(x, y, config.PLAYER_W, config.PLAYER_H)
        self.jumps_used = 0
        self.max_jumps = 1
        self.facing = 1
        self.walk_phase = 0.0

        self.coyote_timer = 0.0
        self.buffer_timer = 0.0
        self.jump_held = False

        self.on_wall = None
        self.wall_sliding = False
        self.wall_climbing = False
        self.wall_coyote = 0.0

        self.dash_timer = 0.0
        self.dash_cooldown = 0.0
        self.dash_dir = 0

        self.on_rope = False
        self.rope = None
        self.rope_length = 0.0
        self.rope_angle = 0.0
        self.rope_omega = 0.0

        self._keys_ref = set()

    def move_left(self, dt, on_ground):
        if self.on_rope: return
        self._apply_horizontal(-config.PLAYER_SPEED, dt, on_ground)
        self.facing = -1

    def move_right(self, dt, on_ground):
        if self.on_rope: return
        self._apply_horizontal(config.PLAYER_SPEED, dt, on_ground)
        self.facing = 1

    def stop(self, dt, on_ground):
        if self.on_rope: return
        self._apply_horizontal(0, dt, on_ground)

    def _apply_horizontal(self, target, dt, on_ground):
        if self.dash_timer > 0 or self.wall_climbing: return
        b = self.body
        accel = config.GROUND_ACCEL if on_ground else config.AIR_ACCEL
        if target == 0:
            if b.vx > 0: b.vx = max(0, b.vx - config.GROUND_FRICTION * dt)
            elif b.vx < 0: b.vx = min(0, b.vx + config.GROUND_FRICTION * dt)
        else:
            diff = target - b.vx
            if abs(diff) < accel * dt: b.vx = target
            else: b.vx += accel * dt if diff > 0 else -accel * dt

    def press_jump(self):
        self.buffer_timer = config.JUMP_BUFFER
        self.jump_held = True

    def release_jump(self):
        self.jump_held = False
        if self.body.vy > 0 and not self.on_rope:
            self.body.vy *= config.JUMP_CUT

    def _release_rope(self):
        b = self.body
        vx_t = self.rope_length * self.rope_omega * math.cos(self.rope_angle)
        vy_t = self.rope_length * self.rope_omega * math.sin(self.rope_angle)
        vx_t *= config.ROPE_RELEASE_BOOST
        vy_t *= config.ROPE_RELEASE_BOOST
        vy_t += 200
        b.vx = vx_t
        b.vy = vy_t
        self.on_rope = False
        self.rope = None
        self.jumps_used = 1

    def _try_jump(self):
        b = self.body
        if self.on_rope:
            if self.buffer_timer > 0:
                self._release_rope()
                self.buffer_timer = 0
                return "rope_release"
            return None

        if self.buffer_timer <= 0: return None

        if b.on_ground or self.coyote_timer > 0:
            b.vy = config.PLAYER_JUMP
            b.on_ground = False
            self.coyote_timer = 0
            self.buffer_timer = 0
            self.jumps_used = 1
            self.wall_climbing = False
            return "jump"

        if self.on_wall or self.wall_coyote > 0:
            direction = self.on_wall or ("left" if self.facing > 0 else "right")
            side = 1 if direction == "left" else -1
            b.vy = config.WALL_JUMP_UP
            b.vx = side * config.WALL_JUMP_SIDE
            self.facing = side
            self.wall_coyote = 0
            self.buffer_timer = 0
            self.jumps_used = 1
            self.wall_climbing = False
            return "wall"

        return None

    def press_dash(self):
        if self.dash_cooldown > 0 or self.dash_timer > 0 or self.on_rope: return None
        if self.body.vx == 0: self.dash_dir = self.facing
        else: self.dash_dir = 1 if self.body.vx > 0 else -1
        self.dash_timer = config.DASH_TIME
        self.dash_cooldown = config.DASH_COOLDOWN
        self.body.vx = self.dash_dir * config.DASH_SPEED
        self.body.vy = 0
        return "dash"

    def check_rope_grab(self, cranes, pressed_w):
        if self.on_rope or not pressed_w or self.body.on_ground: return
        b = self.body
        for c in cranes:
            ax, ay = c["anchor_x"], c["anchor_y"]
            cable_bottom_y = ay - c["cable_len"]
            px, py = b.x, b.y
            clamp_y = max(cable_bottom_y, min(ay, py))
            dx, dy = px - ax, py - clamp_y
            if dx * dx + dy * dy <= config.ROPE_GRAB_RADIUS ** 2:
                self.on_rope = True
                self.rope = c
                self.rope_length = math.hypot(px - ax, py - ay)
                if self.rope_length < 10: self.rope_length = 10
                self.rope_angle = math.atan2(px - ax, ay - py)
                if self.rope_length > 0:
                    tang_x = math.cos(self.rope_angle)
                    tang_y = math.sin(self.rope_angle)
                    self.rope_omega = (b.vx * tang_x + b.vy * tang_y) / self.rope_length
                else: self.rope_omega = 0
                b.vx = 0
                b.vy = 0
                return

    def _update_rope(self, dt):
        if not self.on_rope or not self.rope: return
        ax, ay = self.rope["anchor_x"], self.rope["anchor_y"]
        g = abs(config.GRAVITY)
        alpha = -(g / max(self.rope_length, 1)) * math.sin(self.rope_angle)
        if arcade.key.A in self._keys_ref or arcade.key.LEFT in self._keys_ref: alpha -= config.ROPE_PUMP_ACCEL
        if arcade.key.D in self._keys_ref or arcade.key.RIGHT in self._keys_ref: alpha += config.ROPE_PUMP_ACCEL
        self.rope_omega += alpha * dt
        self.rope_omega *= (1 - config.ROPE_DAMPING * dt)
        self.rope_angle += self.rope_omega * dt
        b = self.body
        b.x = ax + self.rope_length * math.sin(self.rope_angle)
        b.y = ay - self.rope_length * math.cos(self.rope_angle)
        b.vx = 0
        b.vy = 0

    def update(self, dt, world):
        b = self.body
        self.coyote_timer = max(0.0, self.coyote_timer - dt)
        self.buffer_timer = max(0.0, self.buffer_timer - dt)
        self.wall_coyote = max(0.0, self.wall_coyote - dt)
        self.dash_timer = max(0.0, self.dash_timer - dt)
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        self.wall_climbing = False

        if self.on_rope:
            self._update_rope(dt)
            for s in solids_in_rect(world, b.left, b.bottom, b.right, b.top):
                if overlaps((b.left, b.bottom, b.right, b.top), s):
                    self.on_rope = False
                    self.rope = None
                    break
            return self._try_jump()

        if self.dash_timer > 0:
            b.vx = self.dash_dir * config.DASH_SPEED
            b.vy = 0
            self.on_wall = None
            self.wall_sliding = False
        else:
            wall = wall_ahead(world, b.left, b.bottom, b.right, b.top)
            self.on_wall = wall
            if wall and not b.on_ground:
                pressing = False
                if wall == "left":
                    pressing = (arcade.key.A in self._keys_ref or arcade.key.LEFT in self._keys_ref)
                elif wall == "right":
                    pressing = (arcade.key.D in self._keys_ref or arcade.key.RIGHT in self._keys_ref)
                if pressing:
                    b.vy = config.WALL_CLIMB_SPEED
                    self.wall_sliding = False
                    self.wall_climbing = True
                    self.wall_coyote = 0.15
                    self.jumps_used = 1
                elif b.vy < 0:
                    b.vy = config.WALL_SLIDE_SPEED
                    self.wall_sliding = True
                    self.wall_coyote = 0.15
                else: self.wall_sliding = False
            else: self.wall_sliding = False
            if not self.wall_climbing:
                b.vy += config.GRAVITY * dt
                if b.vy < config.MAX_FALL: b.vy = config.MAX_FALL

        b.x += b.vx * dt
        for s in solids_in_rect(world, b.left, b.bottom, b.right, b.top):
            if overlaps((b.left, b.bottom, b.right, b.top), s):
                if b.vx > 0:
                    b.x = s[0] - b.w / 2
                    b.vx = 0
                elif b.vx < 0:
                    b.x = s[2] + b.w / 2
                    b.vx = 0

        b.y += b.vy * dt
        was_ground = b.on_ground
        b.on_ground = False
        for s in solids_in_rect(world, b.left, b.bottom, b.right, b.top):
            if overlaps((b.left, b.bottom, b.right, b.top), s):
                if b.vy <= 0:
                    b.y = s[3] + b.h / 2
                    b.vy = 0
                    b.on_ground = True
                elif b.vy > 0:
                    b.y = s[1] - b.h / 2
                    b.vy = 0

        if was_ground and not b.on_ground and self.dash_timer <= 0:
            self.coyote_timer = config.COYOTE_TIME

        if b.on_ground:
            self.jumps_used = 0
            self.coyote_timer = config.COYOTE_TIME
            self.wall_coyote = 0
            self.wall_climbing = False

        result = self._try_jump()

        if abs(b.vx) > 10 and b.on_ground:
            self.walk_phase += dt * (abs(b.vx) / 60)
        else:
            self.walk_phase = 0

        return result

    def _draw_sprite(self, x, y):
        if not config.PLAYER_USE_SPRITES:
            return False
        _load_player_tex()
        b = self.body
        if self.on_rope:
            key = "rope"
        elif self.on_wall and not b.on_ground:
            key = "wall"
        elif self.dash_timer > 0:
            key = "dash"
        elif not b.on_ground:
            key = "jump"
        elif self.walk_phase > 0:
            key = "run"
        else:
            key = "idle"

        frames = _PLAYER_TEX.get(key) or _PLAYER_TEX.get("idle")
        if not frames:
            return False                      # картинок нет -> старая отрисовка
        idx = int(self.walk_phase * 2) % len(frames) if key == "run" else 0
        tex, tex_flipped = frames[idx]
        if self.facing < 0:
            tex = tex_flipped

        h = config.PLAYER_SPRITE_H
        w = h * tex.width / tex.height        # сохраняем пропорции
        cy = b.bottom + h / 2                 # ноги совпадают с низом хитбокса
        arcade.draw_texture_rect(tex, rect=arcade.XYWH(x, cy, w, h))
        return True

    def draw(self, particles=None):
        b = self.body
        x, y = b.x, b.y
        c = config.PLAYER_BODY
        pack = config.PLAYER_PACK

        if self.dash_timer > 0 and particles: particles.dash_trail(x, y, self.facing)
        if self._draw_sprite(x, y):
            return
        if self.on_rope:
            self._draw_rope_pose(x, y, c, pack)
            return
        if self.on_wall and not b.on_ground:
            self._draw_wall_pose(x, y, c, pack, climbing=self.wall_climbing)
            return
        if self.dash_timer > 0:
            arcade.draw_lrbt_rectangle_filled(x - 10, x + 14, y - 4, y + 4, c)
            arcade.draw_circle_filled(x + 10, y + 8, 7, c)
            return

        swing = math.sin(self.walk_phase) * 5 if self.walk_phase else 0
        arcade.draw_lrbt_rectangle_filled(x - 6 + swing, x - 1 + swing, y - b.h * 0.5, y - b.h * 0.5 + 8, c)
        arcade.draw_lrbt_rectangle_filled(x + 1 - swing, x + 6 - swing, y - b.h * 0.5, y - b.h * 0.5 + 8, c)
        arcade.draw_lrbt_rectangle_filled(x - 7, x + 7, y - b.h * 0.5 + 10, y + b.h * 0.15, c)
        arcade.draw_lrbt_rectangle_filled(x - 10, x - 6, y - b.h * 0.20, y + b.h * 0.10, pack)
        arcade.draw_circle_filled(x, y + b.h * 0.30, 7, c)
        arcade.draw_lrbt_rectangle_filled(x - 8, x + 8, y + b.h * 0.30 + 4, y + b.h * 0.30 + 9, c)

    def _draw_rope_pose(self, x, y, c, pack):
        arcade.draw_lrbt_rectangle_filled(x - 6, x + 6, y - 12, y + 8, c)
        arcade.draw_circle_filled(x, y + 16, 7, c)
        arcade.draw_lrbt_rectangle_filled(x - 4, x + 4, y + 8, y + 28, c)
        arcade.draw_lrbt_rectangle_filled(x - 8, x - 2, y - 22, y - 12, c)
        arcade.draw_lrbt_rectangle_filled(x + 2, x + 8, y - 22, y - 12, c)

    def _draw_wall_pose(self, x, y, c, pack, climbing=False):
        arcade.draw_lrbt_rectangle_filled(x - 6, x + 6, y - 12, y + 8, c)
        arcade.draw_circle_filled(x, y + 16, 7, c)
        arcade.draw_lrbt_rectangle_filled(x - 8, x - 3, y + 4, y + 20, c)
        arcade.draw_lrbt_rectangle_filled(x + 3, x + 8, y + 4, y + 20, c)
        arcade.draw_lrbt_rectangle_filled(x - 11, x - 7, y - 6, y + 6, pack)
        if climbing:
            arcade.draw_triangle_filled(x, y + 32, x - 5, y + 26, x + 5, y + 26, (255, 240, 120))
        else:
            arcade.draw_triangle_filled(x, y - 20, x - 5, y - 14, x + 5, y - 14, (255, 200, 100))