"""Фон, спрайты зданий, чистая дорога, облака."""
import os
import math
import random
import tempfile
import arcade
from game import config

_BG_TEXTURE = None
_BG_LOADED = False
_HOUSE_TEX = {}
_SPRITES_LOADED = False

def _assets_path(name):
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, config.ASSETS_DIR, name)

def _load_bg():
    global _BG_TEXTURE, _BG_LOADED
    if _BG_LOADED:
        return _BG_TEXTURE
    _BG_LOADED = True
    path = _assets_path(config.BG_FILE)
    try:
        _BG_TEXTURE = arcade.load_texture(path)
    except Exception as e:
        _BG_TEXTURE = None
    return _BG_TEXTURE

# Замени только эту функцию в effects.py
def draw_background(cam_x, screen_w, screen_h):
    tex = _load_bg()
    if tex is None:
        return False

    scale_x = screen_w / tex.width
    scale_y = screen_h / tex.height
    scale = max(scale_x, scale_y)

    draw_w = tex.width * scale
    draw_h = tex.height * scale

    max_shift = max(0, (draw_w - screen_w) / 2)
    shift = -(cam_x * config.BG_PARALLAX)
    shift = max(-max_shift, min(max_shift, shift))

    rect = arcade.XYWH(screen_w / 2 + shift, screen_h / 2, draw_w, draw_h)
    arcade.draw_texture_rect(tex, rect=rect)
    return True

def _load_and_trim(path):
    try:
        from PIL import Image
        img = Image.open(path).convert("RGBA")
        bbox = img.getbbox()
        if bbox and bbox != (0, 0, img.width, img.height):
            img = img.crop(bbox)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            tmp = f.name
        img.save(tmp)
        tex = arcade.load_texture(tmp)
        os.unlink(tmp)
        return tex
    except Exception as e:
        return arcade.load_texture(path)

def _load_sprites():
    global _HOUSE_TEX, _SPRITES_LOADED
    if _SPRITES_LOADED:
        return
    _SPRITES_LOADED = True

    for i, fname in enumerate(config.HOUSE_FILES):
        kind = f"house_{i+1}"
        try:
            _HOUSE_TEX[kind] = _load_and_trim(_assets_path(fname))
        except Exception as e:
            _HOUSE_TEX[kind] = None

def draw_building_sprite(x0, y0, w, h, kind, seed=0):
    if config.USE_SPRITES:
        _load_sprites()
        tex = _HOUSE_TEX.get(kind)
        if tex is not None:
            rect = arcade.XYWH(x0 + w / 2, y0 + h / 2, w, h)
            arcade.draw_texture_rect(tex, rect=rect)
            return
    arcade.draw_lrbt_rectangle_filled(x0, x0 + w, y0, y0 + h, (95, 65, 60))

def draw_bottom_layer(cam_l, cam_r, ground_y, time_val):
    arcade.draw_lrbt_rectangle_filled(cam_l - 200, cam_r + 200, ground_y - 40, ground_y, (120, 120, 130))
    arcade.draw_lrbt_rectangle_filled(cam_l - 200, cam_r + 200, ground_y - 45, ground_y - 35, (230, 230, 235))
    arcade.draw_lrbt_rectangle_filled(cam_l - 200, cam_r + 200, -2000, ground_y - 45, (40, 45, 60))

    line_y_top = ground_y - 90
    line_y_bot = ground_y - 96

    start_line = int((cam_l - 200) // 150)
    end_line = int((cam_r + 200) // 150) + 1

    for i in range(start_line, end_line):
        lx = i * 150
        arcade.draw_lrbt_rectangle_filled(lx, lx + 80, line_y_bot, line_y_top, (200, 205, 220))

class Cloud:
    def __init__(self, x, y, speed, scale):
        self.x = x
        self.y = y
        self.speed = speed
        self.scale = scale
        self.puffs = [(0, 0, 80 * scale, 25 * scale)]
        for _ in range(random.randint(3, 6)):
            dx = random.uniform(-30, 30) * scale
            dy = random.uniform(-5, 15) * scale
            w = random.uniform(30, 50) * scale
            h = random.uniform(20, 35) * scale
            self.puffs.append((dx, dy, w, h))

    def update(self, dt, cam_x):
        self.x -= self.speed * dt
        screen_x = self.x - cam_x * 0.05
        if screen_x < -200:
            self.x = cam_x * 0.05 + config.SCREEN_W + 200

    def draw(self, cam_x):
        px = self.x - cam_x * 0.05
        for dx, dy, w, h in self.puffs:
            arcade.draw_ellipse_filled(px + dx, self.y + dy, w, h, config.CLOUD_COLOR)

class CloudManager:
    def __init__(self):
        self.clouds = []
        for _ in range(config.CLOUD_COUNT):
            x = random.uniform(0, config.SCREEN_W)
            y = random.uniform(config.SCREEN_H * 0.4, config.SCREEN_H * 0.9)
            speed = random.uniform(config.CLOUD_MIN_SPEED, config.CLOUD_MAX_SPEED)
            scale = random.uniform(0.6, 1.5)
            self.clouds.append(Cloud(x, y, speed, scale))

    def update(self, dt, cam_x):
        for c in self.clouds:
            c.update(dt, cam_x)

    def draw(self, cam_x):
        for c in self.clouds:
            c.draw(cam_x)