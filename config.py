"""Все константы игры."""
from enum import Enum

TILE = 48
SCREEN_W = 1280
SCREEN_H = 720
FPS = 60

PLAYER_W = 22
PLAYER_H = 34
GRAVITY = -1800
PLAYER_SPEED = 300
PLAYER_JUMP = 620
MAX_FALL = -1200

LEVEL_COLS = 300
LAVA_ROW = 2
LAVA_Y = LAVA_ROW * TILE

COYOTE_TIME = 0.10
JUMP_BUFFER = 0.15
JUMP_CUT = 0.45
WALL_SLIDE_SPEED = -180
WALL_CLIMB_SPEED = 200
WALL_JUMP_UP = 620
WALL_JUMP_SIDE = 320
DASH_SPEED = 700
DASH_TIME = 0.15
DASH_COOLDOWN = 0.6
GROUND_ACCEL = 2400
AIR_ACCEL = 1200
GROUND_FRICTION = 2800

CRANE_TOWER_H_TILES = 3
CRANE_TOWER_W = 18
CRANE_JIB_H = 14
CRANE_JIB_BACK = 40
CRANE_TROLLEY_INSET = 16
TROLLEY_W = 22
TROLLEY_H = 12
TROLLEY_AMPLITUDE = 80
TROLLEY_SPEED = 1.4

ROPE_GRAB_RADIUS = 42
ROPE_PUMP_ACCEL = 4.0
ROPE_DAMPING = 0.4
ROPE_RELEASE_BOOST = 1.15

CRANE_TOWER_COLOR = (255, 200, 0)
CRANE_TOWER_DARK = (200, 150, 0)
CRANE_JIB_COLOR = (255, 200, 0)
CRANE_TROLLEY_COLOR = (60, 60, 70)
CRANE_TROLLEY_DARK = (30, 30, 40)
CRANE_CABLE_COLOR = (200, 200, 200)
CRANE_HOOK_COLOR = (200, 50, 50)
CRANE_HOOK_DARK = (130, 20, 20)
CRANE_MIN_HEIGHT = 5

SKY_TOP = (15, 20, 45)
SKY_BOT = (40, 50, 80)

PLAYER_BODY = (30, 30, 35)
PLAYER_PACK = (170, 60, 60)
DUST_COLOR = (220, 210, 190)
PLAYER_USE_SPRITES = True
PLAYER_SPRITE_H = 56    # высота картинки на экране в пикселях (хитбокс 34)
PLAYER_SPRITES = {
    "idle": ["player_idle.png"],
    "run":  ["player_run1.png", "player_run2.png", "player_run3.png"],
    "jump": ["player_jump.png"],
    "dash": ["player_dash.png"],
    "wall": ["player_wall.png"],
    "rope": ["player_rope.png"],
}

ASSETS_DIR = "assets"
BG_FILE = "bg_night_city.png"
BG_PARALLAX = 0.1

CLOUD_COLOR = (170, 190, 220, 140)
CLOUD_COUNT = 8
CLOUD_MIN_SPEED = 10
CLOUD_MAX_SPEED = 25

USE_SPRITES = True
HOUSE_FILES = ["house_1.png", "house_2.png", "house_3.png", "house_4.png", "house_5.png"]
HOUSE_SIZES = {
    "house_1": (5, 10), "house_2": (8, 5), "house_3": (5, 12),
    "house_4": (5, 6),  "house_5": (8, 7),
}

GAP_MIN = 2
GAP_MAX = 6

# Преследователь
CHASER_W = 32
CHASER_H = 32
CHASER_SPEED = 300
CHASER_JUMP = 620
CHASER_REPATH_INTERVAL = 0.15
CHASER_SPAWN_DELAY = 2.0
CHASER_RESPAWN_DELAY = 1.5
CHASER_KILL_DIST = 30
CHASER_STUCK_TIME = 1.0
CHASER_TELEPORT_DIST = 900

CHASER_BODY = (170, 40, 40)
CHASER_BODY_DARK = (110, 20, 20)
CHASER_EYE = (255, 220, 200)
CHASER_PACK = (60, 20, 20)

CHASER_IDLE_FILE = "chaser_idle.png"
CHASER_WALK_FILES = ["chaser_walk1.png", "chaser_walk2.png", "chaser_walk3.png"]
CHASER_SHOOT_FILES = ["chaser_shoot1.png", "chaser_shoot2.png", "chaser_shoot3.png"]

# Стрельба
BULLET_SPEED = 600
BULLET_LIFETIME = 1.5
BULLET_R = 5
BULLET_COOLDOWN = 2.5
BULLET_SIGHT_RANGE = 320
BULLET_MIN_RANGE = 150
BULLET_COLOR = (255, 80, 60)
BULLET_TRAIL = (255, 160, 100)

# Экономика
SHIELD_COST = 100

class GameState(Enum):
    MENU = 1
    PLAYING = 2
    DEAD = 3
    SHIELD_PROMPT = 4

# ---- Звук ----
SOUND_ENABLED = True          # False - полностью без звука
SOUNDS_DIR = "sounds"         # папка game/sounds/
SFX_VOLUME = 0.6              # громкость эффектов 0.0 .. 1.0
MUSIC_VOLUME = 0.35           # громкость музыки 0.0 .. 1.0
# имена файлов БЕЗ расширения (ищутся как .wav, .mp3, .ogg)
SOUND_FILES = {
    "jump": "jump", "dash": "dash", "rope": "rope", "shoot": "shoot",
    "death": "death", "record": "record", "shield": "shield", "alert": "alert",
    "move": "move", "select": "select", "buy": "buy", "error": "error",
}
MUSIC_FILES = {"menu": "music_menu", "game": "music_game"}