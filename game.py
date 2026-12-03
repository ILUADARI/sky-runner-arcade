"""Главный класс игры."""
import math
import random
import arcade
from game import config
from game import effects
from game import hud
from game import storage
from game import audio
from game.player import Player
from game.world import World
from game.particles import Particles
from game.chaser import Chaser
from game.config import GameState

class GameView(arcade.View):
    def __init__(self, ai_mode, shields_count=0):
        super().__init__()
        self.selected_ai = ai_mode
        self.shields_count = shields_count
        self.keys = set()
        self.particles = Particles()
        self.clouds = effects.CloudManager()
        self.camera = arcade.Camera2D()
        self.debug_mode = False
        self._new_level()

    def on_show_view(self):
        audio.play_music("game")

    def _new_level(self):
        audio.set_ducked(False)
        self.keys.clear()
        self.world = World(seed=None)
        first = self.world.islands[0]
        spawn_x = (first["col"] + first["w"] / 2) * config.TILE
        top_y = (first["top_row"] + 1) * config.TILE
        spawn_y = top_y + config.PLAYER_H / 2 + 4

        self.player = Player(spawn_x, spawn_y)

        w, h = self.window.width, self.window.height
        self.cam_x = max(0, spawn_x - w / 2)
        self.cam_y = spawn_y - h * 0.6
        self.camera.position = (self.cam_x + w / 2, self.cam_y + h / 2)

        self.state = GameState.PLAYING
        self.particles = Particles()
        self.start_x = spawn_x
        self.time_total = 0.0
        self.chaser = None
        self.chaser_spawn_timer = config.CHASER_SPAWN_DELAY
        self.chaser_respawn_timer = config.CHASER_RESPAWN_DELAY
        self._record_saved = False

    def _respawn_player(self):
        T = config.TILE
        player_col = self.player.body.x // T
        best_island = self.world.islands[0]
        min_dist = 999999
        for isl in self.world.islands:
            dist = abs((isl["col"] + isl["w"] / 2) - player_col)
            if dist < min_dist:
                min_dist = dist
                best_island = isl

        self.player.body.x = (best_island["col"] + best_island["w"] / 2) * T
        self.player.body.y = (best_island["top_row"] + 1) * T + config.PLAYER_H / 2 + 4
        self.player.body.vx, self.player.body.vy = 0, 0
        self.cam_x = self.player.body.x - self.window.width / 2
        self.cam_y = self.player.body.y - self.window.height * 0.6

    def _check_highscore_and_coins(self):
        if self._record_saved: return
        self._record_saved = True
        dist_tiles = max(0, int((self.player.body.x - self.start_x) / config.TILE))

        audio.set_ducked(True)
        if dist_tiles > storage.load_highscore():
            storage.save_highscore(dist_tiles)
            audio.play("record", fallback="death")
        else:
            audio.play("death")
        storage.save_coins(storage.load_coins() + dist_tiles)

    def on_key_press(self, key, mod):
        if key == arcade.key.ESCAPE:
            from game.menu import MenuView
            self.window.show_view(MenuView())
            return
        if key == arcade.key.F11:
            self.window.set_fullscreen(not self.window.fullscreen)
            self.camera.position = (self.cam_x + self.window.width / 2, self.cam_y + self.window.height / 2)
            return
        if key == arcade.key.M:
            audio.toggle_mute()
            return
        if key == arcade.key.F1:
            self.debug_mode = not self.debug_mode
            return

        if self.state == GameState.SHIELD_PROMPT:
            if key == arcade.key.Y:
                self.shields_count -= 1
                audio.play("shield")
                storage.save_shields(self.shields_count)
                self.particles.burst(self.player.body.x, config.LAVA_Y + 20, 20)
                self._respawn_player()
                self.state = GameState.PLAYING
            elif key == arcade.key.N:
                self.particles.burst(self.player.body.x, config.LAVA_Y + 20, 20)
                self.state = GameState.DEAD
                self._check_highscore_and_coins()
            return

        if key == arcade.key.R:
            self._new_level()
            return
        if key == arcade.key.SPACE:
            self.player.press_jump()
            if self.state == GameState.DEAD: self._new_level()
        if key in (arcade.key.LSHIFT, arcade.key.RSHIFT):
            if self.player.press_dash():
                self.particles.burst(self.player.body.x, self.player.body.y, 10)
                audio.play("dash")
        self.keys.add(key)

    def on_key_release(self, key, mod):
        if key == arcade.key.SPACE: self.player.release_jump()
        self.keys.discard(key)

    def on_update(self, dt):
        dt = min(dt, 1 / 30)
        self.time_total += dt
        self.particles.update(dt)
        self.clouds.update(dt, self.cam_x)

        if self.state == GameState.SHIELD_PROMPT or self.state != GameState.PLAYING: return

        player_col = int(self.player.body.x // config.TILE)
        self.world.extend_to(player_col + 60)

        for c in self.world.cranes:
            if self.player.rope is c: continue
            c["trolley_phase"] += c["trolley_speed"] * dt
            c["anchor_x"] = c["trolley_center"] + math.sin(c["trolley_phase"]) * c["trolley_range"]

        self.player._keys_ref = self.keys
        on_ground = self.player.body.on_ground

        if arcade.key.W in self.keys or arcade.key.UP in self.keys:
            was_on_rope = self.player.on_rope
            self.player.check_rope_grab(self.world.cranes, True)
            if self.player.on_rope and not was_on_rope:
                audio.play("rope")

        if arcade.key.A in self.keys or arcade.key.LEFT in self.keys: self.player.move_left(dt, on_ground)
        elif arcade.key.D in self.keys or arcade.key.RIGHT in self.keys: self.player.move_right(dt, on_ground)
        else: self.player.stop(dt, on_ground)

        result = self.player.update(dt, self.world)
        if result == "jump":
            audio.play("jump")
            self.particles.dust(self.player.body.x, self.player.body.bottom, 5)

        elif result == "wall":
            self.particles.dust(self.player.body.x - self.player.facing * 12, self.player.body.y, 6)
            audio.play("jump", speed=1.25)
        elif result == "rope_release":
            self.particles.burst(self.player.body.x, self.player.body.y, 8)
            audio.play("jump", speed=0.8)

        if self.player.dash_timer > 0:
            self.particles.dash_trail(self.player.body.x, self.player.body.y, self.player.facing)
        if self.player.body.on_ground and abs(self.player.body.vx) > 100:
            self.particles.run_dust(self.player.body.x - self.player.facing * 10, self.player.body.bottom, self.player.facing)

        if self.player.body.y < config.LAVA_Y - 10:
            if self.shields_count > 0:
                self.state = GameState.SHIELD_PROMPT
                self.player.body.vy, self.player.body.y = 0, config.LAVA_Y - 10
            else:
                self.particles.burst(self.player.body.x, config.LAVA_Y + 20, 20)
                self.state = GameState.DEAD
                self._check_highscore_and_coins()

        self._update_chaser(dt)

        w, h = self.window.width, self.window.height
        tx = max(0, self.player.body.x - w / 2)
        ty = self.player.body.y - h * 0.6
        self.cam_x += (tx - self.cam_x) * 0.15
        self.cam_y += (ty - self.cam_y) * 0.10
        self.camera.position = (self.cam_x + w / 2, self.cam_y + h / 2)

    def _update_chaser(self, dt):
        if self.chaser is None and self.chaser_spawn_timer > 0:
            self.chaser_spawn_timer -= dt
            if self.chaser_spawn_timer <= 0:
                audio.play("alert")
                sx, sy = self._find_spawn_point()
                self.chaser = Chaser(sx, sy, use_nn=(self.selected_ai == "NN"))

        if self.chaser is None: return
        if not self.chaser.alive:
            self.chaser_respawn_timer -= dt
            if self.chaser_respawn_timer <= 0:
                sx, sy = self._find_spawn_point()
                self.chaser.respawn(sx, sy)
                self.chaser_respawn_timer = config.CHASER_RESPAWN_DELAY
            return

        if abs(self.player.body.x - self.chaser.x) > config.CHASER_TELEPORT_DIST * 1.6:
            self.chaser.respawn(*self._find_spawn_point())
            return

        self.chaser.update(dt, self.world, self.player)

        if self.chaser.bullets_hit_player(self.player):
            self.state = GameState.DEAD
            self.particles.burst(self.player.body.x, self.player.body.y, 25)
            self._check_highscore_and_coins()
            return

        dx, dy = self.chaser.x - self.player.body.x, self.chaser.y - self.player.body.y
        if dx*dx + dy*dy < config.CHASER_KILL_DIST ** 2:
            self.state = GameState.DEAD
            self.particles.burst(self.player.body.x, self.player.body.y, 30)
            self._check_highscore_and_coins()

    def _find_spawn_point(self):
        T = config.TILE
        player_col = int(self.player.body.x // T)
        candidates = []
        for isl in self.world.islands:
            right = isl["col"] + isl["w"] - 1
            if right < player_col and 4 <= player_col - right <= 12:
                candidates.append((player_col - right, isl))
        best = sorted(candidates, key=lambda x: x[0])[0][1] if candidates else self.world.islands[0]
        return (best["col"] + best["w"] / 2) * T, (best["top_row"] + 1) * T + config.CHASER_H / 2 + 4

    def on_draw(self):
        self.clear()
        w, h = self.window.width, self.window.height
        self._draw_sky(w, h)

        self.camera.use()
        self._draw_world(w, h)
        self.particles.draw()
        if self.chaser and self.chaser.alive:
            self.chaser.draw()
        self.player.draw(self.particles)

        if self.debug_mode and self.chaser and self.chaser.alive:
            self.chaser.draw_debug()

        # --- ОТРИСОВКА ХИТБОКСОВ В РЕЖИМЕ ОТЛАДКИ ---
        if self.debug_mode:
            # 1. Хитбокс игрока (красный)
            b = self.player.body
            arcade.draw_lrbt_rectangle_outline(b.left, b.right, b.bottom, b.top, arcade.color.RED, 2)

            # 2. Хитбоксы зданий (желтые)
            T = config.TILE
            cam_l, cam_r = self.cam_x - w, self.cam_x + w
            for isl in self.world.islands:
                x0 = isl["col"] * T
                if cam_l <= x0 <= cam_r:
                    x1 = x0 + isl["w"] * T
                    y0 = config.LAVA_ROW * T
                    y1 = (isl["top_row"] + 1) * T
                    arcade.draw_lrbt_rectangle_outline(x0, x1, y0, y1, arcade.color.YELLOW, 2)
        # ---------------------------------------------

        self.window.default_camera.use()

        dist_tiles = max(0, int((self.player.body.x - self.start_x) / config.TILE))
        hud.draw_hud(w, h, self.player, self.chaser, self.shields_count, dist_tiles)

        if self.debug_mode:
            arcade.draw_text("DEBUG MODE [F1]", 15, h - 60, arcade.color.RED, 14, bold=True)

        if self.state == GameState.DEAD:
            hud.draw_overlay(w, h, dist_tiles, self.chaser)
        elif self.state == GameState.SHIELD_PROMPT:
            hud.draw_shield_prompt(w, h, self.shields_count, self.time_total)

    def _draw_sky(self, w, h):
        if not effects.draw_background(self.cam_x, w, h):
            top, bot = config.SKY_TOP, config.SKY_BOT
            for i in range(30):
                t = i / 29
                c = (int(top[0]*(1-t)+bot[0]*t), int(top[1]*(1-t)+bot[1]*t), int(top[2]*(1-t)+bot[2]*t))
                arcade.draw_lrbt_rectangle_filled(0, w, i*(h/30), (i+1)*(h/30), c)
        self.clouds.draw(self.cam_x)

    def _draw_world(self, w, h):
        T = config.TILE
        cam_l, cam_r = self.cam_x - T, self.cam_x + w + T
        effects.draw_bottom_layer(self.cam_x, self.cam_x + w, config.LAVA_ROW * T, self.time_total)
        self._draw_cranes(w)
        for isl in self.world.islands:
            x0, x1 = isl["col"] * T, (isl["col"] + isl["w"]) * T
            if x1 >= cam_l and x0 <= cam_r:
                effects.draw_building_sprite(x0, config.LAVA_ROW * T, x1 - x0, (isl["top_row"] + 1) * T - config.LAVA_ROW * T, isl["kind"], isl["col"])

    def _draw_cranes(self, w):
        cam_l, cam_r = self.cam_x - 300, self.cam_x + w + 300
        for c in self.world.cranes:
            if cam_l <= c["tower_x"] <= cam_r:
                self._draw_one_crane(c)

    def _draw_one_crane(self, c):
        tx, tb, tt = c["tower_x"], c["tower_bottom_y"], c["tower_top_y"]
        tw, jl, jr, jy, jh = config.CRANE_TOWER_W, c["jib_left"], c["jib_right"], c["jib_y"], config.CRANE_JIB_H
        half_jh = jh / 2
        post_w = 3
        arcade.draw_lrbt_rectangle_filled(tx - tw / 2, tx - tw / 2 + post_w, tb, tt, config.CRANE_TOWER_COLOR)
        arcade.draw_lrbt_rectangle_filled(tx + tw / 2 - post_w, tx + tw / 2, tb, tt, config.CRANE_TOWER_COLOR)
        arcade.draw_lrbt_rectangle_filled(tx - tw / 2, tx + tw / 2, tt - post_w, tt, config.CRANE_TOWER_DARK)
        brace = 22
        y = tb
        while y < tt - brace:
            arcade.draw_line(tx - tw / 2 + post_w / 2, y, tx + tw / 2 - post_w / 2, y + brace, config.CRANE_TOWER_DARK, 1)
            arcade.draw_line(tx + tw / 2 - post_w / 2, y, tx - tw / 2 + post_w / 2, y + brace, config.CRANE_TOWER_DARK, 1)
            arcade.draw_line(tx - tw / 2, y, tx + tw / 2, y, config.CRANE_TOWER_DARK, 1)
            y += brace
        arcade.draw_lrbt_rectangle_filled(jl, jr, jy - half_jh, jy + half_jh, config.CRANE_JIB_COLOR)
        arcade.draw_lrbt_rectangle_filled(jl, jr, jy + half_jh - 2, jy + half_jh, config.CRANE_TOWER_DARK)
        arcade.draw_lrbt_rectangle_filled(jl, jr, jy - half_jh, jy - half_jh + 2, config.CRANE_TOWER_DARK)
        x = jl + 4
        while x < jr - 14:
            arcade.draw_line(x, jy - half_jh, x + 10, jy + half_jh, config.CRANE_TOWER_DARK, 1)
            arcade.draw_line(x + 10, jy + half_jh, x + 20, jy - half_jh, config.CRANE_TOWER_DARK, 1)
            x += 20
        cw_w, cw_h = 26, 20
        arcade.draw_lrbt_rectangle_filled(jl, jl + cw_w, jy - half_jh - cw_h, jy - half_jh, (80, 80, 90))
        arcade.draw_lrbt_rectangle_outline(jl, jl + cw_w, jy - half_jh - cw_h, jy - half_jh, (40, 40, 50), 2)
        for i in range(3):
            arcade.draw_lrbt_rectangle_filled(jl + 3 + i * 8, jl + 5 + i * 8, jy - half_jh - cw_h + 4, jy - half_jh - 4, (55, 55, 65))
        cab_w = min(tw + 20, jr - tx - 4, tx - jl - 4)
        if cab_w < 10: cab_w = 10
        cab_left, cab_right = tx - cab_w / 2, tx + cab_w / 2
        cab_top, cab_bottom = jy - half_jh, jy - half_jh - 20
        arcade.draw_lrbt_rectangle_filled(cab_left, cab_right, cab_bottom, cab_top, (50, 50, 60))
        arcade.draw_lrbt_rectangle_outline(cab_left, cab_right, cab_bottom, cab_top, (20, 20, 25), 2)
        arcade.draw_lrbt_rectangle_filled(cab_left + 3, cab_right - 3, cab_top - 12, cab_top - 3, (100, 150, 200))
        arcade.draw_lrbt_rectangle_outline(cab_left + 3, cab_right - 3, cab_top - 12, cab_top - 3, (60, 90, 130), 1)
        mid_x = (cab_left + cab_right) / 2
        arcade.draw_line(mid_x, cab_top - 12, mid_x, cab_top - 3, (60, 90, 130), 1)
        apex_y = jy + half_jh + 20
        arcade.draw_triangle_filled(tx, apex_y, tx - 12, jy + half_jh, tx + 12, jy + half_jh, config.CRANE_TOWER_COLOR)
        arcade.draw_line(tx, apex_y, tx - 12, jy + half_jh, config.CRANE_TOWER_DARK, 1)
        arcade.draw_line(tx, apex_y, tx + 12, jy + half_jh, config.CRANE_TOWER_DARK, 1)
        arcade.draw_line(tx, apex_y, jr, jy + half_jh, (150, 150, 150), 1)
        arcade.draw_line(tx, apex_y, jl, jy + half_jh, (150, 150, 150), 1)
        trolley_x = c["anchor_x"]
        trolley_x = max(trolley_x, jl + cw_w + config.TROLLEY_W / 2 + 2)
        trolley_x = min(trolley_x, jr - config.TROLLEY_W / 2 - 2)
        twid, thei = config.TROLLEY_W, config.TROLLEY_H
        t_top, t_bot = jy - half_jh, jy - half_jh - thei
        arcade.draw_lrbt_rectangle_filled(trolley_x - twid / 2, trolley_x + twid / 2, t_bot, t_top, config.CRANE_TROLLEY_COLOR)
        arcade.draw_lrbt_rectangle_outline(trolley_x - twid / 2, trolley_x + twid / 2, t_bot, t_top, (30, 30, 30), 1)
        arcade.draw_circle_filled(trolley_x - twid / 2 + 4, t_top + 2, 2, (30, 30, 30))
        arcade.draw_circle_filled(trolley_x + twid / 2 - 4, t_top + 2, 2, (30, 30, 30))
        if self.player.on_rope and self.player.rope is c:
            px, py = self.player.body.x, self.player.body.y
            arcade.draw_line(trolley_x, t_bot, px, py, config.CRANE_CABLE_COLOR, 2)
            arcade.draw_circle_filled(px, py, 4, config.CRANE_HOOK_COLOR)
        else:
            hook_y = t_bot - c["cable_len"]
            arcade.draw_line(trolley_x, t_bot, trolley_x, hook_y, config.CRANE_CABLE_COLOR, 2)
            arcade.draw_circle_filled(trolley_x, hook_y, 5, config.CRANE_HOOK_COLOR)
            arcade.draw_circle_filled(trolley_x, hook_y, 2, config.CRANE_HOOK_DARK)