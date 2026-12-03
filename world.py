"""Процедурная генерация — бесконечный уровень (5 типов домов)."""
import math
import random
from game import config


def _jump_distance_px(h_from, h_to):
    v = config.PLAYER_JUMP
    g = abs(config.GRAVITY)
    speed = config.PLAYER_SPEED
    h_max = (v * v) / (2 * g)
    delta = max(0, h_from - h_to)
    fall_h = h_max + delta * config.TILE
    t_up = v / g
    t_down = (2 * fall_h / g) ** 0.5
    return speed * (t_up + t_down) + 80


def _is_jumpable(gap_tiles, h_a, h_b):
    return _jump_distance_px(h_a, h_b) >= gap_tiles * config.TILE


class World:
    def __init__(self, seed=None):
        self.islands = []
        self.tiles = {}
        self.cranes = []
        self._rng = random.Random(seed)
        self._next_col = 0
        self._last = None

        self._generate_start()
        self.extend_to(60)

    def is_solid(self, col, row):
        if col < 0:
            return True
        if row < config.LAVA_ROW:
            return False
        if (col, row) in self.tiles:
            return True
        return False

    @property
    def length_px(self):
        return self._next_col * config.TILE

    def _add_building(self, col, w_tiles, h_tiles, kind):
        top_row = config.LAVA_ROW + h_tiles - 1
        self.islands.append({
            "col": col, "w": w_tiles,
            "top_row": top_row,
            "h_tiles": h_tiles,
            "kind": kind,
        })
        for c in range(col, col + w_tiles):
            for r in range(config.LAVA_ROW, top_row + 1):
                self.tiles[(c, r)] = kind
        return col + w_tiles

    def _generate_start(self):
        x = 0
        # ВОЗВРАЩАЕМ ВЫСОКОЕ ЗДАНИЕ ДЛЯ СТАРТА
        w, h = config.HOUSE_SIZES["house_1"]
        x = self._add_building(x, w, h, "house_1")
        x += 4
        self._next_col = x

    def _generate_next(self):
        x = self._next_col
        rng = self._rng

        kind = rng.choice(["house_1", "house_2", "house_3", "house_4", "house_5"])
        w_tiles, h_tiles = config.HOUSE_SIZES[kind]

        x = self._add_building(x, w_tiles, h_tiles, kind)
        x += rng.randint(config.GAP_MIN, config.GAP_MAX)
        self._next_col = x
        self._post_process()

    def _post_process(self):
        if len(self.islands) >= 2:
            a = self.islands[-2]
            b = self.islands[-1]
            gap = b["col"] - (a["col"] + a["w"])
            if gap > 0 and a["h_tiles"] >= config.CRANE_MIN_HEIGHT \
                    and b["h_tiles"] >= config.CRANE_MIN_HEIGHT:
                if not _is_jumpable(gap, a["h_tiles"], b["h_tiles"]):
                    self._add_crane(a, b)

    def extend_to(self, target_col):
        for _ in range(200):
            if self._next_col >= target_col:
                break
            self._generate_next()

    def _add_crane(self, a, b):
        T = config.TILE

        gap_left_x  = (a["col"] + a["w"]) * T
        gap_right_x = b["col"] * T
        gap_px      = gap_right_x - gap_left_x
        tower_x     = (gap_left_x + gap_right_x) / 2

        tower_bottom_y = config.LAVA_ROW * T

        roof_a = (a["top_row"] + 1) * T
        roof_b = (b["top_row"] + 1) * T
        highest = max(roof_a, roof_b)
        lowest  = min(roof_a, roof_b)

        tower_top_y = highest + config.CRANE_TOWER_H_TILES * T

        jib_left  = max(tower_x - config.CRANE_JIB_BACK, gap_left_x + 4)
        jib_right = min(tower_x + config.TROLLEY_AMPLITUDE + 20,
                        gap_right_x - 4)

        trolley_range = max(0, gap_px / 2 - config.CRANE_TROLLEY_INSET)
        trolley_range = min(trolley_range, config.TROLLEY_AMPLITUDE)

        anchor_y = tower_top_y - config.CRANE_JIB_H / 2 - config.TROLLEY_H

        target_hook_y = (lowest + config.LAVA_Y) / 2
        if target_hook_y < config.LAVA_Y + T * 2:
            target_hook_y = config.LAVA_Y + T * 2
        cable_len = max(anchor_y - target_hook_y, T * 2)

        phase = self._rng.uniform(0, 6.28)

        self.cranes.append({
            "tower_x":        tower_x,
            "tower_bottom_y": tower_bottom_y,
            "tower_top_y":    tower_top_y,
            "jib_left":       jib_left,
            "jib_right":      jib_right,
            "jib_y":          tower_top_y,
            "trolley_center": tower_x,
            "trolley_range":  trolley_range,
            "trolley_phase":  phase,
            "trolley_speed":  config.TROLLEY_SPEED,
            "anchor_x":       tower_x + math.sin(phase) * trolley_range,
            "anchor_y":       anchor_y,
            "cable_len":      cable_len,
        })